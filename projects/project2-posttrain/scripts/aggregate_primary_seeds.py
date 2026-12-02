"""Aggregate per-seed primary comparison JSONs into 2-seed mean/range."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    rows = []
    for p in args.inputs:
        if Path(p).exists():
            rows.append(json.loads(Path(p).read_text(encoding="utf-8")))
    vals = [r["pooled_mean_diff_b_minus_a"] for r in rows]
    if not vals:
        raise SystemExit("no inputs")
    out = {
        "n_seeds": len(vals),
        "per_seed": vals,
        "mean": sum(vals) / len(vals),
        "min": min(vals),
        "max": max(vals),
        "estimand": "benchmark equal-weight macro, paired question-level bootstrap",
        "seed_jsons": args.inputs,
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
