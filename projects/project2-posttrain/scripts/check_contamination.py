"""13-gram 污染检查：E（test）vs 训练/调参组（A/B/G/H）。

输出 data/processed/contamination_report.json；默认阈值：E 的任一 13-gram 在训练组出现
记为候选污染，打印 top 行；P0 只报告，不自动删数据。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.common import ngrams, read_jsonl, write_json  # noqa: E402

PROC = ROOT / "data" / "processed"
TRAIN = ["A", "B", "G", "H"]


def main():
    e_rows = read_jsonl(PROC / "E.jsonl") if (PROC / "E.jsonl").exists() else []
    train_ngrams = set()
    train_counts = {}
    for g in TRAIN:
        p = PROC / f"{g}.jsonl"
        if not p.exists():
            continue
        rows = read_jsonl(p)
        for r in rows:
            gs = ngrams(r["question"], 13)
            train_ngrams |= gs
            train_counts[g] = train_counts.get(g, 0) + len(gs)
    hits = []
    for r in e_rows:
        gs = ngrams(r["question"], 13)
        inter = gs & train_ngrams
        if inter:
            hits.append({"id": r.get("id"), "eval_set": r.get("eval_set"), "overlap": len(inter),
                         "total": len(gs), "ratio": len(inter) / max(1, len(gs))})
    report = {
        "eval_rows": len(e_rows),
        "train_groups": TRAIN,
        "train_ngram_types": len(train_ngrams),
        "train_ngram_counts": train_counts,
        "eval_rows_with_overlap": len(hits),
        "overlap_ratio": len(hits) / max(1, len(e_rows)),
        "top": sorted(hits, key=lambda x: -x["ratio"])[:20],
        "threshold_note": "P0 只报告；P1 若 overlap_ratio > 0.01 需人工复核/删除",
    }
    write_json(PROC / "contamination_report.json", report)
    print(json.dumps({k: v for k, v in report.items() if k != "top"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
