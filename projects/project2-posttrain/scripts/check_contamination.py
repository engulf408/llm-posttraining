"""13-gram 污染检查（word 口径，项目 1 一致）：E vs 训练/调参组。

当前 processed schema 用 `prompt`（不是 `question`）；输出 data/processed/contamination_word13_recomputed.json。
P0 报告以 data/processed/contamination_13gram.json（数据管线生成）为准；本脚本提供独立复算。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.common import read_jsonl, write_json  # noqa: E402

PROC = ROOT / "data" / "processed"
REFS = ["A", "B", "G", "H", "A6", "A6p"]
N = 13


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", (text or "").lower())


def wngrams(text: str, n: int = N) -> set[str]:
    w = words(text)
    return {" ".join(w[i : i + n]) for i in range(max(0, len(w) - n + 1))}


def _text(r: dict) -> str:
    return r.get("prompt") or r.get("question") or ""


def main():
    e_rows = read_jsonl(PROC / "E.jsonl") if (PROC / "E.jsonl").exists() else []
    e_grams = [wngrams(_text(r)) for r in e_rows]
    pairs = []
    for ref in REFS:
        p = PROC / f"{ref}.jsonl"
        if not p.exists():
            pairs.append({"ref": ref, "status": "missing"})
            continue
        ref_grams = set()
        for r in read_jsonl(p):
            ref_grams |= wngrams(_text(r))
        hit_rows_q = sum(1 for gs in e_grams if gs & ref_grams)
        pairs.append({
            "ref": ref,
            "ref_rows": len(read_jsonl(p)),
            "eval_rows": len(e_rows),
            "question_overlap_rows": hit_rows_q,
            "question_overlap_ratio": hit_rows_q / max(1, len(e_rows)),
        })
    report = {"n": N, "tokenization": "re.findall(r'[a-z0-9]+', text.lower())", "eval_group": "E", "pairs": pairs}
    write_json(PROC / "contamination_word13_recomputed.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
