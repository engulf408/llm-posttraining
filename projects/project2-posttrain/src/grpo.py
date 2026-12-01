"""标准 GRPO（组内优势 + clipped ratio + k3 KL；无 dynamic sampling/变体）。"""

from __future__ import annotations

import torch
import torch.nn.functional as F


def group_advantages(rewards: torch.Tensor, eps: float = 1e-4) -> torch.Tensor:
    """rewards: [B, G] -> advantages [B, G]，组内标准化；zero-var 组置 0。"""
    # rewards: [B, G]；每个 prompt 的 G 个样本组成一个 group
    # 组内标准化后 advantage 均值为 0、方差为 1；全对/全错的 group 没有梯度
    mean = rewards.mean(dim=1, keepdim=True)
    std = rewards.std(dim=1, unbiased=False, keepdim=True)
    adv = (rewards - mean) / (std + eps)
    adv = torch.where(std < eps, torch.zeros_like(adv), adv)
    return adv


def k3_kl(logps: torch.Tensor, ref_logps: torch.Tensor) -> torch.Tensor:
    """k3 估计：exp(ref-log) - (ref-log) - 1，逐 token。"""
    log_ratio = ref_logps - logps
    return torch.exp(log_ratio) - log_ratio - 1.0


def grpo_loss(
    logps: torch.Tensor,
    old_logps: torch.Tensor,
    advantages: torch.Tensor,
    mask: torch.Tensor | None = None,
    ref_logps: torch.Tensor | None = None,
    clip: float = 0.2,
    kl_coef: float = 0.02,
) -> tuple[torch.Tensor, dict[str, float]]:
    """标准 GRPO loss（token 级）。

    logps/old_logps/ref_logps: [B, T]；advantages: [B, T] 或 [B, 1]（广播）；
    mask: [B, T] 1=response token。
    """
    if mask is None:
        mask = torch.ones_like(logps)
    if advantages.dim() == 2 and advantages.size(1) == 1:
        advantages = advantages.expand_as(logps)
    # PPO/GRPO 的 clip surrogate：
    # - ratio = pi_new / pi_old（token 级 logprob 差取 exp）
    # - 只允许 ratio 在 [1-clip, 1+clip] 内更新，避免策略一步走太远
    ratio = torch.exp(logps - old_logps)
    unclipped = ratio * advantages
    clipped = torch.clamp(ratio, 1.0 - clip, 1.0 + clip) * advantages
    policy_loss = -torch.min(unclipped, clipped)
    loss = (policy_loss * mask).sum() / (mask.sum() + 1e-8)
    kl = torch.tensor(0.0, device=logps.device)
    if ref_logps is not None and kl_coef > 0:
        # k3 KL：对 ref/policy 的 logprob 差做无偏估计；只对 response token 计 KL
        kl = (k3_kl(logps, ref_logps) * mask).sum() / (mask.sum() + 1e-8)
        loss = loss + kl_coef * kl
    with torch.no_grad():
        approx_kl = ((old_logps - logps) * mask).sum() / (mask.sum() + 1e-8)
        clipfrac = (((ratio - 1.0).abs() > clip) * mask).sum() / (mask.sum() + 1e-8)
    stats = {"kl": float(kl.detach()), "approx_kl": float(approx_kl), "clipfrac": float(clipfrac)}
    return loss, stats


if __name__ == "__main__":
    B, T = 2, 5
    logps = torch.zeros(B, T)
    old = torch.zeros(B, T)
    adv = torch.zeros(B, T)
    loss, stats = grpo_loss(logps, old, adv, mask=torch.ones(B, T))
    assert abs(loss.item()) < 1e-8, loss.item()
    rewards = torch.tensor([[1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0]])
    a = group_advantages(rewards)
    assert abs(a.mean().item()) < 1e-6
    print(f"grpo self-check OK: loss={loss.item():.6f}, stats={stats}")
