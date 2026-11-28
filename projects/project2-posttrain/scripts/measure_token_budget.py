"""Qwen tokenizer 口径的 token 统计工具（P0 数据管线复用）。

设计依据：`docs/design/current/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md`
§3.1/§3.3（SFT max_len=1024，A6/A6′ 同 token 预算 ±1%）。

为什么不用 `transformers.AutoTokenizer` 作为唯一入口：
- 本机 Windows 上 torch 的 DLL 初始化偶发 WinError 1114（`c10.dll`），
  `transformers` 顶层会 import torch，导致纯计数任务被无关依赖拖垮；
- Qwen3 的 `tokenizer.json` 可以用 `tokenizers.Tokenizer.from_file` 直接加载，
  与 `AutoTokenizer(..., add_special_tokens=False)` 的计数逐条一致（P0 已对照）。
- 只有 tokenizer.json 不存在时才回退到 `transformers`。

对外 API（build_splits.py 会 import）：
    load_qwen_tokenizer(model_dir=None)
    count_tokens(text, tokenizer=None)
    count_many(texts, tokenizer=None)
    summarize_lengths(lengths)
    row_length_stats(rows, fields, tokenizer)
    response_token_sum(rows, tokenizer, field="response")

命令行：
    python scripts/measure_token_budget.py --file data/processed/MATH-TRAIN.jsonl \
        --field prompt --field response
    python scripts/measure_token_budget.py --dir data/processed --out reports/token_stats.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Iterable, Sequence

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL_DIR = Path(os.environ.get("QWEN_MODEL_DIR", r"D:\models\Qwen3-0.6B-Base"))

_TOKENIZER_CACHE: dict[str, Any] = {}


def _prepare_windows_dll_paths() -> None:
    """把 conda 的 DLL 目录加进 Windows 搜索路径（仅供 transformers 回退路径用）。"""
    if os.name != "nt":
        return
    candidates = [
        Path(sys.prefix) / "Library" / "bin",
        Path(sys.prefix) / "Lib" / "site-packages" / "torch" / "lib",
    ]
    for path in candidates:
        if path.is_dir():
            try:
                os.add_dll_directory(str(path))  # type: ignore[attr-defined]
            except (AttributeError, OSError):
                pass


def load_qwen_tokenizer(model_dir: str | Path | None = None):
    """加载 Qwen tokenizer；优先 tokenizers.Tokenizer（不 import torch）。"""
    model_dir = Path(model_dir or DEFAULT_MODEL_DIR)
    key = str(model_dir.resolve()) if model_dir.exists() else str(model_dir)
    if key in _TOKENIZER_CACHE:
        return _TOKENIZER_CACHE[key]

    tokenizer_json = model_dir / "tokenizer.json"
    if tokenizer_json.exists():
        from tokenizers import Tokenizer

        tokenizer = Tokenizer.from_file(str(tokenizer_json))
    else:
        _prepare_windows_dll_paths()
        from transformers import AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(str(model_dir), trust_remote_code=True)

    _TOKENIZER_CACHE[key] = tokenizer
    return tokenizer


def count_tokens(text: Any, tokenizer: Any = None) -> int:
    """单条文本的 Qwen token 数（不加 special tokens）。"""
    if tokenizer is None:
        tokenizer = load_qwen_tokenizer()
    if not isinstance(text, str) or not text:
        return 0
    if hasattr(tokenizer, "encode"):
        # tokenizers.Tokenizer
        return len(tokenizer.encode(text, add_special_tokens=False).ids)
    # transformers.PreTrainedTokenizerBase
    return len(tokenizer(text, add_special_tokens=False)["input_ids"])


def count_many(texts: Sequence[Any], tokenizer: Any = None) -> list[int]:
    """批量计数；tokenizers 走 encode_batch，比逐条 encode 快一个数量级。"""
    if tokenizer is None:
        tokenizer = load_qwen_tokenizer()
    if hasattr(tokenizer, "encode_batch"):
        clean = [t if isinstance(t, str) else "" for t in texts]
        encodings = tokenizer.encode_batch(clean, add_special_tokens=False)
        return [len(e.ids) for e in encodings]
    return [count_tokens(t, tokenizer) for t in texts]


def summarize_lengths(lengths: Iterable[int]) -> dict[str, Any]:
    """长度分布摘要：n/mean/p10/p50/p90/max/total。"""
    values = sorted(int(x) for x in lengths)
    if not values:
        return {"n": 0, "mean": 0.0, "p10": 0, "p50": 0, "p90": 0, "max": 0, "total": 0}

    def pct(p: float) -> int:
        idx = min(len(values) - 1, max(0, int(round(p * (len(values) - 1)))))
        return values[idx]

    return {
        "n": len(values),
        "mean": round(sum(values) / len(values), 2),
        "p10": pct(0.10),
        "p50": pct(0.50),
        "p90": pct(0.90),
        "max": values[-1],
        "total": sum(values),
    }


def row_length_stats(
    rows: Sequence[dict[str, Any]],
    fields: Sequence[str],
    tokenizer: Any = None,
) -> dict[str, Any]:
    """对 rows 的若干字段分别做 token 长度统计。"""
    if tokenizer is None:
        tokenizer = load_qwen_tokenizer()
    out: dict[str, Any] = {"rows": len(rows)}
    for field in fields:
        out[field] = summarize_lengths(count_many([r.get(field, "") for r in rows], tokenizer))
    return out


def response_token_sum(rows: Sequence[dict[str, Any]], tokenizer: Any = None, field: str = "response") -> int:
    """一行一个 response 的 token 总和（A6/A6′ token 预算口径）。"""
    if tokenizer is None:
        tokenizer = load_qwen_tokenizer()
    return sum(count_many([r.get(field, "") for r in rows], tokenizer))


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    path = Path(path)
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _main() -> int:
    parser = argparse.ArgumentParser(description="Qwen tokenizer token 统计")
    parser.add_argument("--file", default=None, help="jsonl 文件")
    parser.add_argument(
        "--field",
        action="append",
        default=None,
        help="要统计的字段，可重复；默认 prompt/response（PPL 用 text）",
    )
    parser.add_argument("--dir", default=None, help="对整个目录的 *.jsonl 逐个统计")
    parser.add_argument("--model", default=str(DEFAULT_MODEL_DIR), help="Qwen 模型目录")
    parser.add_argument("--limit", type=int, default=0, help="只统计前 N 行，0=全部")
    parser.add_argument("--out", default=None, help="结果 json 路径；不填则打印")
    args = parser.parse_args()

    tokenizer = load_qwen_tokenizer(args.model)
    fields = args.field or ["prompt", "response"]

    if args.dir:
        result: dict[str, Any] = {}
        for path in sorted(Path(args.dir).glob("*.jsonl")):
            rows = read_jsonl(path)
            if args.limit:
                rows = rows[: args.limit]
            result[path.name] = row_length_stats(rows, fields, tokenizer)
    elif args.file:
        rows = read_jsonl(args.file)
        if args.limit:
            rows = rows[: args.limit]
        result = {"file": str(Path(args.file)), "fields": list(fields), **row_length_stats(rows, fields, tokenizer)}
    else:
        parser.error("需要 --file 或 --dir")

    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"[token] 写入 {out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
