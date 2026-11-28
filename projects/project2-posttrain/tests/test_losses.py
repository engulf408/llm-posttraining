"""P0 单元测试：标准 DPO / GRPO / PPO（CPU，无需 GPU）。"""

import math
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.dpo_loss import dpo_accuracy, dpo_loss  # noqa: E402
from src.grpo import group_advantages, grpo_loss, k3_kl  # noqa: E402
from src.ppo import compute_gae, ppo_loss  # noqa: E402


def test_dpo_policy_equals_ref_is_log2():
    z = torch.zeros(6)
    loss, c, r = dpo_loss(z, z, z, z, beta=0.1)
    assert abs(loss.item() - math.log(2)) < 1e-6
    assert torch.allclose(c, r)
    assert c.abs().max().item() == 0.0


def test_dpo_prefers_chosen():
    pc = torch.tensor([-1.0, -2.0])
    pr = torch.tensor([-3.0, -4.0])
    rc = torch.zeros(2)
    rr = torch.zeros(2)
    loss, c, r = dpo_loss(pc, pr, rc, rr, beta=0.1)
    assert (c > r).all()
    assert dpo_accuracy(c, r).item() == 1.0
    assert loss.item() < math.log(2)


def test_group_advantages_zero_mean_and_zero_var():
    rewards = torch.tensor(
        [
            [1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0],
            [2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0],
        ]
    )
    adv = group_advantages(rewards)
    assert abs(adv[0].mean().item()) < 1e-6
    assert torch.allclose(adv[1], torch.zeros_like(adv[1]))


def test_grpo_ratio_one_matches_advantage_and_kl_zero():
    B, T = 2, 4
    logps = torch.randn(B, T, requires_grad=True)
    adv = torch.ones(B, T)
    loss, stats = grpo_loss(logps, logps.detach(), adv, ref_logps=logps, mask=torch.ones(B, T))
    # ratio=1, advantage=1 -> policy loss = -1（mask 全 1）；KL=0
    assert abs(loss.item() - (-1.0)) < 1e-5, loss.item()
    assert abs(stats["kl"]) < 1e-6
    assert abs(stats["clipfrac"]) < 1e-6


def test_grpo_clipping_bounds_ratio():
    logps = torch.full((1, 3), 2.0)
    old = torch.zeros(1, 3)
    adv = torch.ones(1, 3)
    _, stats = grpo_loss(logps, old, adv, mask=torch.ones(1, 3), clip=0.2)
    assert stats["clipfrac"] == 1.0


def test_k3_kl_zero_when_equal():
    x = torch.randn(5)
    assert torch.allclose(k3_kl(x, x), torch.zeros_like(x), atol=1e-6)


def test_gae_identity_when_lambda_one():
    T, B = 4, 2
    rewards = torch.ones(T, B)
    values = torch.zeros(T, B)
    dones = torch.ones(T, B)
    adv, ret = compute_gae(rewards, values, dones, gamma=1.0, lam=1.0)
    assert torch.allclose(ret, rewards)
    assert torch.allclose(adv, rewards - values)


def test_ppo_ratio_one_policy_loss_is_negative_advantage():
    T, B = 3, 2
    logps = torch.randn(T, B, requires_grad=True)
    adv = torch.ones(T, B)
    val = torch.zeros(T, B)
    loss, stats = ppo_loss(
        logps, logps.detach(), adv, val, val, val,
        entropy=torch.zeros(T, B), value_coef=0.0, entropy_coef=0.0,
    )
    assert abs(stats["policy_loss"] - (-1.0)) < 1e-5
    assert abs(stats["clipfrac"]) < 1e-6


if __name__ == "__main__":
    import pytest

    raise SystemExit(pytest.main([__file__, "-q"]))
