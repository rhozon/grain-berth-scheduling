"""Fetch the ANTAQ berthing tables 2018-2024 from the Zenodo mirror without downloading the whole 5.5 GB archive.

The official ANTAQ download host was offline in December 2026. The mirror (Pacheco et al. 2026,
doi:10.5281/zenodo.20549160, CC-BY-4.0) redistributes the raw ANTAQ tables unmodified; only the
members listed in WANT are read, through HTTP range requests on the zip.

usage: python tools/fetch_antaq.py
Files go to $GBS_DATA/raw/antaq/ (GBS_DATA defaults to ~/data/berth).
"""
import io
import os
import urllib.request
import zipfile
from pathlib import Path

URL = "https://zenodo.org/records/20549767/files/antaq-turnaround-data-v1.2.zip?download=1"
WANT = ("Atracacao.txt", "TemposAtracacao.txt", "TemposAtracacaoParalisacao.txt", "Carga.txt", "Mercadoria.txt")


class RangeFile(io.RawIOBase):
    """Seekable read-only view of a remote file served with HTTP range support."""

    def __init__(self, url: str):
        self.url, self.p = url, 0
        req = urllib.request.Request(url, headers={"Range": "bytes=0-0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            self.size = int(r.headers["Content-Range"].split("/")[1])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.p

    def seek(self, off, whence=0):
        self.p = off if whence == 0 else (self.p + off if whence == 1 else self.size + off)
        return self.p

    def read(self, n=-1):
        if self.p >= self.size:
            return b""
        if n < 0 or self.p + n > self.size:
            n = self.size - self.p
        for attempt in range(4):
            try:
                req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.p}-{self.p + n - 1}"})
                with urllib.request.urlopen(req, timeout=300) as r:
                    data = r.read()
                break
            except OSError:
                if attempt == 3:
                    raise
        self.p += len(data)
        return data

    def readinto(self, b):
        d = self.read(len(b))
        b[: len(d)] = d
        return len(d)


def main() -> None:
    out = Path(os.environ.get("GBS_DATA", Path.home() / "data" / "berth")) / "raw" / "antaq"
    out.mkdir(parents=True, exist_ok=True)
    z = zipfile.ZipFile(io.BufferedReader(RangeFile(URL), buffer_size=8 << 20))
    for info in z.infolist():
        name = Path(info.filename).name
        if "/raw/" in info.filename and any(name.endswith(w) and not name.endswith("_" + w) for w in WANT):
            target = out / name
            if target.exists() and target.stat().st_size == info.file_size:
                continue
            with z.open(info) as src, open(target, "wb") as dst:
                while chunk := src.read(8 << 20):
                    dst.write(chunk)
            print(name, info.file_size, flush=True)


if __name__ == "__main__":
    main()
