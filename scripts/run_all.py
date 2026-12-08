import json
import os
import subprocess
import tempfile
import time
import urllib.request
from datetime import datetime, timedelta, timezone

import eccodes
import netCDF4
import numpy as np

OUT_DIR = "site/maps"
WORK_NC = "/tmp/gfs_euro_step.nc"
FORECAST_HOURS = [0, 24, 48]
S3_BASE = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
LEVELS = [1000.0, 850.0, 800.0, 500.0, 300.0, 200.0]

FIELDS = [
    ("prmslmsl", None, ":PRMSL:mean sea level:"),
    ("hgtsfc",   None, ":HGT:surface:"),
    ("landsfc",  None, ":LAND:surface:"),
    ("capesfc",  None, ":CAPE:surface:"),
    ("pwatclm",  None, ":PWAT:entire atmosphere"),
    ("hgtprs",   1000.0, ":HGT:1000 mb:"),
    ("hgtprs",    500.0, ":HGT:500 mb:"),
    ("tmpprs",    850.0, ":TMP:850 mb:"),
    ("rhprs",     850.0, ":RH:850 mb:"),
    ("rhprs",     800.0, ":RH:800 mb:"),
    ("rhprs",     500.0, ":RH:500 mb:"),
    ("rhprs",     300.0, ":RH:300 mb:"),
    ("ugrdprs",   850.0, ":UGRD:850 mb:"),
    ("vgrdprs",   850.0, ":VGRD:850 mb:"),
    ("ugrdprs",   500.0, ":UGRD:500 mb:"),
    ("vgrdprs",   500.0, ":VGRD:500 mb:"),
    ("ugrdprs",   200.0, ":UGRD:200 mb:"),
    ("vgrdprs",   200.0, ":VGRD:200 mb:"),
]


def s3_file_url(ymd: str, hr: str, fhr: int) -> str:
    return f"{S3_BASE}/gfs.{ymd}/{hr}/atmos/gfs.t{hr}z.pgrb2.0p25.f{fhr:03d}"


def http_get(url: str, headers=None, timeout=30) -> bytes:
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(url, headers=headers or {})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception:
            if attempt == 3:
                raise
            time.sleep(3 * attempt)


def pick_mpdset() -> str:
    gaddir = os.environ.get("GADDIR", "/usr/share/grads")
    for name in ("hires", "mres", "lowres"):
        if os.path.isfile(os.path.join(gaddir, name)):
            print(f"Kullanilacak harita veri seti: {name} ({gaddir})", flush=True)
            return name
    return "lowres"


