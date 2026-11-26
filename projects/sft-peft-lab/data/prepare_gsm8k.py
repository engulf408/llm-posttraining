"""把 GSM8K 转成本项目统一的 jsonl 格式，并划出 dev（用于 lr 选择）。

数据来源两种：
1. hf（默认）：通过 datasets 加载 openai/gsm8k（国内设置 HF_ENDPOINT=https://hf-mirror.com）
2. local：读取 data/raw/train.jsonl、data/raw/test.jsonl（需要自己准备）

输出（data/processed/）：
  train.jsonl  {id, question, answer, gold}
  dev.jsonl    从 train 随机划出 dev_size 条（默认 200）
  test.jsonl   完整 test（1319 条）

用法：
  python data/prepare_gsm8k.py
  python data/prepare_gsm8k.py --source local --raw-dir data/raw
"""

import argparse
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from utils import extract_gold, read_jsonl, write_jsonl  # noqa: E402


def load_hf(hf_endpoint: str):
    if hf_endpoint:
        os.environ["HF_ENDPOINT"] = hf_endpoint
    from datasets import load_dataset

    ds = load_dataset("openai/gsm8k", "main")
    train = [{"question": r["question"], "answer": r["answer"]} for r in ds["train"]]
    test = [{"question": r["question"], "answer": r["answer"]} for r in ds["test"]]
    return train, test


def load_local(raw_dir: Path):
    train_path = raw_dir / "train.jsonl"
    test_path = raw_dir / "test.jsonl"
    if not train_path.exists() or not test_path.exists():
        raise SystemExit(
            f"没找到 {train_path} 或 {test_path}。\n"
            "可以改用默认的 --source hf（需能访问 hf-mirror），"
            "或从 https://github.com/openai/grade-school-math 下载 jsonl 放到 data/raw/。"
        )
    train = read_jsonl(train_path)
    test = read_jsonl(test_path)
    return train, test


def to_rows(items, start_id=0):
    rows = []
    for item in items:
        gold = extract_gold(item["answer"])
        if gold is None:
            continue
        rows.append(
            {
                "id": start_id + len(rows),
                "question": item["question"],
                "answer": item["answer"],
                "gold": gold,
            }
        )
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", choices=["hf", "local"], default="hf")
    p.add_argument("--raw-dir", default=str(ROOT / "data" / "raw"))
    p.add_argument("--out-dir", default=str(ROOT / "data" / "processed"))
    p.add_argument("--dev-size", type=int, default=200)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--hf-endpoint", default="https://hf-mirror.com")
    args = p.parse_args()

    if args.source == "hf":
        train_items, test_items = load_hf(args.hf_endpoint)
    else:
        train_items, test_items = load_local(Path(args.raw_dir))

    train_rows = to_rows(train_items, 0)
    test_rows = to_rows(test_items, len(train_rows))

    rng = random.Random(args.seed)
    idx = list(range(len(train_rows)))
    rng.shuffle(idx)
    dev_idx = set(idx[: args.dev_size])
    dev_rows = [train_rows[i] for i in range(len(train_rows)) if i in dev_idx]
    train_only = [train_rows[i] for i in range(len(train_rows)) if i not in dev_idx]

    out_dir = Path(args.out_dir)
    write_jsonl(out_dir / "train.jsonl", train_only)
    write_jsonl(out_dir / "dev.jsonl", dev_rows)
    write_jsonl(out_dir / "test.jsonl", test_rows)

    print(f"train: {len(train_only)}  dev: {len(dev_rows)}  test: {len(test_rows)}")
    print(f"输出目录: {out_dir.resolve()}")
    print("示例:", train_only[0]["question"][:60], "... =>", train_only[0]["gold"])


if __name__ == "__main__":
    main()
