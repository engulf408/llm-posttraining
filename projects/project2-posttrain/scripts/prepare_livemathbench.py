"""P0：从 ModelScope 官方镜像准备 LiveMathBench En 200（HF 原 repo gated）。

输入：D:/models/LiveMathBench（ModelScope opencompass/LiveMathBench snapshot）
规则：202412 英文 5 文件（140 题）+ 202505/all_en（100 题），去重后 seed42 抽样 200。
输出：data/raw/test_livemathbench.jsonl + data/raw/livemathbench_source.json
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.common import question_hash  # noqa: E402

SRC = Path("D:/models/LiveMathBench")
OUT = ROOT / "data" / "raw" / "test_livemathbench.jsonl"
META = ROOT / "data" / "raw" / "livemathbench_source.json"
TEMPLATE = "问题：{q}\n请逐步推理，并在最后一行以 #### 给出最终答案。\n答案："
FILES_202412 = ["AMC_en.jsonl", "CCEE_en.jsonl", "CNMO_en.jsonl", "WLPMC_en.jsonl", "hard_en.jsonl"]


def main():
    rows = []
    for fn in FILES_202412:
        p = SRC / "202412" / fn
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                x = json.loads(line)
                rows.append({"q": x["question"], "a": x["answer"], "subset": "202412/" + fn})
    p = SRC / "202505" / "all_en.jsonl"
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            x = json.loads(line)
            rows.append({"q": x["question"], "a": x["answer"], "subset": "202505/all_en"})
    # 去重（题面 hash）
    uniq, seen = [], set()
    for r in rows:
        h = question_hash(r["q"])
        if h not in seen:
            seen.add(h)
            uniq.append(r)
    rng = random.Random(42)
    rng.shuffle(uniq)
    picked = uniq[:200]
    out = []
    for i, r in enumerate(picked):
        out.append({
            "id": f"livemathbench-{i:04d}",
            "source": "livemathbench",
            "subset": r["subset"],
            "prompt": TEMPLATE.format(q=r["q"].strip()),
            "answer": str(r["a"]).strip(),
            "group": "test",
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    meta = {
        "repo_id": "opencompass/LiveMathBench",
        "mirror": "ModelScope opencompass/LiveMathBench snapshot (D:/models/LiveMathBench)",
        "license": "CC-BY-4.0 (dataset card; non-commercial/eval-only terms recorded)",
        "hf_revision_pin": "ea05b95ab431f3ef3900ce86f864451cf5bcd699",
        "files": FILES_202412 + ["202505/all_en.jsonl"],
        "raw_rows": len(rows),
        "unique_rows": len(uniq),
        "selected": len(out),
        "seed": 42,
        "selection": "202412 English 5 files + 202505/all_en, dedupe by question hash, shuffle seed42, first 200",
        "note": "HF repo gated=auto 403；使用官方 ModelScope 镜像；不伪造",
    }
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
