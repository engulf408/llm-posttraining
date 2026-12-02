"""构造 K12 业务校准集：从 GSM8K train 整题抽取，仅用于 abstention 阈值校准。

重要边界：
- 这些题来自 GSM8K train，A6 SFT 臂训练时见过；因此 **K12 业务表不包含 A6**；
- A2/BC/DPO/PPO/GRPO/DAPO 均不使用 GSM8K train，因此对它们 K12 校准集是 held-out；
- E test 不参与；本脚本断言与 E 的题级交集为 0。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import unicodedata
from pathlib import Path


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def qkey(row):
    text = unicodedata.normalize("NFKC", row.get("prompt") or "")
    text = " ".join(text.split()).lower()
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/processed/A6.jsonl", help="GSM8K train 标准化文件")
    ap.add_argument("--e-data", default="data/processed/E_gsm8k.jsonl")
    # 本地合并态 E.jsonl 也可用；优先 --e-data，其次回退
    ap.add_argument("--out", default="data/processed/K12_calib.jsonl")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rows = read_jsonl(args.data)
    e_path = Path(args.e_data)
    if not e_path.exists() and Path("data/processed/E.jsonl").exists():
        e_path = Path("data/processed/E.jsonl")
    e_rows = read_jsonl(e_path) if e_path.exists() else []
    e_keys = {qkey(r) for r in e_rows}
    if len(rows) < args.n:
        raise SystemExit(f"GSM8K train 不足: {len(rows)} < {args.n}")
    order = list(range(len(rows)))
    random.Random(args.seed).shuffle(order)
    selected = [rows[i] for i in order[: args.n]]
    keys = {qkey(r) for r in selected}
    if keys & e_keys:
        raise SystemExit("K12 calibration 与 E 有题级交集")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for i, r in enumerate(selected):
            x = dict(r)
            x["id"] = f"k12-calib-{i:04d}"
            x["source"] = "gsm8k_train_k12_calib"
            x["group"] = "K12_CALIB"
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    manifest = {
        "source": args.data,
        "n": len(selected),
        "seed": args.seed,
        "E_question_intersection": len(keys & e_keys),
        "A6_training_overlap_note": "A6 SFT 已见 GSM8K train；K12 业务表排除 A6，只评 A2/BC/DPO/PPO/GRPO/DAPO",
        "out": str(out.resolve()),
    }
    (out.parent / "K12_calib_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
