#!/usr/bin/env python3
"""Validate canonical data naming manifest without touching data."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "data_aliases.json"


def main() -> int:
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    domains = set(m["domains"])
    roles = set(m["roles"])
    pat = re.compile(r"^D-(?P<domain>[A-Z]+)-(?P<role>[A-Z]+)-(?P<token>[A-Z0-9]+)$")
    errors: list[str] = []
    seen_legacy: dict[str, str] = {}
    seen_paths: dict[str, str] = {}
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
        parent = v.get("derived_from")
        if parent and parent not in splits:
            errors.append(f"missing parent {parent} for {key}")
        lv = v.get("local_variant") or {}
        if lv.get("path") and "local" not in str(lv.get("path", "")):
            errors.append(f"local_variant path should be local: {key}")
        if lv.get("path") and lv.get("note", "").lower().find("not canonical") < 0:
            errors.append(f"local_variant note must mark non-canonical: {key}")
        if key.startswith("D-EVAL-TEST-") and v.get("allowed_use") != "test_once":
            errors.append(f"E split must be test_once: {key}")
    overlaps = {(o["a"], o["b"]): o for o in m.get("known_overlaps", [])}
    required = {
        ("D-BIZ-CAL-K12", "D-SFT-TRAIN-A6"): 200,
        ("D-BIZ-TEST-EBUSINESS", "D-EVAL-TEST-EGSM8K"): 500,
    }
    for a, b in required:
        if (a, b) not in overlaps and (b, a) not in overlaps:
            errors.append(f"missing required overlap: {a} / {b}")
    for (a, b), o in overlaps.items():
        if a not in splits or b not in splits:
            errors.append(f"overlap references unknown split: {a} / {b}")
    for key, v in splits.items():
        h = v.get("sha256_16")
        if h is not None and not re.fullmatch(r"[0-9a-f]{16}", str(h)):
            errors.append(f"bad sha256_16: {key}={h}")
    if splits.get("D-BIZ-TEST-EBUSINESS", {}).get("allowed_use") != "business_view_only_not_second_test":
        errors.append("E_business must be business_view_only_not_second_test")
    if splits.get("D-BIZ-CAL-K12", {}).get("allowed_use") != "business_calibration_only":
        errors.append("K12 must be business_calibration_only")
    if errors:
        print("DATA_NAMING_FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print(f"DATA_NAMING_PASS: {len(splits)} splits, {len(overlaps)} overlaps")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