def find_latest_available_run() -> datetime:
    now = datetime.now(timezone.utc)
    base_hr = (now.hour // 6) * 6
    candidate = now.replace(hour=base_hr, minute=0, second=0, microsecond=0)
    max_fhr = max(FORECAST_HOURS)

    for back in range(8):
        dt = candidate - timedelta(hours=6 * back)
        ymd = dt.strftime("%Y%m%d")
        hr = f"{dt.hour:02d}"
        idx_url = s3_file_url(ymd, hr, max_fhr) + ".idx"
        try:
            req = urllib.request.Request(idx_url, method="HEAD")
            with urllib.request.urlopen(req, timeout=15) as resp:
                if resp.status == 200:
                    print(f"Hazir GFS kosusu bulundu (AWS S3): {ymd} {hr}Z", flush=True)
                    return dt
        except Exception as e:
            print(f"{ymd} {hr}Z henuz hazir degil ({e}), onceki kosu deneniyor...", flush=True)
    raise RuntimeError("AWS S3 uzerinde guncel GFS kosusu bulunamadi.")


def parse_idx(idx_text: str):
    records = []
    for line in idx_text.splitlines():
        parts = line.split(":")
        if len(parts) < 6:
            continue
        rec_id = parts[0]
        offset = int(parts[1])
        sub_idx = int(rec_id.split(".")[1]) - 1 if "." in rec_id else 0
        records.append((offset, sub_idx, line))
    return records


def fetch_grib_field(grib_url: str, records, pattern: str):
    match_idx = None
    for i, (_, _, line) in enumerate(records):
        if pattern in line:
            match_idx = i
            break
    if match_idx is None:
        raise ValueError(f"Kayit bulunamadi: {pattern} -> {grib_url}")

    start_byte, sub_idx, _ = records[match_idx]
    end_byte = None
    for j in range(match_idx + 1, len(records)):
        if records[j][0] > start_byte:
            end_byte = records[j][0] - 1
            break

    byte_range = f"bytes={start_byte}-{end_byte}" if end_byte is not None else f"bytes={start_byte}-"
    raw = http_get(grib_url, headers={"Range": byte_range}, timeout=60)

    eccodes.codes_grib_multi_support_on()
    with tempfile.NamedTemporaryFile(suffix=".grib2", delete=False) as tf:
        tf.write(raw)
        tmp_path = tf.name

    try:
        with open(tmp_path, "rb") as f:
            gid = None
            for _ in range(sub_idx + 1):
                if gid is not None:
                    eccodes.codes_release(gid)
                gid = eccodes.codes_grib_new_from_file(f)
            if gid is None:
                raise RuntimeError(f"GRIB2 mesaji okunamadi: {pattern}")

            ni = eccodes.codes_get(gid, "Ni")
            nj = eccodes.codes_get(gid, "Nj")
            lat_first = eccodes.codes_get(gid, "latitudeOfFirstGridPointInDegrees")
            lat_last = eccodes.codes_get(gid, "latitudeOfLastGridPointInDegrees")
            vals = eccodes.codes_get_values(gid).reshape((nj, ni)).astype(np.float32)
            eccodes.codes_release(gid)
    finally:
        os.remove(tmp_path)

    if lat_first > lat_last:
        vals = vals[::-1, :]
        lat = np.linspace(lat_last, lat_first, nj, dtype=np.float32)
    else:
        lat = np.linspace(lat_first, lat_last, nj, dtype=np.float32)

    lon_360 = np.linspace(0.0, 360.0 - 360.0 / ni, ni, dtype=np.float32)
    split = ni // 2
    lon_180 = np.concatenate([lon_360[split:] - 360.0, lon_360[:split]])
    vals = np.concatenate([vals[:, split:], vals[:, :split]], axis=1)

    lat_mask = (lat >= 10.0) & (lat <= 88.0)
    lon_mask = (lon_180 >= -60.0) & (lon_180 <= 90.0)
    return lat[lat_mask], lon_180[lon_mask], vals[np.ix_(lat_mask, lon_mask)]


def build_step_netcdf(ymd: str, hr: str, fhr: int, valid_dt: datetime, nc_path: str):
    grib_url = s3_file_url(ymd, hr, fhr)
    idx_text = http_get(grib_url + ".idx").decode("utf-8", errors="ignore")
    records = parse_idx(idx_text)

    lat = lon = None
    data_2d = {}
    data_3d = {}

    for var_name, lev, pattern in FIELDS:
        lat, lon, arr = fetch_grib_field(grib_url, records, pattern)
        if lev is None:
            data_2d[var_name] = arr
        else:
            if var_name not in data_3d:
                data_3d[var_name] = np.full(
                    (len(LEVELS), len(lat), len(lon)), 1e20, dtype=np.float32
                )
            lev_idx = LEVELS.index(lev)
            data_3d[var_name][lev_idx] = arr

    if fhr >= 24:
        p24 = np.zeros((len(lat), len(lon)), dtype=np.float32)
        for h in (fhr - 18, fhr - 12, fhr - 6, fhr):
            p_url = s3_file_url(ymd, hr, h)
            p_idx = parse_idx(http_get(p_url + ".idx").decode("utf-8", errors="ignore"))
            exact_pat = f":APCP:surface:{h - 6}-{h} hour acc"
            try:
                _, _, p_arr = fetch_grib_field(p_url, p_idx, exact_pat)
            except ValueError:
                _, _, p_arr = fetch_grib_field(p_url, p_idx, ":APCP:surface:")
            p24 += np.maximum(p_arr, 0.0)
        data_2d["apcp24"] = p24
    else:
        data_2d["apcp24"] = np.zeros((len(lat), len(lon)), dtype=np.float32)

    with netCDF4.Dataset(nc_path, "w", format="NETCDF3_CLASSIC") as ds:
        ds.createDimension("time", 1)
        ds.createDimension("lev", len(LEVELS))
        ds.createDimension("lat", len(lat))
        ds.createDimension("lon", len(lon))

        v_time = ds.createVariable("time", "f8", ("time",))
        v_time.units = f"hours since {valid_dt.strftime('%Y-%m-%d %H')}:00:00"
        v_time.calendar = "standard"
        v_time.axis = "T"
        v_time[:] = [0.0]

        v_lev = ds.createVariable("lev", "f4", ("lev",))
        v_lev.units = "hPa"
        v_lev.long_name = "Pressure Level"
        v_lev.axis = "Z"
        v_lev[:] = LEVELS

        v_lat = ds.createVariable("lat", "f4", ("lat",))
        v_lat.units = "degrees_north"
        v_lat.long_name = "Latitude"
        v_lat.axis = "Y"
        v_lat[:] = lat

        v_lon = ds.createVariable("lon", "f4", ("lon",))
        v_lon.units = "degrees_east"
        v_lon.long_name = "Longitude"
        v_lon.axis = "X"
        v_lon[:] = lon

        for name, arr in data_2d.items():
            v = ds.createVariable(name, "f4", ("time", "lat", "lon"), fill_value=1e20)
            v.missing_value = np.float32(1e20)
            v[0, :, :] = arr

        for name, arr in data_3d.items():
            v = ds.createVariable(name, "f4", ("time", "lev", "lat", "lon"), fill_value=1e20)
            v.missing_value = np.float32(1e20)
            v[0, :, :, :] = arr


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    mpdset = pick_mpdset()
    run_dt = find_latest_available_run()
    run_date = run_dt.strftime("%Y%m%d")
    run_hr = f"{run_dt.hour:02d}"

    generated_hours = []
    for fhr in FORECAST_HOURS:
        valid_dt = run_dt + timedelta(hours=fhr)
        wday = valid_dt.strftime("%a").upper()
        fhr_tag = f"{fhr:02d}hr"

        print(f"Veri hazirlaniyor: +{fhr_tag}...", flush=True)
        build_step_netcdf(run_date, run_hr, fhr, valid_dt, WORK_NC)

        cmd = [
            "grads", "-blc",
            f"run scripts/wxmaps_cola_euro.gs {WORK_NC} {run_date} {run_hr} {fhr} {fhr_tag} {wday} {OUT_DIR} {mpdset}"
        ]
        print(f"GrADS ciziyor: +{fhr_tag}...", flush=True)
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        print(res.stdout, flush=True)
        if res.stderr:
            print(res.stderr, flush=True)
        if res.returncode != 0:
            raise RuntimeError(f"GrADS hata kodu ile cikti: {res.returncode}")

        expected = ["euro1", "euro2", "euro4", "euro5", "euro6", "euro7"]
        if fhr >= 24:
            expected.append("euro3")
        missing = []
        for card in expected:
            p = os.path.join(OUT_DIR, f"{card}.{fhr_tag}.png")
            if not os.path.isfile(p) or os.path.getsize(p) < 5000:
                missing.append(p)
        if missing:
            raise RuntimeError(f"GrADS asagidaki PNG dosyalarini uretemedi: {missing}")

        generated_hours.append(fhr_tag)

    meta = {
        "run_date": run_date,
        "run_hour": run_hr,
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "hours": generated_hours,
    }
    with open(os.path.join(OUT_DIR, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print("Tamamlandi:", meta, flush=True)


if __name__ == "__main__":
    main()
