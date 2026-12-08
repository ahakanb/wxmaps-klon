import glob
import json
import os
import subprocess
import tempfile
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import eccodes
import netCDF4
import numpy as np
from PIL import Image, ImageChops

OUT_DIR = "site/maps"
FORECAST_HOURS = list(range(0, 337, 24))  # 00hr .. 336hr (15 adim)
REGIONS = ["euro", "na", "sa", "af", "aus"]
S3_BASE = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
LEVELS = [1000.0, 850.0, 800.0, 700.0, 500.0, 300.0, 200.0]

FIELDS = [
    ("prmslmsl", None, ":PRMSL:mean sea level:"),
    ("hgtsfc",   None, ":HGT:surface:"),
    ("landsfc",  None, ":LAND:surface:"),
    ("capesfc",  None, ":CAPE:surface:"),
    ("pwatclm",  None, ":PWAT:entire atmosphere"),
    ("hgtprs",   1000.0, ":HGT:1000 mb:"),
    ("hgtprs",    700.0, ":HGT:700 mb:"),
    ("hgtprs",    500.0, ":HGT:500 mb:"),
    ("vvelprs",   700.0, ":VVEL:700 mb:"),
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

CLOUD_FIELDS = [
    ("lcdc", ":LCDC:low cloud layer:"),
    ("mcdc", ":MCDC:middle cloud layer:"),
    ("hcdc", ":HCDC:high cloud layer:"),
]


def s3_file_url(ymd: str, hr: str, fhr: int) -> str:
    return f"{S3_BASE}/gfs.{ymd}/{hr}/atmos/gfs.t{hr}z.pgrb2.0p25.f{fhr:03d}"


def http_get(url: str, headers=None, timeout=40) -> bytes:
    for attempt in range(1, 5):
        try:
            req = urllib.request.Request(url, headers=headers or {})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception:
            if attempt == 4:
                raise
            time.sleep(2 * attempt)


def pick_mpdset() -> str:
    gaddir = os.environ.get("GADDIR", "/usr/share/grads")
    for name in ("hires", "mres", "lowres"):
        if os.path.isfile(os.path.join(gaddir, name)):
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
                    print(f"Hazir GFS kosusu bulundu (AWS S3, f{max_fhr:03d} dahil): {ymd} {hr}Z", flush=True)
                    return dt
        except Exception as e:
            print(f"{ymd} {hr}Z henuz tam degil ({e}), onceki kosu deneniyor...", flush=True)
    raise RuntimeError("AWS S3 uzerinde 336 saatlik tam GFS kosusu bulunamadi.")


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


def fetch_grib_field_global(grib_url: str, records, pattern: str):
    """Tek GRIB2 katmanini kuresel (lat:-90..90, lon:0..359.75) olarak indirir."""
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
                raise RuntimeError(f"GRIB2 okunamadi: {pattern}")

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

    lon = np.linspace(0.0, 360.0 - 360.0 / ni, ni, dtype=np.float32)
    return lat, lon, vals


def build_step_netcdf(ymd: str, hr: str, fhr: int, valid_dt: datetime, nc_path: str) -> int:
    grib_url = s3_file_url(ymd, hr, fhr)
    records = parse_idx(http_get(grib_url + ".idx").decode("utf-8", errors="ignore"))

    def _download_one(item):
        var_name, lev, pattern = item
        lat_, lon_, arr_ = fetch_grib_field_global(grib_url, records, pattern)
        return var_name, lev, lat_, lon_, arr_

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(_download_one, FIELDS))

    lat = results[0][2]
    lon = results[0][3]
    shape2d = (len(lat), len(lon))
    data_2d = {}
    data_3d = {}

    for var_name, lev, _, _, arr in results:
        if lev is None:
            data_2d[var_name] = arr
        else:
            if var_name not in data_3d:
                data_3d[var_name] = np.full(
                    (len(LEVELS), len(lat), len(lon)), 1e20, dtype=np.float32
                )
            data_3d[var_name][LEVELS.index(lev)] = arr

    # Tahmin saatlerinde (fhr >= 24) Alcak/Orta/Yuksek bulut ortusunu indir (yoksa RH'ye duser)
    has_cld = 0
    if fhr >= 24:
        try:
            def _download_cld(item):
                cname, cpat = item
                _, _, carr = fetch_grib_field_global(grib_url, records, cpat)
                return cname, np.clip(carr, 0.0, 100.0)

            with ThreadPoolExecutor(max_workers=3) as pool:
                cld_res = list(pool.map(_download_cld, CLOUD_FIELDS))
            for cname, carr in cld_res:
                data_2d[cname] = carr
            has_cld = 1
        except Exception:
            has_cld = 0

    if not has_cld:
        for cname, _ in CLOUD_FIELDS:
            data_2d[cname] = np.zeros(shape2d, dtype=np.float32)

    # 24 saatlik toplam yagis
    if fhr >= 24:
        def _download_apcp(h):
            p_url = s3_file_url(ymd, hr, h)
            p_idx = parse_idx(http_get(p_url + ".idx").decode("utf-8", errors="ignore"))
            exact_pat = f":APCP:surface:{h - 6}-{h} hour acc"
            try:
                _, _, p_arr = fetch_grib_field_global(p_url, p_idx, exact_pat)
            except ValueError:
                _, _, p_arr = fetch_grib_field_global(p_url, p_idx, ":APCP:surface:")
            return np.maximum(p_arr, 0.0)

        with ThreadPoolExecutor(max_workers=4) as pool:
            buckets = list(pool.map(_download_apcp, (fhr - 18, fhr - 12, fhr - 6, fhr)))
        data_2d["apcp24"] = sum(buckets)
    else:
        data_2d["apcp24"] = np.zeros(shape2d, dtype=np.float32)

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
        v_lev.axis = "Z"
        v_lev[:] = LEVELS

        v_lat = ds.createVariable("lat", "f4", ("lat",))
        v_lat.units = "degrees_north"
        v_lat.axis = "Y"
        v_lat[:] = lat

        v_lon = ds.createVariable("lon", "f4", ("lon",))
        v_lon.units = "degrees_east"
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

    return has_cld


