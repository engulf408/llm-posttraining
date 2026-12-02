"""从 E-GSM8K 抽固定业务评测子集（K12 proxy），默认 500 题，seed=42。"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import unicodedata
from pathlib import Path


def read_jsonl(p):
    return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]


def qkey(r):
    t = unicodedata.normalize("NFKC", r.get("prompt") or "")
    t = " ".join(t.split()).lower()
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/processed/E_gsm8k.jsonl")
    ap.add_argument("--out", default="data/processed/E_business.jsonl")
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    rows = read_jsonl(args.data)
    if len(rows) < args.n:
        raise SystemExit(f"E_gsm8k 不足: {len(rows)} < {args.n}")
    order = list(range(len(rows)))
    random.Random(args.seed).shuffle(order)
    selected = [rows[i] for i in order[: args.n]]
    keys = {qkey(r) for r in selected}
    with open(args.out, "w", encoding="utf-8") as f:
        for i, r in enumerate(selected):
            x = dict(r)
            x["id"] = f"e-business-{i:04d}"
            x["source"] = "gsm8k_test_e_business"
            x["group"] = "E_BUSINESS"
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    manifest = {
        "source": args.data,
        "n": len(selected),
        "seed": args.seed,
        "question_sha256_set": sorted(keys)[:3],
        "out": str(Path(args.out)),
    }
    Path(args.out).parent.joinpath("E_business_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
