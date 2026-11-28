"""N1 选择逻辑单测（B1 修复后：不静默混入 band 外；relaxed_band 显式）。"""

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
        _mk("d", "gsm8k_train", [1, 0, 0, 1]),
    ]
    res = select_band(ps, target=2)
    assert {p.prompt_id for p in res.selected} == {"a", "d"}
    assert res.stats["zero_var_ratio"] == 0.5


def test_no_silent_out_of_band_fill():
    ps = [
        _mk("a", "deepmath", [1, 0, 1, 0]),   # in band
        _mk("b", "deepmath", [1, 1, 1, 0]),   # 0.75 in band
        _mk("c", "math_train", [1, 0, 0, 0]), # 0.25 in band
        _mk("d", "deepmath", [1, 1, 1, 1]),   # zero-var, 不得补
    ]
    res = select_band(ps, target=5)
    assert len(res.selected) == 3
    assert res.stats["shortfall"] == 2
    assert res.stats["relaxed_selected"] == 0
    assert {p.prompt_id for p in res.selected} == {"a", "b", "c"}


def test_relaxed_band_fills_by_source_order():
    ps = [
        _mk("a", "deepmath", [1, 0, 1, 0]),       # in band
        _mk("b", "deepmath", [1, 0, 0, 0]),       # 0.25 in band
        _mk("c", "math_train", [1, 1, 0, 0]),     # 0.5 in band
        _mk("d", "deepmath", [1, 1, 1, 0, 0]),    # 0.6 in band
        _mk("e", "deepmath", [1, 0, 0, 0, 0, 0, 0, 0, 0, 0]),  # 0.1 relaxed
        _mk("f", "gsm8k_train", [1, 1, 1, 1, 1, 1, 1, 1, 0, 0]),  # 0.8 in band
        _mk("g", "gsm8k_train", [1, 0, 0, 0, 0, 0, 0, 0, 0, 0]),  # 0.1 relaxed
    ]
    res = select_band(ps, target=6, relaxed_band=(0.1, 0.9))
    assert len(res.selected) == 6
    assert res.stats["relaxed_selected"] == 1
    assert res.stats["relaxed_sources"].get("deepmath", 0) == 1
    assert res.stats["band_in"] == 5


def test_empty():
    res = select_band([], target=10)
    assert res.selected == []
    assert res.stats["selected"] == 0


def test_deterministic_seed():
    ps = [_mk(str(i), "deepmath", [1, 0, 1, 0]) for i in range(20)]
    r1 = select_band(ps, target=5, seed=42)
    r2 = select_band(ps, target=5, seed=42)
    assert [p.prompt_id for p in r1.selected] == [p.prompt_id for p in r2.selected]
