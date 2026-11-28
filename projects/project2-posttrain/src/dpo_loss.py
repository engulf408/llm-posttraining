"""标准 DPO loss（无任何变体；学生边界 C1）。"""

from __future__ import annotations

import math

import torch
import torch.nn.functional as F


def dpo_loss(
    policy_chosen_logps: torch.Tensor,
    policy_rejected_logps: torch.Tensor,
    ref_chosen_logps: torch.Tensor,
    ref_rejected_logps: torch.Tensor,
    beta: float = 0.1,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """标准 DPO。

    loss = -log sigmoid(beta * ((logpi_w - logref_w) - (logpi_l - logref_l)))
    返回 (loss, chosen_rewards, rejected_rewards)。
    """
    chosen_rewards = beta * (policy_chosen_logps - ref_chosen_logps)
    rejected_rewards = beta * (policy_rejected_logps - ref_rejected_logps)
    logits = chosen_rewards - rejected_rewards
    loss = -F.logsigmoid(logits).mean()
    return loss, chosen_rewards.detach(), rejected_rewards.detach()


def dpo_accuracy(chosen_rewards: torch.Tensor, rejected_rewards: torch.Tensor) -> torch.Tensor:
    return (chosen_rewards > rejected_rewards).float().mean()


if __name__ == "__main__":
    # 自检：policy == ref 时 loss=log2、margin=0
    n = 4
    z = torch.zeros(n)
    loss, c, r = dpo_loss(z, z, z, z, beta=0.1)
    assert abs(loss.item() - math.log(2)) < 1e-6, loss.item()
    assert torch.allclose(c, r) and c.abs().max() == 0
    print(f"dpo self-check OK: loss={loss.item():.6f}")
