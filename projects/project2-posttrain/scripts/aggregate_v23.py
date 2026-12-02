"""v2.3 aggregate：pass@1 / pass@8 / coverage / 多 seed 的简单汇总。

兼容两种布局：
- runs/<method>_s<seed>/*.json
- runs/<method>_s<seed>_<bench>.json（run_rl_eval 的平铺输出）
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


def read(p):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def method_of(path: Path) -> str:
    name = path.stem
    if "_s" in name:
        return name.split("_s", 1)[0]
    return name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = Path(args.runs)
    files = sorted(root.rglob("*.json"))
    # 排除汇总文件自身
    files = [f for f in files if f.name not in ("aggregate_v23.json",)]
    # pass@8 文件里的 pass@1 不重复计入 pass@1；单独统计 pass@8
    pass1_files = [f for f in files if "_pass8" not in f.name]
    pass8_files = [f for f in files if "_pass8" in f.name]
    p1 = defaultdict(list)
    p8 = defaultdict(lambda: defaultdict(list))
    cov = defaultdict(list)

    for f in pass1_files:
        x = read(f)
        if not x:
            continue
        method = method_of(f)
        if isinstance(x.get("pass@1"), (int, float)):
            p1[method].append(x["pass@1"])
        e = x.get("eval") if isinstance(x.get("eval"), dict) else None
        if e and isinstance(e.get("coverage"), (int, float)):
            cov[method].append(e["coverage"])
    for f in pass8_files:
        x = read(f)
        if not x:
            continue
        method = method_of(f)
        if isinstance(x.get("pass@k"), dict):
            for k, v in x["pass@k"].items():
                if isinstance(v, (int, float)):
                    p8[method][str(k)].append(v)

    out = {"files": len(files), "pass@1": {}, "pass@8": {}, "coverage": {}}
    for m, vals in sorted(p1.items()):
        out["pass@1"][m] = {"n": len(vals), "mean": sum(vals) / len(vals), "values": vals}
    for m, d in sorted(p8.items()):
        out["pass@8"][m] = {k: {"n": len(v), "mean": sum(v) / len(v)} for k, v in d.items()}
    for m, vals in sorted(cov.items()):
        out["coverage"][m] = {"n": len(vals), "mean": sum(vals) / len(vals), "values": vals}
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
