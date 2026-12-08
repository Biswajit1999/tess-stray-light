"""Audit frozen TESS SPOC receipts before using local FITS files.

AI-assisted implementation; scientific review required. No archive downloads.
Run from the repository root: python scripts/verify_observation_manifest.py
Run built-in synthetic regression fixtures: python scripts/verify_observation_manifest.py --self-test
A passing receipt verifies bytes, not FITS science, sector coverage or independent truth.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import tempfile
from pathlib import Path

PRODUCT = re.compile(r"tess\d{13}-s\d{4}-\d{16}-\d{4}-s_lc")
HEX256 = re.compile(r"[0-9a-fA-F]{64}")


def audit(manifest: Path, raw_dir: Path) -> dict:
    with manifest.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, strict=True)
        fields = reader.fieldnames or []
        required = {"product_id", "sha256", "file_size_bytes"}
        if len(fields) != len(set(fields)) or not required.issubset(fields):
            raise ValueError("manifest requires unique headers and all receipt fields")
        rows = list(reader)
    if not rows:
        raise ValueError("empty observation manifest")
    seen = set()
    records = []
    for row in rows:
        product = row.get("product_id") or ""
        if None in row or any(value is None for value in row.values()):
            records.append({"product_id": product, "status": "invalid_receipt"})
            continue
        checksum = row.get("sha256", "")
        try:
            size = int(row.get("file_size_bytes", ""))
        except (TypeError, ValueError):
            size = -1
        if not PRODUCT.fullmatch(product) or not HEX256.fullmatch(checksum) or size <= 0:
            records.append({"product_id": product, "status": "invalid_receipt"})
            continue
        if product in seen:
            records.append({"product_id": product, "status": "duplicate_receipt"})
            continue
        seen.add(product)
        path = raw_dir / (product + ".fits")
        if not path.is_file():
            status = "missing_file"
        elif path.stat().st_size != size:
            status = "size_mismatch"
        else:
            digest = hashlib.sha256()
            with path.open("rb") as handle:
                while chunk := handle.read(1024 * 1024):
                    digest.update(chunk)
            status = "verified" if digest.hexdigest() == checksum.lower() else "checksum_mismatch"
        records.append({"product_id": product, "status": status})
    return {"n_receipts": len(rows), "n_verified": sum(r["status"] == "verified" for r in records),
            "all_verified": all(r["status"] == "verified" for r in records), "records": records}


def self_test() -> None:
    # Synthetic byte fixture only; not an astronomical FITS product.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        product = "tess2021175071901-s0040-0000010002018424-0211-s_lc"
        path = root / (product + ".fits")
        manifest = root / "manifest.csv"
        payload = b"test bytes"
        checksum = hashlib.sha256(payload).hexdigest()
        header = "product_id,sha256,file_size_bytes\n"
        row = f"{product},{checksum},{len(payload)}\n"
        manifest.write_text(header + row, encoding="utf-8")
        assert audit(manifest, root)["records"][0]["status"] == "missing_file"
        path.write_bytes(payload)
        assert audit(manifest, root)["all_verified"]
        path.write_bytes(b"x" * len(payload))
        assert audit(manifest, root)["records"][0]["status"] == "checksum_mismatch"
        path.write_bytes(b"x")
        assert audit(manifest, root)["records"][0]["status"] == "size_mismatch"
        path.write_bytes(payload)
        manifest.write_text(header + row + row, encoding="utf-8")
        result = audit(manifest, root)
        assert not result["all_verified"] and result["records"][1]["status"] == "duplicate_receipt"
        manifest.write_text(header + "../unsafe," + checksum + ",10\n", encoding="utf-8")
        assert audit(manifest, root)["records"][0]["status"] == "invalid_receipt"

        # Structural corruption must not be treated as a valid receipt.
        for invalid_header in (
            "product_id,sha256,sha256,file_size_bytes\n",
            "product_id,sha256\n",
        ):
            manifest.write_text(invalid_header + row, encoding="utf-8")
            try:
                audit(manifest, root)
            except ValueError:
                pass
            else:
                raise AssertionError("invalid manifest header accepted")
        manifest.write_text(header + row.rstrip("\n") + ",extra\n", encoding="utf-8")
        assert audit(manifest, root)["records"][0]["status"] == "invalid_receipt"
        manifest.write_text(
            "product_id,file_size_bytes,sha256\n" + f"{product},{len(payload)}\n",
            encoding="utf-8",
        )
        assert audit(manifest, root)["records"][0]["status"] == "invalid_receipt"
        manifest.write_text(header + '"unterminated\n', encoding="utf-8")
        try:
            audit(manifest, root)
        except csv.Error:
            pass
        else:
            raise AssertionError("malformed quoted record accepted")


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=root / "data/manifest.csv")
    parser.add_argument("--raw-dir", type=Path, default=root / "data/raw")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        print("Eleven synthetic receipt checks passed.")
        return 0
    try:
        result = audit(args.manifest, args.raw_dir)
    except (ValueError, csv.Error) as exc:
        print(json.dumps({"all_verified": False, "error": str(exc)}, indent=2))
        return 1
    print(json.dumps(result, indent=2))
    return 0 if result["all_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
