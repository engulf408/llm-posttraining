"""Paired coverage comparison: DAPO vs SFT / GRPO (K12 business).

输入两个 eval_risk_coverage.py --dump-rows 产物；按题级 id 对齐，
固定各自 D2/K12 阈值下的 accepted 状态，做题级 paired bootstrap 10k。
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


def load(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = d.get("eval", {}).get("rows")
    if not rows:
        raise SystemExit(f"{path} 缺少 eval.rows；请用 --dump-rows")
    return {str(r["id"]): r for r in rows}, d


def accepted(r, tau):
    return (not r.get("parse_fail", False)) and r.get("confidence", 0) >= tau


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True, help="baseline risk json")
    ap.add_argument("--b", required=True, help="treatment risk json")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--mde", type=float, default=0.02)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    a, da = load(args.a)
    b, db = load(args.b)
    ids = sorted(set(a) & set(b))
    if not ids:
        raise SystemExit("no common ids")
    ta = da["chosen_threshold"]
    tb = db["chosen_threshold"]
    diffs = [int(accepted(b[i], tb)) - int(accepted(a[i], ta)) for i in ids]
    mean = sum(diffs) / len(diffs)
    rng = random.Random(args.seed)
    boots = []
    for _ in range(args.n_boot):
        s = [diffs[rng.randrange(len(diffs))] for _ in range(len(diffs))]
        boots.append(sum(s) / len(s))
    boots.sort()
    lo, hi = boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]
    out = {
        "a": args.a, "b": args.b, "n_paired": len(ids),
        "tau_a": ta, "tau_b": tb,
        "a_coverage": sum(int(accepted(a[i], ta)) for i in ids) / len(ids),
        "b_coverage": sum(int(accepted(b[i], tb)) for i in ids) / len(ids),
        "mean_diff_b_minus_a": mean,
        "ci95": [lo, hi],
        "mde": args.mde,
        "verdict": (
            "未观察到显著差异"
            if (lo <= 0 <= hi or abs(mean) < args.mde)
            else ("b coverage 更高" if mean > 0 else "a coverage 更高")
        ),
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
