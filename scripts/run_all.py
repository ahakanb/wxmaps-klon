import json
import os
import subprocess
import time
import urllib.request
from datetime import datetime, timedelta, timezone

OUT_DIR = "site/maps"
FORECAST_HOURS = [0, 24, 48, 72, 96, 120, 144]  # Istersen 6 veya 12 saatlik adim yapabilirsin


def find_latest_available_run():
    """NOMADS uzerinde erisilebilir en guncel GFS 0p25 kosusunu bulur."""
    now = datetime.now(timezone.utc)
    base_hr = (now.hour // 6) * 6
    candidate = now.replace(hour=base_hr, minute=0, second=0, microsecond=0)

    for back in range(6):
        dt = candidate - timedelta(hours=6 * back)
        ymd = dt.strftime("%Y%m%d")
        hr = f"{dt.hour:02d}"
        dds_url = f"https://nomads.ncep.noaa.gov/dods/gfs_0p25/gfs{ymd}/gfs_0p25_{hr}z.dds"
        try:
            req = urllib.request.Request(dds_url, method="GET")
            with urllib.request.urlopen(req, timeout=20) as resp:
                if resp.status == 200 and b"Dataset" in resp.read(200):
                    print(f"Hazir GFS kosusu bulundu: {ymd} {hr}Z")
                    return dt
        except Exception as e:
            print(f"{ymd} {hr}Z henuz hazir degil ({e}), onceki kosu deneniyor...")
    raise RuntimeError("NOMADS uzerinde guncel GFS kosusu bulunamadi.")


def run_grads_with_retry(cmd, retries=3):
    for attempt in range(1, retries + 1):
        try:
            subprocess.run(cmd, check=True, timeout=180)
            return
        except Exception as e:
            print(f"Deneme {attempt}/{retries} basarisiz: {e}")
            if attempt == retries:
                raise
            time.sleep(10)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    run_dt = find_latest_available_run()
    run_date = run_dt.strftime("%Y%m%d")
    run_hr = f"{run_dt.hour:02d}"

    generated_hours = []
    for fhr in FORECAST_HOURS:
        tidx = (fhr // 3) + 1
        valid_dt = run_dt + timedelta(hours=fhr)
        wday = valid_dt.strftime("%a").upper()
        fhr_tag = f"{fhr:02d}hr"

        cmd = [
            "grads", "-blc",
            f"run scripts/wxmaps_cola_euro.gs {run_date} {run_hr} {tidx} {fhr_tag} {wday} {OUT_DIR}"
        ]
        print(f"Ciziliyor: +{fhr_tag} (t={tidx})...")
        run_grads_with_retry(cmd)
        generated_hours.append(fhr_tag)

    meta = {
        "run_date": run_date,
        "run_hour": run_hr,
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "hours": generated_hours,
    }
    with open(os.path.join(OUT_DIR, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print("Tamamlandi:", meta)


if __name__ == "__main__":
    main()
