"""P0 数据下载/标准化（HF mirror；失败显式记录，不伪造数据）。

用法：
  python scripts/download_data.py --only local   # 只下 gsm8k/MATH-500（小）
  python scripts/download_data.py --only all     # 加 OT3/DeepMath/GSM-Symbolic（可能受网络/限流影响）
输出：data/raw/*.jsonl + data/raw/_download_report.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from pathlib import Path

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "300")
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_FLAX", "0")

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)


def _retry(fn, tries=3, sleep=5):
    last = None
    for i in range(tries):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            last = e
            print(f"  retry {i+1}/{tries}: {type(e).__name__}: {str(e)[:200]}", flush=True)
            time.sleep(sleep * (i + 1))
    raise last


def _gold_from_gsm(answer: str) -> str | None:
    m = re.search(r"####\s*(-?\d[\d,]*(?:\.\d+)?)", answer or "")
    return m.group(1).replace(",", "") if m else None


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def download_gsm8k(report: dict) -> None:
    from datasets import load_dataset

    ds = _retry(lambda: load_dataset("openai/gsm8k", "main"))
    for split_name in ("train", "test"):
        rows = []
        for i, x in enumerate(ds[split_name]):
            gold = _gold_from_gsm(x["answer"])
            if gold is None:
                continue
            rows.append({"id": f"gsm8k_{split_name}_{i}", "source": "openai/gsm8k", "split": split_name,
                         "question": x["question"], "answer": x["answer"], "gold": gold})
        _write(RAW / f"gsm8k_{split_name}.jsonl", rows)
        report["gsm8k_" + split_name] = len(rows)


def download_math500(report: dict) -> None:
    from datasets import load_dataset

    ds = _retry(lambda: load_dataset("HuggingFaceH4/MATH-500", split="test"))
    rows = []
    for i, x in enumerate(ds):
        rows.append({"id": f"math500_{i}", "source": "HuggingFaceH4/MATH-500", "split": "test",
                     "question": x["problem"], "answer": x["solution"], "gold": x["answer"],
                     "subject": x.get("subject"), "level": x.get("level")})
    _write(RAW / "math500_test.jsonl", rows)
    report["math500_test"] = len(rows)


def download_stream(name: str, target: int, out_name: str, mapper, report: dict) -> None:
    from datasets import load_dataset

    def _take():
        ds = load_dataset(name, split="train", streaming=True)
        rows = []
        for x in ds:
            r = mapper(x, len(rows))
            if r is not None:
                rows.append(r)
            if len(rows) >= target:
                break
        return rows

    try:
        rows = _retry(_take, tries=2, sleep=10)
        _write(RAW / out_name, rows)
        report[out_name] = len(rows)
    except Exception as e:  # noqa: BLE001
        report[out_name] = f"BLOCKED: {type(e).__name__}: {str(e)[:300]}"


def map_ot3(x: dict, i: int):
    # OpenThoughts3 字段可能为 problem/solution 或 question/response；只保留 math 子集若可判
    q = x.get("problem") or x.get("question")
    a = x.get("solution") or x.get("response") or x.get("answer")
    src = str(x.get("domain") or x.get("source") or "")
    if not q or not a:
        return None
    if src and "math" not in src.lower():
        return None
    return {"id": f"ot3_{i}", "source": "open-thoughts/OpenThoughts3-1.2M", "split": "train",
            "question": q, "answer": a, "gold": None, "domain": src}


def map_deepmath(x: dict, i: int):
    q = x.get("question") or x.get("problem")
    a = x.get("answer") or x.get("solution")
    if not q or not a:
        return None
    return {"id": f"deepmath_{i}", "source": "zwhe99/DeepMath-103K", "split": "train",
            "question": q, "answer": a, "gold": str(a), "difficulty": x.get("difficulty")}


def map_gsm_symbolic(x: dict, i: int):
    q = x.get("question") or x.get("problem")
    a = x.get("answer") or x.get("solution")
    if not q:
        return None
    gold = _gold_from_gsm(str(a)) or str(a)
    return {"id": f"gsmsym_{i}", "source": "apple/GSM-Symbolic", "split": "test",
            "question": q, "answer": a, "gold": gold}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["local", "all"], default="local")
    args = ap.parse_args()
    report: dict = {"hf_endpoint": os.environ.get("HF_ENDPOINT"), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    download_gsm8k(report)
    download_math500(report)
    if args.only == "all":
        download_stream("zwhe99/DeepMath-103K", 5000, "deepmath_5k.jsonl", map_deepmath, report)
        download_stream("open-thoughts/OpenThoughts3-1.2M", 3000, "ot3_3k.jsonl", map_ot3, report)
        download_stream("apple/GSM-Symbolic", 1000, "gsm_symbolic_1k.jsonl", map_gsm_symbolic, report)
    (RAW / "_download_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
