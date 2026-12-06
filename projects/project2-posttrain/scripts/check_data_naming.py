#!/usr/bin/env python3
"""Validate canonical data naming + optional physical/hash checks."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "data_aliases.json"


def sha256_16(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=None, help="processed data dir for file/hash checks")
    ap.add_argument("--require-files", action="store_true", help="fail if --data-root missing or file absent")
    args = ap.parse_args()
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    domains = set(m["domains"])
    roles = set(m["roles"])
    pat = re.compile(r"^D-(?P<domain>[A-Z]+)-(?P<role>[A-Z]+)-(?P<token>[A-Z0-9]+)$")
    errors: list[str] = []
    seen_legacy: dict[str, str] = {}
    seen_paths: dict[str, str] = {}
    seen_design: dict[str, str] = {}
    splits = m["splits"]
    for key, v in splits.items():
        mt = pat.match(key)
        if not mt:
            errors.append(f"bad canonical syntax: {key}")
            continue
        if mt.group("domain") not in domains:
            errors.append(f"bad domain: {key}")
        if mt.group("role") not in roles:
            errors.append(f"bad role: {key}")
        if "-" in mt.group("token"):
            errors.append(f"token contains hyphen: {key}")
        legacy = str(v.get("legacy", ""))
        if legacy:
            if legacy in seen_legacy:
                errors.append(f"duplicate legacy {legacy}: {seen_legacy[legacy]} / {key}")
            seen_legacy[legacy] = key
        for path in v.get("physical", []):
            if path in seen_paths:
                errors.append(f"duplicate physical path {path}: {seen_paths[path]} / {key}")
            seen_paths[path] = key
        for alias in v.get("design_aliases", []) or []:
            if alias in seen_design:
                errors.append(f"duplicate design alias {alias}: {seen_design[alias]} / {key}")
            seen_design[alias] = key
        parent = v.get("derived_from")
        if parent and parent not in splits:
            errors.append(f"missing parent {parent} for {key}")
        h = v.get("sha256_16")
        if h is not None and not re.fullmatch(r"[0-9a-f]{16}", str(h)):
            errors.append(f"bad sha256_16: {key}={h}")
        lv = v.get("local_variant") or {}
        if lv.get("path") and "local" not in str(lv.get("path", "")):
            errors.append(f"local_variant path should be local: {key}")
        if lv.get("path") and "not canonical" not in str(lv.get("note", "")).lower():
            errors.append(f"local_variant note must mark non-canonical: {key}")
    overlaps = {(o["a"], o["b"]): o for o in m.get("known_overlaps", [])}
    required = {
        ("D-BIZ-CAL-K12", "D-SFT-TRAIN-A6"): 200,
        ("D-BIZ-TEST-EBUSINESS", "D-EVAL-TEST-EGSM8K"): 500,
    }
    for a, b in required:
        if (a, b) not in overlaps and (b, a) not in overlaps:
            errors.append(f"missing required overlap: {a} / {b}")
    for (a, b), _o in overlaps.items():
        if a not in splits or b not in splits:
            errors.append(f"overlap references unknown split: {a} / {b}")
        if _o.get("intersection_rows") is None and "pending" not in str(_o.get("note", "")):
            errors.append(f"overlap rows unknown but not marked pending: {a} / {b}")
    if splits.get("D-BIZ-TEST-EBUSINESS", {}).get("allowed_use") != "business_view_only_not_second_test":
        errors.append("E_business must be business_view_only_not_second_test")
    if splits.get("D-BIZ-CAL-K12", {}).get("allowed_use") != "business_calibration_only":
        errors.append("K12 must be business_calibration_only")

    data_root = Path(args.data_root) if args.data_root else None
    if data_root:
        for key, v in splits.items():
            if v.get("server_only"):
                continue
            for rel in v.get("physical", []):
                fp = data_root / rel.replace("data/processed/", "")
                if not fp.exists():
                    errors.append(f"missing physical file {fp} for {key}")
                    continue
                if fp.name not in {p.name for p in fp.parent.iterdir()}:
                    errors.append(f"case mismatch {fp} for {key}")
                h = v.get("sha256_16")
                if h:
                    actual = sha256_16(fp)
                    if actual != h:
                        errors.append(f"hash mismatch {key}: {actual} != {h}")
        for key, v in splits.items():
            lv = v.get("local_variant") or {}
            if lv.get("path") and not v.get("server_only"):
                fp = data_root / lv["path"].replace("data/processed/", "")
                if fp.exists() and lv.get("sha256_16"):
                    actual = sha256_16(fp)
                    if actual != lv["sha256_16"]:
                        errors.append(f"local variant hash mismatch {key}: {actual} != {lv['sha256_16']}")
    elif args.require_files:
        errors.append("--require-files set but --data-root missing")

    if errors:
        print("DATA_NAMING_FAIL")
        for e in errors:
            print(" -", e)
        return 1
    scope = "SCHEMA+FILES" if data_root else "SCHEMA"
    print(f"DATA_NAMING_PASS[{scope}]: {len(splits)} splits, {len(overlaps)} overlaps")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
