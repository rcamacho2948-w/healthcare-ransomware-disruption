"""Download Ransomware Decade v1.0.0 (Zenodo 10.5281/zenodo.15571866) and verify MD5.

Only the three small files needed here are fetched (not the 4.8 GB data.zip).
The dataset is CC BY-NC-ND 4.0, so it is downloaded rather than redistributed.
"""
import hashlib
import sys
import urllib.request

from common import RAW

BASE = "https://zenodo.org/api/records/15571866/files/{}/content"
FILES = {
    "incidents.csv": "0937ce926fae9da1b901ebb8f8b27c3c",
    "schema.json": "4d85b5bf4cab1cc4c1025e3bb947c4fd",
    "incidents.zip": "de2420cf705c8d98de5c8b30c3b60998",
}


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for name, want in FILES.items():
        dest = RAW / name
        if not (dest.exists() and md5(dest) == want):
            print(f"downloading {name} ...")
            urllib.request.urlretrieve(BASE.format(name), dest)
        got = md5(dest)
        if got != want:
            sys.exit(f"checksum mismatch for {name}: {got} != {want}")
        print(f"ok  {name}  md5={got}")


if __name__ == "__main__":
    main()
