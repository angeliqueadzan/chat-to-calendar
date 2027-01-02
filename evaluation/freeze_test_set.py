"""Membekukan test set. Jalankan HANYA setelah semua baris disetujui.

    python evaluation/freeze_test_set.py --approved-by "Michelina Patricia Simangunsong"

Hash = SHA-256 isi file dengan akhir baris LF (agar sama di Windows dan Linux).
"""
import argparse
import hashlib
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data/processed"
HASHES = HERE / "test_hashes.txt"
FILES = ("test.jsonl", "test_legacy_40.jsonl")


def sha256(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--approved-by", required=True)
    args = ap.parse_args()
    if HASHES.exists():
        raise SystemExit("Sudah dibekukan: test_hashes.txt ada. Tidak ditimpa.")
    lines = [f"# dibekukan {datetime.now().astimezone().isoformat(timespec='seconds')} oleh {args.approved_by}"]
    lines += [f"{sha256(DATA / name)}  {name}" for name in FILES]
    HASHES.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
