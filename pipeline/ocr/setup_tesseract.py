#!/usr/bin/env python3
"""Install a portable Tesseract 5 + tessdata_best models without admin rights.

Downloads the UB Mannheim Windows installer, extracts it with 7-Zip (no install,
no admin), and fetches tessdata_best traineddata for eng / hin / san / osd.

Default target: ~/.capy/work/ocr-tools/tess  (override with --dir or GRANTHAKOSHA_OCR_TOOLS)

Usage:
  python pipeline/ocr/setup_tesseract.py
  python pipeline/ocr/setup_tesseract.py --check
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ocr_common import TESS_DIR, TESS_EXE, TESSDATA_DIR, TOOLS_DIR, UA, human_bytes, log  # noqa: E402

INSTALLER_URL = "https://digi.bib.uni-mannheim.de/tesseract/tesseract-ocr-w64-setup-5.4.0.20240606.exe"
TESSDATA_BEST = "https://github.com/tesseract-ocr/tessdata_best/raw/main/{lang}.traineddata"
LANGS = ("eng", "hin", "san", "osd")
SEVEN_ZIP_CANDIDATES = [
    r"C:\Program Files\7-Zip\7z.exe",
    r"C:\Program Files (x86)\7-Zip\7z.exe",
    "7z",
]


def find_7z() -> str | None:
    for c in SEVEN_ZIP_CANDIDATES:
        if Path(c).exists():
            return c
        w = shutil.which(c)
        if w:
            return w
    return None


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r, tmp.open("wb") as f:
        shutil.copyfileobj(r, f, length=1024 * 1024)
    tmp.replace(dest)


def check() -> bool:
    if not TESS_EXE.exists():
        print(f"tesseract not found at {TESS_EXE}")
        return False
    r = subprocess.run([str(TESS_EXE), "--version"], capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[0] if r.stdout else r.stderr.strip())
    r = subprocess.run([str(TESS_EXE), "--list-langs"], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())
    return r.returncode == 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(TESS_DIR), help="target directory for the portable tesseract")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.check:
        return 0 if check() else 1

    target = Path(args.dir)
    exe = target / "tesseract.exe"
    if not exe.exists():
        seven = find_7z()
        if not seven:
            print("7-Zip not found; install 7-Zip or extract the installer manually.", file=sys.stderr)
            return 1
        installer = TOOLS_DIR / "tesseract-setup.exe"
        if not installer.exists() or installer.stat().st_size < 40_000_000:
            print(f"downloading {INSTALLER_URL}")
            download(INSTALLER_URL, installer)
        print(f"extracting {installer} -> {target}")
        target.mkdir(parents=True, exist_ok=True)
        subprocess.run([seven, "x", str(installer), f"-o{target}", "-y"], check=True, stdout=subprocess.DEVNULL)
    else:
        print(f"tesseract already extracted at {exe}")

    tessdata = target / "tessdata"
    tessdata.mkdir(parents=True, exist_ok=True)
    for lang in LANGS:
        dest = tessdata / f"{lang}.traineddata"
        if dest.exists() and dest.stat().st_size > 1_000_000:
            print(f"  {lang}.traineddata present ({human_bytes(dest.stat().st_size)})")
            continue
        print(f"  downloading {lang}.traineddata (tessdata_best)")
        download(TESSDATA_BEST.format(lang=lang), dest)
        print(f"  {lang}.traineddata {human_bytes(dest.stat().st_size)}")

    r = subprocess.run([str(exe), "--version"], capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[0] if r.stdout else r.stderr.strip())
    r = subprocess.run([str(exe), "--list-langs"], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())
    log(f"tesseract ready at {exe}", "setup.log")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
