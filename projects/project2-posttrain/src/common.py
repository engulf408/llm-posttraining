"""项目 2.0 通用工具：种子、JSONL、hash/13-gram、分组契约。

只依赖标准库；不导入 GPU 库，保证 P0 数据/单测可在 CPU 跑。
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from pathlib import Path
from typing import Any, Iterable

GROUPS = ("A", "B", "C", "D", "E", "F", "G", "H")
TRAIN_GROUPS = ("A", "B", "G", "H")  # G/H 只用于 tuning，单独排除
EVAL_ONLY_GROUPS = ("E",)


def set_seed(seed: int = 42) -> None:
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except Exception:
        pass


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_prompt(text: str) -> str:
    """题面规范化：去多余空白/标点差异，作为题级 hash 的输入。"""
    text = text.strip().replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def question_hash(question: str) -> str:
    """题级 hash：优先用题干；调用方可在前面拼 source 做命名空间。"""
    return sha256_text(normalize_prompt(question))


def ngrams(text: str, n: int = 13) -> set[str]:
    text = normalize_prompt(text)
    text = re.sub(r"\s+", " ", text)
    if len(text) < n:
        return {text} if text else set()
    return {text[i : i + n] for i in range(len(text) - n + 1)}


def ngram_overlap(a: str, b: str, n: int = 13) -> float:
    ga, gb = ngrams(a, n), ngrams(b, n)
    if not ga or not gb:
        return 0.0
    return len(ga & gb) / min(len(ga), len(gb))


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: str | Path, rows: Iterable[dict[str, Any]]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_json(path: str | Path, obj: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def assert_disjoint(name_to_hashes: dict[str, set[str]]) -> dict[str, int]:
    """断言 A–H 题级 hash 两两交集为 0，返回交集计数（应全 0）。"""
    names = sorted(name_to_hashes)
    out: dict[str, int] = {}
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            out[f"{a}&{b}"] = len(name_to_hashes[a] & name_to_hashes[b])
    bad = {k: v for k, v in out.items() if v}
    if bad:
        raise AssertionError(f"题级 hash 交集非零: {bad}")
    return out
