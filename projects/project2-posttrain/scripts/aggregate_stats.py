"""题级配对 bootstrap：比较两个 eval JSON 的 pass@1，输出 mean diff / 95% CI / MDE。

用法：
  python scripts/aggregate_stats.py --a results/a.json --b results/b.json --out stats.json
需要 eval JSON 含 preds[].id/ok。
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


def load(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    preds = d.get("preds") or []
    if not preds:
        raise SystemExit(f"{path} 没有 preds；不能做题级配对检验")
    return d, {str(p["id"]): int(bool(p["ok"])) for p in preds}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--mde", type=float, default=0.015)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    da, pa = load(args.a)
    db, pb = load(args.b)
    ids = sorted(set(pa) & set(pb))
    if not ids:
        raise SystemExit("两个 eval 没有共同题 id")
    diffs = [pb[i] - pa[i] for i in ids]
    mean = sum(diffs) / len(diffs)
    rng = random.Random(args.seed)
    boots = []
    for _ in range(args.n_boot):
        s = [diffs[rng.randrange(len(diffs))] for _ in range(len(diffs))]
        boots.append(sum(s) / len(s))
    boots.sort()
    lo, hi = boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]
    out = {
        "a": args.a,
        "b": args.b,
        "n_paired": len(ids),
        "a_pass@1": sum(pa[i] for i in ids) / len(ids),
        "b_pass@1": sum(pb[i] for i in ids) / len(ids),
        "mean_diff_b_minus_a": mean,
        "ci95": [lo, hi],
        "mde": args.mde,
        "significant_at_mde": bool(lo > 0 or hi < 0) and abs(mean) >= args.mde,
        "verdict": (
            "未观察到显著差异"
            if (lo <= 0 <= hi or abs(mean) < args.mde)
            else ("b 优于 a" if mean > 0 else "a 优于 b")
        ),
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
