"""N1 选择逻辑单测。"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.n1_sampling import PromptStat, select_band  # noqa: E402


def _mk(pid, source, scores):
    return PromptStat(pid, source, scores)


def test_only_band_selected():
    ps = [
        _mk("a", "deepmath", [1, 0, 1, 0]),
        _mk("b", "deepmath", [1, 1, 1, 1]),  # zero-var
        _mk("c", "deepmath", [0, 0, 0, 0]),  # zero-var
        _mk("d", "gsm8k", [1, 0, 0, 1]),
    ]
    res = select_band(ps, target=2)
    assert {p.prompt_id for p in res.selected} == {"a", "d"}
    assert res.stats["zero_var_ratio"] == 0.5


def test_fallback_when_band_short():
    ps = [
        _mk("a", "deepmath", [1, 0, 1, 0]),
        _mk("b", "gsm8k", [1, 1, 0, 0]),
        _mk("c", "math", [0, 1, 1, 1]),  # 0.75 in band
    ]
    res = select_band(ps, target=3, fallback_order=("gsm8k",))
    assert len(res.selected) == 3
    assert res.stats["in_band"] >= 2


def test_empty():
    res = select_band([], target=10)
    assert res.selected == []
    assert res.stats["selected"] == 0


def test_deterministic_seed():
    ps = [_mk(str(i), "deepmath", [1, 0, 1, 0]) for i in range(20)]
    r1 = select_band(ps, target=5, seed=42)
    r2 = select_band(ps, target=5, seed=42)
    assert [p.prompt_id for p in r1.selected] == [p.prompt_id for p in r2.selected]
