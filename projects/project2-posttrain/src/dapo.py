"""DAPO 辅助逻辑（动态采样、overlong reward shaping）。

注意：现有 GRPO loss 已经是 token-level；DAPO 的 token-level 机制在这里
可能表现为 no-op，LOO 必须如实报告，不把它当作已验证的增益。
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
    threshold: int,
    penalty: float,
) -> float:
    """超长且没有真实 EOS 的回答扣分；普通回答原样返回。"""
    if (not hit_eos) and response_len >= threshold:
        return max(0.0, float(reward) - float(penalty))
    return float(reward)
