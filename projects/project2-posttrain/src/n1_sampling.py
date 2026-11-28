"""N1 两阶段采样（静态、预注册；训练中不做 dynamic sampling）。

P0 只实现可复用的选择逻辑；真实采样（模型生成 G=8）在租卡/评测脚本里调用。

口径（v1.1，按 P0 审计 B1 修正）：
- 只从 **band 内、非 zero-var** 题中选；
- band 内不足时，只有显式传入 **预注册的 relaxed_band** 才补题（不静默混入 band 外）；
- 补题按 source 顺序（deepmath → math_train → gsm8k_train），并报告 relaxed_band/来源/比例；
- 仍不足则返回 shortfall，不伪造。
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Iterable


@dataclass
class PromptStat:
    prompt_id: str
    source: str
    scores: list[float]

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
    fallback_order: tuple[str, ...] = ("deepmath", "math_train", "gsm8k_train"),
    relaxed_band: tuple[float, float] | None = None,
) -> N1Result:
    """从候选池选 target 条。

    - in-band：pass_rate ∈ band 且非 zero-var；
    - 不足时若 relaxed_band 非空，从 relaxed band 内（排除已选/in-band）按 fallback_order 补；
    - stats 记录 band_in/relaxed/shortfall/来源/zero-var 比例，供 P1 报告。
    """
    all_prompts = list(prompts)
    if not all_prompts:
        return N1Result([], {"total": 0, "selected": 0, "zero_var_ratio": 1.0})
    lo, hi = band
    rng = random.Random(seed)
    in_band = [p for p in all_prompts if lo <= p.pass_rate <= hi and not p.zero_var]
    rng.shuffle(in_band)
    chosen = in_band[:target]
    band_in_count = len(in_band)
    relaxed_count = 0
    sources_relaxed = {s: 0 for s in fallback_order}

    if len(chosen) < target and relaxed_band is not None:
        rlo, rhi = relaxed_band
        if not (0.0 <= rlo < rhi <= 1.0):
            raise ValueError("relaxed_band must satisfy 0 <= lo < hi <= 1")
        if not (rlo <= lo and hi <= rhi):
            raise ValueError("relaxed_band must contain band")
        outside = [
            p for p in all_prompts
            if rlo <= p.pass_rate <= rhi and not p.zero_var
            and p not in in_band
        ]
        for source in fallback_order:
            if len(chosen) >= target:
                break
            cands = [p for p in outside if p.source == source]
            rng.shuffle(cands)
            need = target - len(chosen)
            take = cands[:need]
            chosen.extend(take)
            relaxed_count += len(take)
            sources_relaxed[source] = sources_relaxed.get(source, 0) + len(take)

    zero_var_ratio = sum(p.zero_var for p in all_prompts) / len(all_prompts)
    stats = {
        "total": len(all_prompts),
        "band_in": band_in_count,
        "band_in_selected": min(band_in_count, target),
        "relaxed_band": list(relaxed_band) if relaxed_band else None,
        "relaxed_selected": relaxed_count,
        "relaxed_sources": {k: v for k, v in sources_relaxed.items() if v},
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
        ps.append(PromptStat(str(i), "deepmath" if i % 3 else "gsm8k_train", scores))
    res = select_band(ps, target=1000)
    assert len(res.selected) == 1000
    assert all(0.2 <= p.pass_rate <= 0.8 for p in res.selected)
    print("n1 self-check OK", res.stats)
