"""标准 PPO：GAE、clipped surrogate、value loss、entropy、可选 ref/KL。"""

from __future__ import annotations

import torch
import torch.nn.functional as F


def compute_gae(
    rewards: torch.Tensor,
    values: torch.Tensor,
    dones: torch.Tensor,
    gamma: float = 1.0,
    lam: float = 0.95,
) -> tuple[torch.Tensor, torch.Tensor]:
    """rewards/values/dones: [T, B]；返回 advantages/returns [T, B]。"""
    T = rewards.size(0)
    adv = torch.zeros_like(rewards)
    last = torch.zeros(rewards.size(1), dtype=rewards.dtype, device=rewards.device)
    for t in reversed(range(T)):
        next_value = last if t == T - 1 else values[t + 1]
        nonterminal = 1.0 - dones[t]
        delta = rewards[t] + gamma * next_value * nonterminal - values[t]
        last = delta + gamma * lam * nonterminal * last
        adv[t] = last
    returns = adv + values
    return adv, returns


def k3_kl(logps: torch.Tensor, ref_logps: torch.Tensor) -> torch.Tensor:
    """k3 KL：exp(ref-log) - (ref-log) - 1；逐 token。"""
    ratio = ref_logps - logps
    return torch.exp(ratio) - ratio - 1.0


def ppo_loss(
    logps: torch.Tensor,
    old_logps: torch.Tensor,
    advantages: torch.Tensor,
    values: torch.Tensor,
    old_values: torch.Tensor,
    returns: torch.Tensor,
    mask: torch.Tensor | None = None,
    clip: float = 0.2,
    value_coef: float = 0.5,
    entropy_coef: float = 0.01,
    entropy: torch.Tensor | None = None,
    ref_logps: torch.Tensor | None = None,
    kl_coef: float = 0.0,
) -> tuple[torch.Tensor, dict[str, float]]:
    """PPO loss，可选 ref/KL。

    ref_logps 与 logps 同形；KL 只对 response token 计算，
    使用 k3 估计，和 GRPO 的 KL 口径一致。
    """
    if mask is None:
        mask = torch.ones_like(logps)
    if advantages.dim() == 2 and advantages.size(1) == 1:
        advantages = advantages.expand_as(logps)
    ratio = torch.exp(logps - old_logps)
    unclipped = ratio * advantages
    clipped = torch.clamp(ratio, 1.0 - clip, 1.0 + clip) * advantages
    policy_loss = -torch.min(unclipped, clipped)
    policy_loss = (policy_loss * mask).sum() / (mask.sum() + 1e-8)

    value_loss = 0.5 * ((values - returns) ** 2)
    value_loss = (value_loss * mask).sum() / (mask.sum() + 1e-8)

    ent = torch.tensor(0.0, device=logps.device)
    if entropy is not None:
        ent = (entropy * mask).sum() / (mask.sum() + 1e-8)

    kl = torch.tensor(0.0, device=logps.device)
    if ref_logps is not None and kl_coef > 0:
        kl = (k3_kl(logps, ref_logps) * mask).sum() / (mask.sum() + 1e-8)

    loss = policy_loss + value_coef * value_loss - entropy_coef * ent + kl_coef * kl
    with torch.no_grad():
        clipfrac = (((ratio - 1.0).abs() > clip) * mask).sum() / (mask.sum() + 1e-8)
        approx_kl = ((old_logps - logps) * mask).sum() / (mask.sum() + 1e-8)
    stats = {
        "policy_loss": float(policy_loss.detach()),
        "value_loss": float(value_loss.detach()),
        "entropy": float(ent.detach()),
        "clipfrac": float(clipfrac),
        "approx_kl": float(approx_kl),
        "kl": float(kl.detach()),
    }
    return loss, stats


if __name__ == "__main__":
    T, B = 4, 2
    rewards = torch.ones(T, B)
    values = torch.zeros(T, B)
    dones = torch.ones(T, B)
    adv, ret = compute_gae(rewards, values, dones, gamma=1.0, lam=1.0)
    assert torch.allclose(ret, rewards), (ret, rewards)
    logps = torch.zeros(T, B)
    loss, stats = ppo_loss(logps, logps, adv, values, values, ret, entropy=torch.ones(T, B))
    print(f"ppo self-check OK: loss={loss.item():.6f}, stats={stats}")
