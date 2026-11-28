"""N1 两阶段采样（静态、预注册；训练中不做 dynamic sampling）。

P0 只实现可复用的选择逻辑；真实采样（模型生成 G=8）在租卡/评测脚本里调用。
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Iterable


@dataclass
class PromptStat:
    prompt_id: str
    source: str
    scores: list[float]  # 每个样本的 0/1 reward
    @property
    def pass_rate(self) -> float:
        return sum(self.scores) / len(self.scores) if self.scores else 0.0

    @property
    def zero_var(self) -> bool:
        return len(set(self.scores)) <= 1


@dataclass
class N1Result:
    selected: list[PromptStat]
    stats: dict = field(default_factory=dict)


def select_band(
    prompts: Iterable[PromptStat],
    target: int = 1000,
    band: tuple[float, float] = (0.2, 0.8),
    max_zero_var: float = 0.2,
    seed: int = 42,
    fallback_order: tuple[str, ...] = ("deepmath", "math", "gsm8k"),
) -> N1Result:
    """从候选池按 pass rate 0.2–0.8 选 target 条；不足按 fallback source 顺序补。

    - 只保留 band 内、非 zero-var 的题；
    - 若 band 内不足，按 fallback_order 从对应 source 的 band 外题补（仍排除 zero-var）；
    - 返回统计：band 内数量、zero-var 比例、补题数量、来源分布。
    """
    all_prompts = list(prompts)
    if not all_prompts:
        return N1Result([], {"total": 0, "selected": 0, "zero_var_ratio": 1.0})
    lo, hi = band
    in_band = [p for p in all_prompts if lo <= p.pass_rate <= hi and not p.zero_var]
    outside = [p for p in all_prompts if not (lo <= p.pass_rate <= hi) and not p.zero_var]
    rng = random.Random(seed)
    rng.shuffle(in_band)
    chosen = in_band[:target]
    if len(chosen) < target:
        for source in fallback_order:
            cands = [p for p in outside if p.source == source]
            rng.shuffle(cands)
            need = target - len(chosen)
            chosen.extend(cands[:need])
            if len(chosen) >= target:
                break
    zero_var_ratio = sum(p.zero_var for p in all_prompts) / len(all_prompts)
    stats = {
        "total": len(all_prompts),
        "in_band": len(in_band),
        "selected": len(chosen),
        "shortfall": max(0, target - len(chosen)),
        "zero_var_ratio": zero_var_ratio,
        "band": list(band),
        "target": target,
        "source_counts": {s: sum(1 for p in chosen if p.source == s) for s in {p.source for p in chosen}},
    }
    if zero_var_ratio > max_zero_var:
        stats["warning"] = f"zero_var_ratio {zero_var_ratio:.3f} > {max_zero_var}"
    return N1Result(chosen, stats)


if __name__ == "__main__":
    import random as _r

    rng = _r.Random(0)
    ps = []
    for i in range(3000):
        k = rng.randint(1, 8)
        scores = [1.0 if rng.random() < 0.5 else 0.0 for _ in range(k)]
        ps.append(PromptStat(str(i), "deepmath" if i % 3 else "gsm8k", scores))
    res = select_band(ps, target=1000)
    assert len(res.selected) == 1000
    assert all(0.2 <= p.pass_rate <= 0.8 for p in res.selected)
    print("n1 self-check OK", res.stats)
