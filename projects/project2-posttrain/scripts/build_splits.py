"""P0 数据切分：A–H 题级互斥 + A6/A6′ token 预算。

优先使用 data/raw/ot3_3k.jsonl 与 deepmath_5k.jsonl；缺失时用 GSM8K 训练集做
**functional fallback**（只用于 P0 管线验证，DATA_CARD 会标记非正式数据）。
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.common import question_hash, read_jsonl, write_json  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)
TOKENIZER = "D:/models/Qwen3-0.6B-Base"
SEED = 42


def _shuffle(rows, seed=SEED):
    rows = list(rows)
    random.Random(seed).shuffle(rows)
    return rows


def _count_tokens(rows, tokenizer_path=TOKENIZER):
    try:
        from transformers import AutoTokenizer

        tok = AutoTokenizer.from_pretrained(tokenizer_path)
        return sum(len(tok(r["question"] + "\n" + str(r.get("answer", "")))["input_ids"]) for r in rows)
    except Exception as e:  # noqa: BLE001
        print("tokenizer unavailable:", e)
        return None


def _take(rows, n, name, out, report):
    rows = rows[:n]
    write_jsonl = __import__("src.common", fromlist=["write_jsonl"]).write_jsonl
    write_jsonl(out / f"{name}.jsonl", rows)
    report[name] = len(rows)
    return rows


def main():
    report = {"seed": SEED, "sources": {}, "fallback": False, "blockers": []}
    gsm_train = read_jsonl(RAW / "gsm8k_train.jsonl") if (RAW / "gsm8k_train.jsonl").exists() else []
    gsm_test = read_jsonl(RAW / "gsm8k_test.jsonl") if (RAW / "gsm8k_test.jsonl").exists() else []
    math500 = read_jsonl(RAW / "math500_test.jsonl") if (RAW / "math500_test.jsonl").exists() else []
    ot3 = read_jsonl(RAW / "ot3_3k.jsonl") if (RAW / "ot3_3k.jsonl").exists() else []
    deepmath = read_jsonl(RAW / "deepmath_5k.jsonl") if (RAW / "deepmath_5k.jsonl").exists() else []
    gsm_sym = read_jsonl(RAW / "gsm_symbolic_1k.jsonl") if (RAW / "gsm_symbolic_1k.jsonl").exists() else []

    if not gsm_train:
        raise SystemExit("缺少 gsm8k_train.jsonl，先跑 scripts/download_data.py --only local")

    pool = _shuffle(gsm_train)
    if ot3 and deepmath:
        report["sources"] = {"A": "OT3", "B": "DeepMath", "C": "GSM8K/DeepMath held-out",
                             "D": "DeepMath held-out", "E": "GSM8K test + MATH-500",
                             "G": "OT3 tuning", "H": "DeepMath tuning"}
        A = _take(ot3, 2500, "A", OUT, report)
        G = _take(A[-200:], 200, "G", OUT, report)
        # 简化：G 从 A 尾部复制并在 A 中删除（P0 脚本；正式 P0 应重建 A）
        A = A[:-200]
        write_jsonl = __import__("src.common", fromlist=["write_jsonl"]).write_jsonl
        write_jsonl(OUT / "A.jsonl", A)
        report["A"] = len(A)
        B = _take(_shuffle(deepmath), 1500, "B", OUT, report)
        H = _take(B[:150], 150, "H", OUT, report)
        B = B[150:]
        D = _take(B[:300], 300, "D", OUT, report)
        C = _take(B[300:600], 300, "C", OUT, report)
        B = B[600:]
        write_jsonl(OUT / "B.jsonl", B)
        report["B"] = len(B)
        A6 = _take(pool[:2000], 2000, "A6", OUT, report)
        # A6′：OT3 子采样到 A6 token 预算；P0 用 tokenizer 计数后取前 N
        a6_tokens = _count_tokens(A6)
        if a6_tokens:
            acc, a6p = 0, []
            for r in ot3:
                t = _count_tokens([r])
                if t is None:
                    break
                acc += t
                a6p.append(r)
                if acc >= a6_tokens:
                    break
            write_jsonl = __import__("src.common", fromlist=["write_jsonl"]).write_jsonl
            write_jsonl(OUT / "A6p.jsonl", a6p)
            report["A6p"] = len(a6p)
            report["token_budget"] = {"A6": a6_tokens, "A6p": acc, "diff_pct": (acc - a6_tokens) / a6_tokens * 100}
        else:
            report["blockers"].append("A6′ 未完成：tokenizer 不可用")
    else:
        report["fallback"] = True
        report["blockers"].append("OT3/DeepMath 未下载：A/B/G/H 用 GSM8K functional fallback，非正式实验数据")
        report["sources"] = {"A": "GSM8K fallback", "B": "GSM8K fallback", "C": "GSM8K held-out",
                             "D": "GSM8K held-out", "E": "GSM8K test + MATH-500", "G": "GSM8K tuning",
                             "H": "GSM8K tuning"}
        A = _take(pool[:3000], 3000, "A", OUT, report)
        G = _take(pool[3000:3200], 200, "G", OUT, report)
        A6 = _take(pool[3200:5200], 2000, "A6", OUT, report)
        B = _take(pool[5200:6723], 1523, "B", OUT, report)
        H = _take(B[:150], 150, "H", OUT, report)
        D = _take(B[150:450], 300, "D", OUT, report)
        C = _take(B[450:750], 300, "C", OUT, report)
        B = B[750:]
        write_jsonl_b = __import__("src.common", fromlist=["write_jsonl"]).write_jsonl
        write_jsonl_b(OUT / "B.jsonl", B)
        report["B"] = len(B)
        report["blockers"].append("A6′ 未完成：缺 OT3 子采样源")
    E = []
    for r in gsm_test:
        E.append({**r, "eval_set": "gsm8k_test"})
    for r in math500:
        E.append({**r, "eval_set": "math500"})
    for r in gsm_sym:
        E.append({**r, "eval_set": "gsm_symbolic"})
    write_jsonl = __import__("src.common", fromlist=["write_jsonl"]).write_jsonl
    write_jsonl(OUT / "E.jsonl", E)
    report["E"] = len(E)
    (OUT / "F.jsonl").write_text("", encoding="utf-8")
    report["F"] = 0
    report["blockers"].append("F/ppl 语料未下载（P0 待补 2000 段公开中文语料）")

    # hash 交集断言
    groups = {}
    for name in ["A", "B", "C", "D", "E", "F", "G", "H"]:
        p = OUT / f"{name}.jsonl"
        rows = read_jsonl(p) if p.exists() and p.stat().st_size else []
        groups[name] = {question_hash(r["question"]) for r in rows}
    pairs = {}
    names = sorted(groups)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            pairs[f"{a}&{b}"] = len(groups[a] & groups[b])
    report["hash_intersection"] = pairs
    report["hash_intersection_nonzero"] = {k: v for k, v in pairs.items() if v}
    if report["hash_intersection_nonzero"]:
        raise AssertionError(f"题级 hash 交集非零: {report['hash_intersection_nonzero']}")
    write_json(OUT / "split_report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
