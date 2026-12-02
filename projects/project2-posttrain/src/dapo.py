"""DAPO 辅助逻辑（动态采样、overlong reward shaping）。

注意：DAPO token-level 需要 total-token normalization；本地 train_grpo.py
已实现，不能用旧 GRPO 的 sample-level loss 冒充。DS 是过滤后继续采样填满 batch；
overlong 是带/不带 EOS 的软长度惩罚。
"""

from __future__ import annotations


def dynamic_sample_keep(group_rewards: list[list[float]], group_size: int) -> list[int]:
    """返回 pass 率严格在 (0,1) 内的 group 索引；全对/全错都丢弃。"""
    keep = []
    for bi, rewards in enumerate(group_rewards):
        n = len(rewards)
        s = float(sum(rewards))
        if n == group_size and 0.0 < s < float(group_size):
            keep.append(bi)
    return keep


def overlong_adjusted_reward(
    reward: float,
    response_len: int,
    hit_eos: bool,
    *,
    max_len: int,
    buffer_len: int,
    penalty_factor: float,
) -> float:
    """DAPO-style soft overlong penalty。

    length > max_len 时，超出 buffer_len 线性增加罚分，封顶 penalty_factor；
    无论是否有 EOS，都按长度处理（带 EOS 的超长回答也应被罚）。
    """
    if response_len <= max_len:
        return float(reward)
    frac = min(1.0, max(0.0, (response_len - max_len) / max(1, buffer_len)))
    return float(reward) - float(penalty_factor) * frac
