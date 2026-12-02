"""GRPO/DAPO 共用 loss：组内优势、clipped ratio、k3 KL。

默认是标准 GRPO（对称 clip=0.2）；DAPO 可传 clip_low=0.2、clip_high=0.28
实现 clip-higher。现有实现本身是 token-level，因此 DAPO 的 token-level
机制在 LOO 中可能表现为 no-op，需要如实报告。
"""

from __future__ import annotations

import torch


def group_advantages(rewards: torch.Tensor, eps: float = 1e-4) -> torch.Tensor:
    """rewards: [B, G] -> advantages [B, G]，组内标准化；zero-var 组置 0。"""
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
    clip_low: float | None = None,
    clip_high: float | None = None,
) -> tuple[torch.Tensor, dict[str, float]]:
    """GRPO/DAPO loss（token 级）。

    clip_low/clip_high 为 None 时退化为对称 ``clip``。
    """
    if mask is None:
        mask = torch.ones_like(logps)
    if advantages.dim() == 2 and advantages.size(1) == 1:
        advantages = advantages.expand_as(logps)
    low = float(clip if clip_low is None else clip_low)
    high = float(clip if clip_high is None else clip_high)
    ratio = torch.exp(logps - old_logps)
    unclipped = ratio * advantages
    clipped = torch.clamp(ratio, 1.0 - low, 1.0 + high) * advantages
    policy_loss = -torch.min(unclipped, clipped)
    loss = (policy_loss * mask).sum() / (mask.sum() + 1e-8)
    kl = torch.tensor(0.0, device=logps.device)
    if ref_logps is not None and kl_coef > 0:
        kl = (k3_kl(logps, ref_logps) * mask).sum() / (mask.sum() + 1e-8)
        loss = loss + kl_coef * kl
    with torch.no_grad():
        approx_kl = ((old_logps - logps) * mask).sum() / (mask.sum() + 1e-8)
        outside = ((ratio < 1.0 - low) | (ratio > 1.0 + high)).float()
        clipfrac = (outside * mask).sum() / (mask.sum() + 1e-8)
    stats = {
        "kl": float(kl.detach()),
        "approx_kl": float(approx_kl),
        "clipfrac": float(clipfrac),
        "clip_low": low,
        "clip_high": high,
    }
    return loss, stats


if __name__ == "__main__":
    B, T = 2, 5
    logps = torch.zeros(B, T)
    adv = torch.zeros(B, T)
    loss, stats = grpo_loss(logps, logps, adv, mask=torch.ones(B, T))
    assert abs(loss.item()) < 1e-8, loss.item()
    rewards = torch.tensor([[1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0]])
    a = group_advantages(rewards)
    assert abs(a.mean().item()) < 1e-6
    print(f"grpo self-check OK: loss={loss.item():.6f}, stats={stats}")
