"""Primary pooled paired bootstrap: four E benchmarks, average of benchmark pass@1.

用法：
  python scripts/aggregate_primary.py --a-dir results/sft --b-dir results/dapo \
    --a-prefix sft_s42 --b-prefix dapo_s42 --out primary.json
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

BENCHES = ("E_gsm8k", "E_math500", "E_gsmsymbolic", "E_livemathbench")


def load(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    preds = d.get("preds") or []
    if not preds:
        raise SystemExit(f"{path} 没有 preds")
    return {str(p["id"]): int(bool(p["ok"])) for p in preds}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a-dir", required=True)
    ap.add_argument("--b-dir", required=True)
    ap.add_argument("--a-prefix", required=True)
    ap.add_argument("--b-prefix", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--mde", type=float, default=0.015)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    diffs_by_bench = {}
    for b in BENCHES:
        a = load(Path(args.a_dir) / f"{args.a_prefix}_{b}.json")
        bb = load(Path(args.b_dir) / f"{args.b_prefix}_{b}.json")
        ids = sorted(set(a) & set(bb))
        if not ids:
            raise SystemExit(f"{b}: no common ids")
        diffs_by_bench[b] = [bb[i] - a[i] for i in ids]
    means = {b: sum(v) / len(v) for b, v in diffs_by_bench.items()}
    pooled = sum(means.values()) / len(means)
    rng = random.Random(args.seed)
    boots = []
    for _ in range(args.n_boot):
        vals = []
        for v in diffs_by_bench.values():
            s = [v[rng.randrange(len(v))] for _ in range(len(v))]
            vals.append(sum(s) / len(s))
        boots.append(sum(vals) / len(vals))
    boots.sort()
    lo, hi = boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]
    out = {
        "benchmarks": means,
        "pooled_mean_diff_b_minus_a": pooled,
        "ci95": [lo, hi],
        "mde": args.mde,
        "significant_at_mde": bool((lo > 0 or hi < 0) and abs(pooled) >= args.mde),
        "verdict": "未观察到显著差异" if (lo <= 0 <= hi or abs(pooled) < args.mde) else ("b 优于 a" if pooled > 0 else "a 优于 b"),
        "n_bench": len(means),
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
