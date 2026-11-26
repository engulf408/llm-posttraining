"""13-gram 重叠检查：确认 GSM8K test 没有泄漏到 train/dev。

用法：
  python data/check_contamination.py
  python data/check_contamination.py --n 13 --processed data/processed
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from utils import read_jsonl  # noqa: E402


def tokens(text: str):
    """归一化后切 token：小写字母/数字，其余当作分隔符。"""
    return re.findall(r"[a-z0-9]+", text.lower())


def ngrams(text: str, n: int):
    toks = tokens(text)
    if len(toks) < n:
        return set()
    return {" ".join(toks[i : i + n]) for i in range(len(toks) - n + 1)}


def overlap_ratio(ref_texts, test_texts, n: int):
    """test 中有多少比例的问题与 ref 有重叠的 n-gram。"""
    ref_grams = set()
    for t in ref_texts:
        ref_grams |= ngrams(t, n)
    hit = sum(1 for t in test_texts if ngrams(t, n) & ref_grams)
    return hit / max(1, len(test_texts)), hit


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--processed", default=str(ROOT / "data" / "processed"))
    p.add_argument("--n", type=int, default=13)
    args = p.parse_args()

    d = Path(args.processed)
    train = read_jsonl(d / "train.jsonl")
    dev = read_jsonl(d / "dev.jsonl")
    test = read_jsonl(d / "test.jsonl")
    ref = [r["question"] + "\n" + r["answer"] for r in train + dev]
    tests = [r["question"] + "\n" + r["answer"] for r in test]

    q_ratio, q_hit = overlap_ratio([r["question"] for r in train + dev], [r["question"] for r in test], args.n)
    full_ratio, full_hit = overlap_ratio(ref, tests, args.n)

    print(f"题干 {args.n}-gram 重叠率: {q_ratio:.4%} ({q_hit}/{len(test)})")
    print(f"题干+答案 {args.n}-gram 重叠率: {full_ratio:.4%} ({full_hit}/{len(test)})")
    if q_ratio > 0.005:
        print("警告：题干重叠率偏高，检查一下数据划分！")
    elif full_ratio > 0.02:
        print("警告：题干+答案 13-gram 重叠率 > 2%，检查是否混入了原题。")
    elif full_ratio > 0.005:
        print(
            f"提示：题干+答案 13-gram 重叠率 {full_ratio:.2%}，属于常见句式/解题模板重合，"
            "可接受；报告里如实写明即可。"
        )
    else:
        print("结论：test 与 train/dev 基本无重叠，评测是干净的。")


if __name__ == "__main__":
    main()
