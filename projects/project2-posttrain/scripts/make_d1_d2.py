"""把 D dev 300 题固定拆成 D1（RL 选型/早停）和 D2（abstention 阈值校准）。

要求：
- D1/D2 题级互斥；
- E test 不参与；
- 固定 seed=42，保留题级 hash 报告。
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


def qkey(row: dict) -> str:
    text = unicodedata.normalize("NFKC", row.get("prompt") or "")
    text = " ".join(text.split()).lower()
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/processed/D.jsonl")
    ap.add_argument("--out-dir", default="data/processed")
    ap.add_argument("--n1", type=int, default=150)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rows = read_jsonl(args.data)
    keys = [qkey(r) for r in rows]
    if len(set(keys)) != len(keys):
        raise SystemExit("D 组存在重复题级 key，先查重")
    if not (0 < args.n1 < len(rows)):
        raise SystemExit(f"n1 必须在 (0,{len(rows)})，当前 {args.n1}")

    order = list(range(len(rows)))
    random.Random(args.seed).shuffle(order)
    d1_idx = set(order[: args.n1])
    d1 = [rows[i] for i in range(len(rows)) if i in d1_idx]
    d2 = [rows[i] for i in range(len(rows)) if i not in d1_idx]

    d1_keys = {qkey(r) for r in d1}
    d2_keys = {qkey(r) for r in d2}
    assert not (d1_keys & d2_keys), "D1/D2 题级交集非零"

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, part in (("D1.jsonl", d1), ("D2.jsonl", d2)):
        with open(out / name, "w", encoding="utf-8") as f:
            for r in part:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    manifest = {
        "source": args.data,
        "seed": args.seed,
        "n_total": len(rows),
        "D1": len(d1),
        "D2": len(d2),
        "D1_D2_question_intersection": len(d1_keys & d2_keys),
        "D1_file": str((out / "D1.jsonl").resolve()),
        "D2_file": str((out / "D2.jsonl").resolve()),
    }
    (out / "D1_D2_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
