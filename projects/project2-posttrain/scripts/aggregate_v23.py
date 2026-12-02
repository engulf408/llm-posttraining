"""v2.3 aggregate：pass@1 / pass@8 / coverage / 多 seed 的简单汇总。

只读 JSON，不做统计推断；paired CI 仍用 aggregate_stats.py。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def read(p):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = Path(args.runs)
    out = {"pass@1": {}, "pass@8": {}, "coverage": {}}

    # 约定：runs/<method>_s<seed>/*.json
    for d in sorted(root.glob("*_s*")):
        if not d.is_dir():
            continue
        name = d.name
        p1, p8 = [], {}
        for f in d.glob("*.json"):
            x = read(f)
            if not x:
                continue
            if isinstance(x.get("pass@1"), (int, float)):
                p1.append(x["pass@1"])
            if isinstance(x.get("pass@k"), dict):
                for k, v in x["pass@k"].items():
                    p8.setdefault(k, []).append(v)
        if p1:
            out["pass@1"][name] = {"n": len(p1), "mean": sum(p1) / len(p1)}
        if p8:
            out["pass@8"][name] = {k: {"n": len(v), "mean": sum(v) / len(v)} for k, v in p8.items()}
        # risk coverage 输出：*_k12.json
        cov = []
        for f in d.glob("*_k12.json"):
            x = read(f)
            if x and isinstance(x.get("eval", {}).get("coverage"), (int, float)):
                cov.append(x["eval"]["coverage"])
        if cov:
            out["coverage"][name] = {"n": len(cov), "mean": sum(cov) / len(cov)}
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
