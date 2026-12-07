"""Download INMET yearly hourly archives and keep only the Paraná and Santa Catarina station files.

usage: python tools/fetch_inmet.py FIRST_YEAR LAST_YEAR
Files go to $GBS_DATA/raw/inmet/<year>/ (GBS_DATA defaults to ~/data/berth).
"""
import http.client
import io
import os
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://portal.inmet.gov.br/uploads/dadoshistoricos/{year}.zip"
KEEP = ("_S_PR_", "_S_SC_")


def data_dir() -> Path:
    return Path(os.environ.get("GBS_DATA", Path.home() / "data" / "berth"))


def fetch(year: int) -> int:
    out = data_dir() / "raw" / "inmet" / str(year)
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        return len(list(out.iterdir()))
    req = urllib.request.Request(URL.format(year=year), headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                blob = r.read()
            break
        except (http.client.IncompleteRead, OSError):
            if attempt == 3:
                raise
    n = 0
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for info in z.infolist():
            name = Path(info.filename).name
            if any(k in name.upper() for k in KEEP):
                (out / name).write_bytes(z.read(info))
                n += 1
    return n


if __name__ == "__main__":
    a, b = int(sys.argv[1]), int(sys.argv[2])
    for y in range(a, b + 1):
        print(y, fetch(y), "station files", flush=True)
