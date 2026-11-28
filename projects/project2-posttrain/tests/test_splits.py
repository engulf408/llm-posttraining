"""数据切分逻辑单测：题级 hash 与 group 互斥（不依赖下载）。"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.common import assert_disjoint, question_hash  # noqa: E402


def test_hash_disjoint_synthetic():
    groups = {
        "A": {question_hash("what is 1+1?"), question_hash("what is 2+2?")},
        "B": {question_hash("what is 3+3?")},
        "C": {question_hash("what is 4+4?")},
    }
    assert_disjoint(groups)


def test_hash_same_question_collides():
    a = question_hash("what is 1+1?")
    b = question_hash("what is 1+1? ")
    assert a == b
    try:
        assert_disjoint({"A": {a}, "B": {b}})
        raise AssertionError("should have raised")
    except AssertionError as e:
        assert "题级 hash 交集非零" in str(e)


def test_hash_different_questions():
    assert question_hash("what is 1+1?") != question_hash("what is 1+2?")