def crop_png_to_border(path: str):
    """Siyah cercevenin disindaki saf beyaz kenar bosluklarini piksel duzeyinde kirpar."""
    with Image.open(path) as img:
        rgb = img.convert("RGB")
        bg = Image.new("RGB", rgb.size, (255, 255, 255))
        diff = ImageChops.difference(rgb, bg)
        bbox = diff.getbbox()
        if bbox:
            rgb.crop(bbox).save(path, format="PNG", optimize=True)


def process_one_hour(args):
    run_date, run_hr, run_dt_iso, fhr, mpdset = args
    run_dt = datetime.fromisoformat(run_dt_iso)
    valid_dt = run_dt + timedelta(hours=fhr)
    wday = valid_dt.strftime("%a").upper()
    fhr_tag = f"{fhr:02d}hr"
    nc_path = f"/tmp/gfs_global_{fhr_tag}.nc"

    t0 = time.time()
    try:
        has_cld = build_step_netcdf(run_date, run_hr, fhr, valid_dt, nc_path)
        t_dl = time.time() - t0

        cmd = [
            "grads", "-blc",
            f"run scripts/wxmaps_cola_euro.gs {nc_path} {run_date} {run_hr} {fhr} {fhr_tag} {wday} {OUT_DIR} {mpdset} {has_cld}"
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if res.returncode != 0:
            print(res.stdout, flush=True)
            print(res.stderr, flush=True)
            raise RuntimeError(f"[+{fhr_tag}] GrADS hata kodu: {res.returncode}")

        cards = [1, 2, 4, 5, 6, 7, 8]
        if fhr >= 24:
            cards.append(3)

        missing = []
        for reg in REGIONS:
            for c in cards:
                p = os.path.join(OUT_DIR, f"{reg}{c}.{fhr_tag}.png")
                if not os.path.isfile(p) or os.path.getsize(p) < 5000:
                    missing.append(p)
                else:
                    crop_png_to_border(p)

        if missing:
            print(res.stdout, flush=True)
            raise RuntimeError(f"[+{fhr_tag}] Eksik PNG dosyalari: {missing[:6]} (toplam {len(missing)})")

        print(
            f"[+{fhr_tag}] 5 kita x {len(cards)} kart hazir (bulut={has_cld} | "
            f"indirme: {t_dl:.1f}s | toplam: {time.time() - t0:.1f}s)",
            flush=True,
        )
        return fhr_tag
    finally:
        if os.path.exists(nc_path):
            os.remove(nc_path)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for old_png in glob.glob(os.path.join(OUT_DIR, "*.png")):
        os.remove(old_png)

    mpdset = pick_mpdset()
    print(f"Harita veri seti: {mpdset}", flush=True)

    run_dt = find_latest_available_run()
    run_date = run_dt.strftime("%Y%m%d")
    run_hr = f"{run_dt.hour:02d}"

    t_all = time.time()
    tasks = [(run_date, run_hr, run_dt.isoformat(), fhr, mpdset) for fhr in FORECAST_HOURS]
    max_workers = min(3, os.cpu_count() or 2)
    print(f"Paralel islem basliyor: {len(tasks)} zaman adimi, {max_workers} worker...", flush=True)

    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        generated_hours = list(pool.map(process_one_hour, tasks))

    meta = {
        "run_date": run_date,
        "run_hour": run_hr,
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "regions": REGIONS,
        "hours": generated_hours,
    }
    with open(os.path.join(OUT_DIR, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    with open(os.path.join(OUT_DIR, "meta.js"), "w", encoding="utf-8") as f:
        f.write("window.WXMAPS_META = " + json.dumps(meta) + ";\n")

    print(f"TUM HARITALAR TAMAMLANDI ({(time.time() - t_all) / 60:.1f} dk)!", flush=True)


if __name__ == "__main__":
    main()
