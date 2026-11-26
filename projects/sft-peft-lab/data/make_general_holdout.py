"""从课程预训练语料里切一份 held-out 通用语料，用于 eval_ppl.py 的遗忘指标。

输入：jsonl，每行 {"text": "..."}
输出：data/general_holdout.jsonl（UTF-8，每行 {"text": ...}）

用法：
  python data/make_general_holdout.py --src <课程语料.jsonl> --out data/general_holdout.jsonl --n 2000
"""

import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--src", required=True, help="课程预训练语料 jsonl")
    p.add_argument("--out", default=str(ROOT / "data" / "general_holdout.jsonl"))
    p.add_argument("--n", type=int, default=2000, help="抽取多少条")
    p.add_argument("--min-chars", type=int, default=200)
    p.add_argument("--max-chars", type=int, default=2000)
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    rng = random.Random(args.seed)
    picked = []
    with open(args.src, encoding="utf-8") as f:
        for line in f:
            if len(picked) >= args.n:
                break
            line = line.strip()
            if not line:
                continue
            # 蓄水池抽样，避免一次读入 335MB
            try:
                text = json.loads(line)["text"]
            except (json.JSONDecodeError, KeyError):
                continue
            if not (args.min_chars <= len(text) <= args.max_chars):
                continue
            if len(picked) < args.n:
                picked.append(text)
            else:
                j = rng.randrange(args.n)
                # 简化：随机替换（近似蓄水池）
                if rng.random() < 0.3:
                    picked[j] = text

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for text in picked:
            f.write(json.dumps({"text": text}, ensure_ascii=False) + "\n")
    total = sum(len(t) for t in picked)
    print(f"写入 {out}：{len(picked)} 条，约 {total/1024:.0f} KB")


if __name__ == "__main__":
    main()
