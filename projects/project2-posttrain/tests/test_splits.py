"""P0 数据切分契约测试（跑真实 processed 数据，不依赖 GPU）。

覆盖任务要求：
1. A–H 题级 hash 两两交集 = 0；
2. G/H 不在对应训练池（G 不进 A/B/A6/A6′；H 不进 A/B/C/D/E/A6/A6′）；
3. A6/A6′ token 差 ≤1%（Qwen tokenizer 复核）；
4. E（test）绝不进训练（A/B/G/H/A6/A6′）。

运行：
    cd projects/project2-posttrain
    python -m pytest tests/test_splits.py -q
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from build_splits import question_key, row_hash  # noqa: E402
from measure_token_budget import count_many, load_qwen_tokenizer  # noqa: E402
from src.common import read_jsonl  # noqa: E402

PROCESSED = ROOT / "data" / "processed"
GROUPS = ("A", "B", "C", "D", "E", "F", "G", "H")

# 公开仓库不携带 processed 数据（data/processed/ 被 gitignore）；
# 新机器/CI 未跑 build_splits.py 时整体 skip，而不是误报失败。
pytestmark = pytest.mark.skipif(
    not PROCESSED.exists(),
    reason="需要本地 data/processed（先跑 scripts/download_data.py + scripts/build_splits.py）",
)


def _load_rows(group: str) -> list[dict]:
    path = PROCESSED / f"{group}.jsonl"
    assert path.exists(), f"缺少 {path}；先跑 scripts/download_data.py + scripts/build_splits.py"
    return read_jsonl(path)


@pytest.fixture(scope="session")
def rows() -> dict[str, list[dict]]:
    data = {group: _load_rows(group) for group in GROUPS}
    data["A6"] = read_jsonl(PROCESSED / "A6.jsonl")
    data["A6P"] = read_jsonl(PROCESSED / "A6p.jsonl")
    return data


@pytest.fixture(scope="session")
def manifest() -> dict:
    path = PROCESSED / "splits_manifest.json"
    assert path.exists(), f"缺少 {path}"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def hashes(rows: dict[str, list[dict]]) -> dict[str, set[str]]:
    return {name: {row_hash(row) for row in group_rows} for name, group_rows in rows.items()}


@pytest.fixture(scope="session")
def question_keys(rows: dict[str, list[dict]]) -> dict[str, set[str]]:
    return {name: {question_key(row) for row in group_rows} for name, group_rows in rows.items()}


def test_manifest_files_exist(manifest: dict) -> None:
    assert manifest["seed"] == 42
    for group in GROUPS:
        assert group in manifest["files"]
        assert (PROCESSED / manifest["files"][group]["file"]).exists()
    assert (PROCESSED / "token_budget.json").exists()
    assert (PROCESSED / "hash_intersection.json").exists()
    assert (PROCESSED / "contamination_13gram.json").exists()


def test_group_counts_match_manifest(rows: dict[str, list[dict]], manifest: dict) -> None:
    for group in GROUPS:
        assert len(rows[group]) == manifest["files"][group]["rows"], f"{group} 行数与 manifest 不一致"
    assert len(rows["A6"]) == manifest["a6"]["rows"]
    assert len(rows["A6P"]) == manifest["a6_prime"]["rows"]
    assert manifest["group_sizes"]["G"] == 200
    assert manifest["group_sizes"]["H"] == 150


def test_a_h_pairwise_hash_disjoint(hashes: dict[str, set[str]]) -> None:
    pairs = {}
    for i, left in enumerate(GROUPS):
        for right in GROUPS[i + 1 :]:
            overlap = len(hashes[left] & hashes[right])
            pairs[f"{left}&{right}"] = overlap
            assert overlap == 0, f"A–H hash 交集非零: {left}&{right}={overlap}"
    assert len(pairs) == 28

    report = json.loads((PROCESSED / "hash_intersection.json").read_text(encoding="utf-8"))
    assert report["pairs"] == pairs
    assert report["nonzero_pairs"] == {}


def test_a_h_question_level_disjoint(question_keys: dict[str, set[str]]) -> None:
    """同题不同答案也不能跨组：A–H 题目级 key 两两=0。"""
    for i, left in enumerate(GROUPS):
        for right in GROUPS[i + 1 :]:
            overlap = len(question_keys[left] & question_keys[right])
            assert overlap == 0, f"题目级交集非零: {left}&{right}={overlap}"

    report = json.loads((PROCESSED / "hash_intersection.json").read_text(encoding="utf-8"))
    assert report["question_nonzero_pairs"] == {}


def test_g_excluded_from_training(hashes: dict[str, set[str]]) -> None:
    # G 是 SFT tuning 200：不进主训练池 A/B，也不进 A6/A6′
    for other in ("A", "B", "A6", "A6P"):
        assert not (hashes["G"] & hashes[other]), f"G 与 {other} 有交集"


def test_h_excluded_from_training_and_eval(hashes: dict[str, set[str]]) -> None:
    # H 是 RLHF tuning 150：不进训练/N1/评测
    for other in ("A", "B", "C", "D", "E", "A6", "A6P"):
        assert not (hashes["H"] & hashes[other]), f"H 与 {other} 有交集"


def test_e_never_enters_training(hashes: dict[str, set[str]]) -> None:
    for other in ("A", "B", "G", "H", "A6", "A6P"):
        assert not (hashes["E"] & hashes[other]), f"test(E) 与训练/调参 {other} 有交集"


def test_question_level_tuning_and_test_exclusion(question_keys: dict[str, set[str]]) -> None:
    """调参/测试的“题目”级留出：G/H/E 不能与对应训练池共享任何题干。"""
    for other in ("A", "B", "A6", "A6P"):
        assert not (question_keys["G"] & question_keys[other]), f"G 题目级与 {other} 有交集"
    for other in ("A", "B", "C", "D", "E", "A6", "A6P"):
        assert not (question_keys["H"] & question_keys[other]), f"H 题目级与 {other} 有交集"
    for other in ("A", "B", "G", "H", "A6", "A6P"):
        assert not (question_keys["E"] & question_keys[other]), f"E 题目级与 {other} 有交集"


def test_a6_a6p_token_budget(rows: dict[str, list[dict]]) -> None:
    budget = json.loads((PROCESSED / "token_budget.json").read_text(encoding="utf-8"))
    assert budget["a6"]["rows"] == len(rows["A6"])
    assert budget["a6_prime"]["rows"] == len(rows["A6P"])
    assert budget["within_tolerance"] is True

    tokenizer = load_qwen_tokenizer()
    a6_sum = sum(count_many([row["response"] for row in rows["A6"]], tokenizer))
    a6p_sum = sum(count_many([row["response"] for row in rows["A6P"]], tokenizer))
    assert a6_sum == budget["a6"]["response_tokens"]
    assert a6p_sum == budget["a6_prime"]["response_tokens"]
    rel_diff = abs(a6p_sum - a6_sum) / max(1, a6_sum)
    assert rel_diff <= 0.01, f"A6/A6′ token 差 {rel_diff:.4%} > 1%"
    assert rel_diff == pytest.approx(budget["rel_diff"], abs=1e-8)


def test_schemas_and_prompt_template(rows: dict[str, list[dict]]) -> None:
    sft_groups = ("A", "G", "A6", "A6P")
    prompt_groups = ("B", "C", "D", "E", "H")

    for group in sft_groups:
        for row in rows[group]:
            assert {"id", "source", "prompt", "response", "answer", "group"} <= set(row)
            assert row["group"] == ("A6P" if group == "A6P" else group)
            assert row["answer"]
            assert "####" in row["response"]
            assert row["prompt"].startswith("问题：")
            assert row["prompt"].endswith("\n请逐步推理，并在最后一行以 #### 给出最终答案。\n答案：")

    for group in prompt_groups:
        for row in rows[group]:
            assert {"id", "source", "prompt", "answer", "group"} <= set(row)
            assert row["group"] == group
            assert row["answer"]
            assert row["prompt"].startswith("问题：")
            assert row["prompt"].endswith("\n请逐步推理，并在最后一行以 #### 给出最终答案。\n答案：")

    for row in rows["F"]:
        assert {"id", "source", "text", "group"} <= set(row)
        assert row["group"] == "F"
        assert row["text"]


def test_test_set_size(rows: dict[str, list[dict]]) -> None:
    # GSM8K test 1319 + MATH-500 500 + GSM-Symbolic 500 = 2319；LiveMathBench 若可下再 +200
    assert len(rows["E"]) >= 2319
    assert len(rows["E"]) <= 2519


def test_13gram_report(rows: dict[str, list[dict]]) -> None:
    report = json.loads((PROCESSED / "contamination_13gram.json").read_text(encoding="utf-8"))
    assert report["n"] == 13
    refs = {item["ref"] for item in report["pairs"]}
    assert {"A", "B", "G"} <= refs
    for item in report["pairs"]:
        assert 0.0 <= item["question_overlap_ratio"] <= 1.0
        assert 0.0 <= item["full_overlap_ratio"] <= 1.0


def test_hash_rule_sensitivity() -> None:
    template = "问题：{question}\n请逐步推理，并在最后一行以 #### 给出最终答案。\n答案："

    def make(question: str, answer: str) -> dict:
        return {"prompt": template.format(question=question), "answer": answer}

    base = make("What is 1+1?", "2")
    assert row_hash(base) == row_hash(make("What   is 1+1? ", "2"))
    assert row_hash(base) != row_hash(make("What is 1+1?", "3"))
    assert row_hash(base) != row_hash(make("What is 1+2?", "2"))


def test_a6p_derived_subset_and_zero_leakage(hashes: dict[str, set[str]]) -> None:
    """A6P 是 A 的设计内子采样臂；E/G/H/B 与 A6P 必须为 0。"""
    assert len(hashes["A"] & hashes["A6P"]) == 1599
    for other in ("E", "G", "H", "B"):
        assert not (hashes[other] & hashes["A6P"]), f"{other} 与 A6P 有交集"
    report = json.loads((PROCESSED / "hash_intersection.json").read_text(encoding="utf-8"))
    assert report["expected_extra_nonzero_pairs"]["A&A6P"] == 1599
    assert report["extra_nonzero_pairs"] == {}
    assert report["question_extra_nonzero_pairs"] == {}
    assert "derived subsample" in report["design_note"]
