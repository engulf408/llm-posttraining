"""P0 题级切分：A–H 八组互斥 + 13-gram 污染检查 + A6/A6′ token 预算。

设计依据：
- v0.5.3 §2.3：五路互斥；题面规范化 → hash → 题级切分；两两交集=0；
- B3c v2 §3.1：A6=GSM8K 自然 token；A6′=OT3 子采样到同 token（±1%，P0 写死）；
- 调参协议 v4 §2.2：G=OT3 tuning 200；H=RLHF tuning 150；A–H hash 两两=0；
- README §4.3：DATA_CARD 写全名，代码变量用 MATH_* / TUNE_*。

输入（`data/raw/`，由 download_data.py 生成）：
    sft_ot3_math.jsonl / rlhf_deepmath.jsonl / rlhf_math.jsonl
    A6_gsm8k.jsonl / test_gsm8k.jsonl / test_math500.jsonl
    test_gsmsymbolic.jsonl / test_livemathbench.jsonl（可选）
    ppl_wikipedia_zh.jsonl

输出（`data/processed/`，已被根 .gitignore 忽略）：
    A.jsonl … H.jsonl                 主文件（题级互斥）
    MATH-TRAIN.jsonl … TUNE-H.jsonl   设计全名别名（硬链接/复制）
    A6.jsonl / A6p.jsonl              A6 / A6′
    splits_manifest.json              行数/来源/文件映射/blockers
    hash_intersection.json            A–H 两两 + E/A6/A6′ 交集报告
    contamination_13gram.json         E vs A/B/G/A6/A6′（word 13-gram，项目 1 口径）
    split_stats.json                  长度/token 分布
    token_budget.json                 A6 vs A6′ token 预算（±1% 断言）

用法：
    python scripts/build_splits.py
    python scripts/build_splits.py --sft-pool-cap 15200 --seed 42
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.common import question_hash, read_jsonl, write_json  # noqa: E402
from measure_token_budget import (  # noqa: E402
    count_many,
    count_tokens,
    load_qwen_tokenizer,
    row_length_stats,
    summarize_lengths,
)

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
GROUPS = ("A", "B", "C", "D", "E", "F", "G", "H")
FULL_NAMES = {
    "A": "MATH-TRAIN.jsonl",
    "B": "MATH-RLHF-TRAIN.jsonl",
    "C": "MATH-SELDEV.jsonl",
    "D": "MATH-RLHFDEV.jsonl",
    "E": "MATH-TEST.jsonl",
    "F": "MATH-PPL.jsonl",
    "G": "TUNE-G.jsonl",
    "H": "TUNE-H.jsonl",
}
PROMPT_PREFIX = "问题："
PROMPT_SUFFIX = "\n请逐步推理，并在最后一行以 #### 给出最终答案。\n答案："
SEED = 42


# ---------------------------------------------------------------------------
# 行读取 / 题面 / hash
# ---------------------------------------------------------------------------


def load_raw(filename: str, required: bool = True) -> list[dict[str, Any]]:
    path = RAW / filename
    if not path.exists():
        if required:
            raise SystemExit(
                f"缺少 {path}。先运行：python scripts/download_data.py "
                f"（或 --only 对应源）。P0 不允许用伪造数据绕过。"
            )
        return []
    return read_jsonl(path)


def row_question(row: dict[str, Any]) -> str:
    prompt = row.get("prompt") or ""
    if prompt.startswith(PROMPT_PREFIX) and prompt.endswith(PROMPT_SUFFIX):
        return prompt[len(PROMPT_PREFIX) : -len(PROMPT_SUFFIX)].strip()
    return prompt.strip()


def normalize_hash_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\\left", "").replace("\\right", "")
    text = re.sub(r"\\[!,;:]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


def normalize_hash_answer(answer: str) -> str:
    text = unicodedata.normalize("NFKC", str(answer or ""))
    text = re.sub(r"\\(?:boxed|fbox)\s*\{", "{", text)
    text = text.replace("$", "").replace("\\(", "").replace("\\)", "")
    text = text.replace("\\[", "").replace("\\]", "")
    text = re.sub(r"(?<=\d),(?=\d\d\d)", "", text)
    text = re.sub(r"\s+", " ", text).strip().lower()
    text = text.rstrip("。；;，,")
    if text.endswith(".") and not re.search(r"\d\.\d$", text):
        text = text[:-1].rstrip()
    return text


def row_hash(row: dict[str, Any]) -> str:
    """题级规范化 hash：题干 + answer（gold）；PPL 行用 text。"""
    if row.get("text") and not row.get("prompt"):
        return question_hash("ppl:" + normalize_hash_text(row.get("text", "")))
    return question_hash(normalize_hash_text(row_question(row)) + "\n####\n" + normalize_hash_answer(row.get("answer", "")))


def question_key(row: dict[str, Any]) -> str:
    """题级 key（不含答案）：用于按题分组、G/H/E 的题目级留出。"""
    if row.get("text") and not row.get("prompt"):
        return question_hash("ppl:" + normalize_hash_text(row.get("text", "")))
    return question_hash(normalize_hash_text(row_question(row)))


def dedupe_questions(
    rows: Sequence[dict[str, Any]],
    max_per_question: int = 1,
    seed: int = SEED,
) -> tuple[list[dict[str, Any]], int]:
    """按题去重；同一题最多保留 max_per_question 条（随机、可复现）。

    OT3 同一题有 16 条标注；A 池允许保留 2 条以增加样本，但题级组只属于一个 split。
    """
    order = list(rows)
    random.Random(seed).shuffle(order)
    counts: Counter[str] = Counter()
    kept: list[dict[str, Any]] = []
    for row in order:
        key = question_key(row)
        if counts[key] >= max_per_question:
            continue
        counts[key] += 1
        kept.append(row)
    kept.sort(key=lambda row: str(row.get("id", "")))
    return kept, len(rows) - len(kept)


def dedupe(rows: Sequence[dict[str, Any]], label: str = "") -> tuple[list[dict[str, Any]], int]:
    seen: set[str] = set()
    kept: list[dict[str, Any]] = []
    for row in rows:
        key = row_hash(row)
        if key in seen:
            continue
        seen.add(key)
        kept.append(row)
    return kept, len(rows) - len(kept)


def with_group(rows: Iterable[dict[str, Any]], group: str) -> list[dict[str, Any]]:
    return [{**row, "group": group} for row in rows]


def source_counts(rows: Sequence[dict[str, Any]]) -> dict[str, int]:
    return dict(sorted(Counter(row.get("source", "?") for row in rows).items()))


def sample_split(rows: Sequence[dict[str, Any]], n: int, rng: random.Random) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """不放回随机抽 n 条；返回 (抽中, 剩余)，保持原相对顺序。"""
    n = max(0, min(n, len(rows)))
    indices = set(rng.sample(range(len(rows)), n))
    picked = [row for i, row in enumerate(rows) if i in indices]
    rest = [row for i, row in enumerate(rows) if i not in indices]
    return picked, rest


# ---------------------------------------------------------------------------
# 写出
# ---------------------------------------------------------------------------


def write_group(path: Path, rows: Sequence[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_with_alias(path: Path, rows: Sequence[dict[str, Any]], alias: Path | None = None) -> None:
    write_group(path, rows)
    if alias is None:
        return
    alias.unlink(missing_ok=True)
    try:
        os.link(path, alias)
    except OSError:
        shutil.copyfile(path, alias)


# ---------------------------------------------------------------------------
# A6 / A6′ token 预算
# ---------------------------------------------------------------------------


def select_token_matched(
    rows: Sequence[dict[str, Any]],
    target_tokens: int,
    tokenizer: Any,
    seed: int = SEED,
) -> tuple[list[dict[str, Any]], int]:
    """洗牌后取前缀，使 response token 总和最接近 target（closest prefix）。"""
    order = list(rows)
    random.Random(seed).shuffle(order)
    counts = count_many([row.get("response", "") for row in order], tokenizer)
    best_n = 0
    best_sum = 0
    acc = 0
    best_err = abs(target_tokens)
    for i, tokens in enumerate(counts, start=1):
        acc += tokens
        err = abs(acc - target_tokens)
        if err < best_err:
            best_n, best_sum, best_err = i, acc, err
    return order[:best_n], best_sum


# ---------------------------------------------------------------------------
# 13-gram
# ---------------------------------------------------------------------------


def word_ngrams(text: str, n: int = 13) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
    if len(tokens) < n:
        return set()
    return {" ".join(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def full_text(row: dict[str, Any], include_gold: bool = True) -> str:
    text = row_question(row)
    if include_gold:
        text += "\n" + (row.get("response") or row.get("answer") or "")
    return text


def contamination_for(
    e_rows: Sequence[dict[str, Any]],
    ref_rows: Sequence[dict[str, Any]],
    name: str,
) -> dict[str, Any]:
    ref_q_grams: set[str] = set()
    ref_full_grams: set[str] = set()
    for row in ref_rows:
        ref_q_grams |= word_ngrams(row_question(row))
        ref_full_grams |= word_ngrams(full_text(row))

    q_hits = 0
    full_hits = 0
    shared_q = 0
    shared_full = 0
    for row in e_rows:
        q_grams = word_ngrams(row_question(row))
        f_grams = word_ngrams(full_text(row))
        if q_grams & ref_q_grams:
            q_hits += 1
            shared_q += len(q_grams & ref_q_grams)
        if f_grams & ref_full_grams:
            full_hits += 1
            shared_full += len(f_grams & ref_full_grams)
    return {
        "ref": name,
        "ref_rows": len(ref_rows),
        "eval_rows": len(e_rows),
        "question_overlap_rows": q_hits,
        "question_overlap_ratio": round(q_hits / max(1, len(e_rows)), 6),
        "full_overlap_rows": full_hits,
        "full_overlap_ratio": round(full_hits / max(1, len(e_rows)), 6),
        "question_shared_ngram_types": len(ref_q_grams),
        "full_shared_ngram_types": len(ref_full_grams),
        "question_shared_ngrams_sum": shared_q,
        "full_shared_ngrams_sum": shared_full,
    }


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P0 题级切分 A–H + A6/A6′ token 预算")
    parser.add_argument("--model-dir", default=os.environ.get("QWEN_MODEL_DIR", r"D:\models\Qwen3-0.6B-Base"))
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--sft-pool-cap", type=int, default=15000, help="A 组行数上限（10–15k）")
    parser.add_argument(
        "--sft-responses-per-question",
        type=int,
        default=2,
        help="A 池同一题最多保留几条 OT3 标注（题级仍只属于一个 split）",
    )
    parser.add_argument("--g-size", type=int, default=200)
    parser.add_argument("--h-size", type=int, default=150)
    parser.add_argument("--c-size", type=int, default=300)
    parser.add_argument("--d-size", type=int, default=300)
    parser.add_argument("--b-target", type=int, default=5000, help="RLHF 池目标（3–5k）")
    parser.add_argument("--tolerance", type=float, default=0.01, help="A6/A6′ token 相对差上限")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    tokenizer = load_qwen_tokenizer(args.model_dir)
    rng = random.Random(args.seed)
    blockers: list[str] = []
    notes: dict[str, Any] = {}

    # ---- 1. E：test 只进评测，绝不进训练 ----
    test_specs = [
        ("gsm8k", "test_gsm8k.jsonl", True),
        ("math500", "test_math500.jsonl", True),
        ("gsmsymbolic", "test_gsmsymbolic.jsonl", True),
        ("livemathbench", "test_livemathbench.jsonl", False),
    ]
    e_rows_raw: list[dict[str, Any]] = []
    e_sources: dict[str, int] = {}
    for label, filename, required in test_specs:
        rows = load_raw(filename, required=required)
        if not rows:
            if label == "livemathbench":
                blockers.append("LiveMathBench 未下载（gated=403）；E 组暂缺 En 200")
            continue
        e_sources[label] = len(rows)
        e_rows_raw.extend(rows)
    e_rows, e_dupes = dedupe_questions(e_rows_raw, 1, args.seed)
    e_rows = with_group(e_rows, "E")
    e_hashes = {row_hash(row) for row in e_rows}
    e_qkeys = {question_key(row) for row in e_rows}

    # ---- 2. SFT 主池：OT3，题级去重 + 留出 G（G 以“题”为单位，整题移出 A）----
    ot3 = load_raw("sft_ot3_math.jsonl")
    ot3_dedup, ot3_dupes = dedupe_questions(ot3, args.sft_responses_per_question, args.seed)
    ot3_before_e = len(ot3_dedup)
    ot3_clean = [row for row in ot3_dedup if question_key(row) not in e_qkeys]
    ot3_e_removed = ot3_before_e - len(ot3_clean)

    q_to_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in ot3_clean:
        q_to_rows[question_key(row)].append(row)
    question_keys = sorted(q_to_rows)
    g_qkeys = set(rng.sample(question_keys, min(args.g_size, len(question_keys))))
    g_rows = [q_to_rows[key][0] for key in sorted(g_qkeys)]
    a_pool = [row for key in question_keys if key not in g_qkeys for row in q_to_rows[key]]
    notes["sft_unique_questions"] = len(question_keys)
    notes["sft_rows_before_cap"] = len(a_pool)
    notes["sft_responses_per_question"] = args.sft_responses_per_question
    if len(a_pool) > args.sft_pool_cap:
        selected_idx = sorted(random.Random(args.seed).sample(range(len(a_pool)), args.sft_pool_cap))
        a_rows = [a_pool[i] for i in selected_idx]
        notes["sft_a_sampled_from"] = len(a_pool)
    else:
        a_rows = list(a_pool)
    g_rows = with_group(g_rows, "G")
    a_rows = with_group(a_rows, "A")
    if len(a_rows) < 10000:
        blockers.append(f"A 组仅 {len(a_rows)} 行，低于设计 10–15k；OT3 过滤后不足（可加 shard）")
    if len(g_rows) < args.g_size:
        blockers.append(f"G 组仅 {len(g_rows)} 题，低于 {args.g_size}")

    # ---- 4. A6（GSM8K 自然 token）与 A6′（OT3 同 token）----
    a6 = load_raw("A6_gsm8k.jsonl")
    a6, a6_dupes = dedupe_questions(a6, 1, args.seed)
    a6_before_e = len(a6)
    a6 = [row for row in a6 if question_key(row) not in e_qkeys]
    a6_e_removed = a6_before_e - len(a6)
    a6_tokens = sum(count_many([row["response"] for row in a6], tokenizer))

    # A6′ 每题只取 1 条，保证与 A6 的对比不被重复题面污染
    a6p_pool, _ = dedupe_questions(a_rows, 1, args.seed)
    a6p_rows, a6p_tokens = select_token_matched(a6p_pool, a6_tokens, tokenizer, seed=args.seed)
    a6p_rows = with_group(a6p_rows, "A6P")
    rel_diff = abs(a6p_tokens - a6_tokens) / max(1, a6_tokens)
    if rel_diff > args.tolerance:
        blockers.append(f"A6/A6′ token 差 {rel_diff:.4%} > {args.tolerance:.2%}")
    a6 = with_group(a6, "A6")

    # A/G/A6 的题目级 key 从 RLHF 池剔除：OT3 math 与 MATH/DeepMath 有少量同题，
    # 必须先占住 SFT/A6 的题，再切 C/D/H/B（否则会出现 A&D 同题）。
    reserved_qkeys = (
        e_qkeys
        | {question_key(row) for row in a_rows}
        | {question_key(row) for row in g_rows}
        | {question_key(row) for row in a6}
    )
    notes["rlhf_reserved_questions"] = len(reserved_qkeys)

    # ---- 5. RLHF 池：DeepMath + MATH；C/D/H 先留出，B 取剩余 ----
    deep = load_raw("rlhf_deepmath.jsonl")
    math_train = load_raw("rlhf_math.jsonl", required=False)
    deep, deep_dupes = dedupe_questions(deep, 1, args.seed)
    math_train, math_dupes = dedupe_questions(math_train, 1, args.seed)
    deep = [row for row in deep if question_key(row) not in reserved_qkeys]
    math_train = [row for row in math_train if question_key(row) not in reserved_qkeys]
    deep_qkeys = {question_key(row) for row in deep}
    math_train = [row for row in math_train if question_key(row) not in deep_qkeys]

    c_rows, deep = sample_split(deep, args.c_size, rng)
    d_deep, deep = sample_split(deep, 200, rng)
    d_math, math_train = sample_split(math_train, max(0, args.d_size - len(d_deep)), rng)
    h_rows, deep = sample_split(deep, args.h_size, rng)

    b_rows, deep = sample_split(deep, min(args.b_target, len(deep)), rng)
    if len(b_rows) < 3000:
        fill, math_train = sample_split(math_train, min(args.b_target - len(b_rows), len(math_train)), rng)
        b_rows.extend(fill)
        notes["B_filled_from_math"] = len(fill)
    if len(b_rows) < 3000:
        blockers.append(f"B 组仅 {len(b_rows)} 行（<3k）；DeepMath/MATH 可用量不足")

    c_rows = with_group(c_rows, "C")
    d_rows = with_group(d_deep + d_math, "D")
    h_rows = with_group(h_rows, "H")
    b_rows = with_group(b_rows, "B")

    # ---- 6. PPL ----
    ppl = load_raw("ppl_wikipedia_zh.jsonl", required=False)
    if ppl:
        ppl, ppl_dupes = dedupe(ppl, "F")
        ppl = with_group(ppl, "F")
    else:
        ppl = []
        ppl_dupes = 0
        blockers.append("F/ppl 未下载；F 组为空")

    # ---- 6. 写 A–H + A6/A6′ ----
    group_rows = {
        "A": a_rows,
        "B": b_rows,
        "C": c_rows,
        "D": d_rows,
        "E": e_rows,
        "F": ppl,
        "G": g_rows,
        "H": h_rows,
    }
    files: dict[str, Any] = {}
    for group in GROUPS:
        path = OUT / f"{group}.jsonl"
        write_with_alias(path, group_rows[group], OUT / FULL_NAMES[group])
        files[group] = {
            "file": path.name,
            "alias": FULL_NAMES[group],
            "rows": len(group_rows[group]),
            "sources": source_counts(group_rows[group]),
        }
    write_with_alias(OUT / "A6.jsonl", a6)
    write_with_alias(OUT / "A6p.jsonl", a6p_rows)
    files["A6"] = {"file": "A6.jsonl", "rows": len(a6), "sources": source_counts(a6)}
    files["A6P"] = {"file": "A6p.jsonl", "rows": len(a6p_rows), "sources": source_counts(a6p_rows)}

    # ---- 7. hash 交集（A–H 两两=0）----
    group_hashes = {group: {row_hash(row) for row in rows} for group, rows in group_rows.items()}
    pairs: dict[str, int] = {}
    for i, left in enumerate(GROUPS):
        for right in GROUPS[i + 1 :]:
            pairs[f"{left}&{right}"] = len(group_hashes[left] & group_hashes[right])

    a6p_hashes = {row_hash(row) for row in a6p_rows}
    extra_pairs = {
        "E&A6": len(group_hashes["E"] & {row_hash(row) for row in a6}),
        "E&A6P": len(group_hashes["E"] & a6p_hashes),
        "G&A6": len(group_hashes["G"] & {row_hash(row) for row in a6}),
        "G&A6P": len(group_hashes["G"] & a6p_hashes),
        "H&A6": len(group_hashes["H"] & {row_hash(row) for row in a6}),
        "H&A6P": len(group_hashes["H"] & a6p_hashes),
        "B&A6": len(group_hashes["B"] & {row_hash(row) for row in a6}),
        "B&A6P": len(group_hashes["B"] & a6p_hashes),
        "A&A6": len(group_hashes["A"] & {row_hash(row) for row in a6}),
        "A&A6P": len(group_hashes["A"] & a6p_hashes),  # 设计内：A6P 是 A 的子采样臂
        "A6&A6P": len({row_hash(row) for row in a6} & a6p_hashes),
    }
    nonzero = {key: value for key, value in pairs.items() if value}
    # A6P 是 A 的派生臂：A&A6P 预期非零，其余 A6P 额外互斥必须为 0
    expected_extra_nonzero = {"A&A6P": extra_pairs["A&A6P"]}
    extra_nonzero = {
        key: value for key, value in extra_pairs.items()
        if value and key not in expected_extra_nonzero
    }

    # 题目级（不含答案）互斥：比 row_hash 更严格，防“同题不同答案”跨组
    group_qkeys = {group: {question_key(row) for row in rows} for group, rows in group_rows.items()}
    q_pairs: dict[str, int] = {}
    for i, left in enumerate(GROUPS):
        for right in GROUPS[i + 1 :]:
            q_pairs[f"{left}&{right}"] = len(group_qkeys[left] & group_qkeys[right])
    a6p_qkeys = {question_key(row) for row in a6p_rows}
    q_extra = {
        "E&A6": len(group_qkeys["E"] & {question_key(row) for row in a6}),
        "E&A6P": len(group_qkeys["E"] & a6p_qkeys),
        "G&A6": len(group_qkeys["G"] & {question_key(row) for row in a6}),
        "G&A6P": len(group_qkeys["G"] & a6p_qkeys),
        "H&A6": len(group_qkeys["H"] & {question_key(row) for row in a6}),
        "H&A6P": len(group_qkeys["H"] & a6p_qkeys),
        "B&A6": len(group_qkeys["B"] & {question_key(row) for row in a6}),
        "B&A6P": len(group_qkeys["B"] & a6p_qkeys),
        "A&A6": len(group_qkeys["A"] & {question_key(row) for row in a6}),
        "A&A6P": len(group_qkeys["A"] & a6p_qkeys),  # 设计内
        "A6&A6P": len({question_key(row) for row in a6} & a6p_qkeys),
    }
    q_nonzero = {key: value for key, value in q_pairs.items() if value}
    q_expected_extra_nonzero = {"A&A6P": q_extra["A&A6P"]}
    q_extra_nonzero = {
        key: value for key, value in q_extra.items()
        if value and key not in q_expected_extra_nonzero
    }

    hash_report = {
        "seed": args.seed,
        "hash_rule": "sha256(normalize(question) + '\\n####\\n' + normalize(answer)); normalize=NFKC/whitespace/LaTeX-trim",
        "group_rows": {group: len(rows) for group, rows in group_rows.items()},
        "pairs": pairs,
        "extra_pairs": extra_pairs,
        "nonzero_pairs": nonzero,
        "expected_extra_nonzero_pairs": expected_extra_nonzero,
        "extra_nonzero_pairs": extra_nonzero,
        "question_pairs": q_pairs,
        "question_extra_pairs": q_extra,
        "question_nonzero_pairs": q_nonzero,
        "question_expected_extra_nonzero_pairs": q_expected_extra_nonzero,
        "question_extra_nonzero_pairs": q_extra_nonzero,
        "design_note": "A6P is a derived subsample of A (A&A6P>0 by design, not leakage); E/G/H/B vs A6P must be 0. LiveMathBench rebuild must preserve this report.",
    }
    write_json(OUT / "hash_intersection.json", hash_report)
    if nonzero:
        raise SystemExit(f"A–H 题级 hash 交集非零: {nonzero}")
    if extra_nonzero:
        raise SystemExit(f"额外互斥断言失败（E/G/H/B/A vs A6/A6P）: {extra_nonzero}")
    if q_nonzero:
        raise SystemExit(f"A–H 题目级交集非零（同题不同答案）: {q_nonzero}")
    if q_extra_nonzero:
        raise SystemExit(f"题目级额外互斥失败（E/G/H/B/A vs A6/A6P）: {q_extra_nonzero}")

    # ---- 8. 13-gram（word 13-gram，项目 1 口径；至少 E vs A/B/G）----
    refs = {
        "A": a_rows,
        "B": b_rows,
        "G": g_rows,
        "A6": a6,
        "A6P": a6p_rows,
    }
    contamination = {
        "n": 13,
        "tokenization": "re.findall(r'[a-z0-9]+', text.lower())（项目 1 check_contamination.py 口径）",
        "eval_group": "E",
        "pairs": [contamination_for(e_rows, ref_rows, name) for name, ref_rows in refs.items()],
    }
    write_json(OUT / "contamination_13gram.json", contamination)

    # ---- 9. 长度/token 统计 ----
    stats: dict[str, Any] = {"seed": args.seed}
    for group in GROUPS:
        rows = group_rows[group]
        if not rows:
            stats[group] = {"rows": 0}
            continue
        if group == "F":
            fields = ["text"]
        elif group in ("A", "A6"):
            fields = ["prompt", "response"]
        else:
            fields = ["prompt", "answer"]
        stats[group] = row_length_stats(rows, fields, tokenizer)
    stats["A6P"] = row_length_stats(a6p_rows, ["prompt", "response"], tokenizer)
    write_json(OUT / "split_stats.json", stats)

    # ---- 10. token_budget.json ----
    budget = {
        "seed": args.seed,
        "tokenizer": {"model_dir": str(args.model_dir), "loader": "tokenizers.Tokenizer.from_file(tokenizer.json)"},
        "counting_field": "response（SFT response-only loss 口径；2 epoch 时乘 2）",
        "a6": {
            "file": "A6.jsonl",
            "rows": len(a6),
            "response_tokens": a6_tokens,
            "train_tokens_2ep": a6_tokens * 2,
        },
        "a6_prime": {
            "file": "A6p.jsonl",
            "rows": len(a6p_rows),
            "response_tokens": a6p_tokens,
            "train_tokens_2ep": a6p_tokens * 2,
        },
        "target": "A6.response_tokens",
        "rel_diff": round(rel_diff, 8),
        "rel_diff_pct": round(rel_diff * 100, 4),
        "tolerance": args.tolerance,
        "within_tolerance": rel_diff <= args.tolerance,
        "method": "A 池按 seed 洗牌后取 closest prefix（response token 累计最接近 A6）",
    }
    write_json(OUT / "token_budget.json", budget)

    # ---- 11. manifest ----
    manifest = {
        "seed": args.seed,
        "created_by": "scripts/build_splits.py",
        "files": files,
        "group_sizes": {group: len(rows) for group, rows in group_rows.items()},
        "a6": {"rows": len(a6), "response_tokens": a6_tokens},
        "a6_prime": {"rows": len(a6p_rows), "response_tokens": a6p_tokens, "rel_diff": rel_diff},
        "dedupe": {
            "ot3_duplicates_removed": ot3_dupes,
            "ot3_unique_questions": len(question_keys),
            "ot3_removed_by_test_question": ot3_e_removed,
            "deepmath_duplicates": deep_dupes,
            "math_duplicates": math_dupes,
            "test_duplicates": e_dupes,
            "a6_duplicates": a6_dupes,
            "a6_removed_by_test_question": a6_e_removed,
            "ppl_duplicates": ppl_dupes,
        },
        "sources": {
            "A": "OT3 math（题级去重；同题最多 2 条；剔除 G 题与 E 题）",
            "B": "DeepMath（C/D/H 留出后剩余；若不足用 MATH 补）",
            "C": "DeepMath held-out 300（selection dev）",
            "D": "DeepMath 200 + MATH-train 100（RLHF dev）",
            "E": "GSM8K test + MATH-500 + GSM-Symbolic 500（+LiveMathBench 若可下）",
            "F": "Wikipedia-zh 2000 段（每篇 ≤3 段，seed 洗牌）",
            "G": "OT3 math 留出 200 题（tuning only）",
            "H": "DeepMath 留出 150（tuning only）",
            "A6": "GSM8K train 自然 token（SFT 对照）",
            "A6P": "A 池子采样（每题 1 条），response token 对齐 A6（±1%）",
        },
        "exclusions": {
            "G": "不进 A/B/C/D/H/A6/A6P 任何训练；只用于 SFT lr 选择（题目级留出）",
            "H": "不进 A/B/C/D/E/A6/A6P 任何训练/N1/评测；只用于 RLHF lr 选择（题目级留出）",
            "E": "只用于最终评测；已从 A/B/C/D/G/H/A6/A6P 剔除同题（题目级）",
        },
        "blockers": blockers,
        "notes": notes,
    }
    write_json(OUT / "splits_manifest.json", manifest)

    # ---- 12. 控制台摘要 ----
    print("[build_splits] 组行数：")
    for group in GROUPS:
        print(f"  {group}: {len(group_rows[group]):6d}  {source_counts(group_rows[group])}")
    print(f"  A6: {len(a6):6d}  A6p: {len(a6p_rows):6d}")
    print(f"[build_splits] A6 tokens={a6_tokens:,}  A6p tokens={a6p_tokens:,}  diff={rel_diff:.4%}")
    print(f"[build_splits] hash 交集 nonzero={nonzero} extra={extra_nonzero}")
    print(f"[build_splits] 题目级交集 nonzero={q_nonzero} extra={q_extra_nonzero}")
    print(f"[build_splits] OT3 唯一题={len(question_keys)}  A 行={len(a_rows)}  A 题={len({question_key(r) for r in a_rows})}")
    if blockers:
        print("[build_splits] blockers: " + " | ".join(blockers))
    print(f"[build_splits] 输出目录：{OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
