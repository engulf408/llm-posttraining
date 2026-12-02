"""DAPO 辅助逻辑与 clip-higher 的最小单测。"""

from __future__ import annotations

import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dapo import dynamic_sample_keep, overlong_adjusted_reward  # noqa: E402
from grpo import grpo_loss  # noqa: E402


def test_dynamic_sample_keeps_only_nonzero_variance_groups():
    groups = [
        [1.0, 1.0, 1.0, 1.0],  # all correct -> drop
        [0.0, 0.0, 0.0, 0.0],  # all wrong -> drop
        [1.0, 0.0, 1.0, 0.0],  # mixed -> keep
    ]
    assert dynamic_sample_keep(groups, group_size=4) == [2]


def test_dynamic_sample_supports_unequal_group_size():
    assert dynamic_sample_keep([[1.0, 0.0, 1.0]], group_size=4) == []


def test_overlong_adjusted_reward():
    assert overlong_adjusted_reward(1.0, 512, True, threshold=512, penalty=0.2) == 1.0
    assert overlong_adjusted_reward(1.0, 512, False, threshold=512, penalty=0.2) == 0.8
    assert overlong_adjusted_reward(0.1, 512, False, threshold=512, penalty=0.2) == 0.0


def test_clip_higher_reports_asymmetric_bounds():
    logps = torch.zeros(2, 3)
    old = torch.zeros(2, 3)
    adv = torch.ones(2, 3)
    loss, stats = grpo_loss(
        logps,
        old,
        adv,
        mask=torch.ones(2, 3),
        clip_low=0.2,
        clip_high=0.28,
    )
    assert stats["clip_low"] == 0.2
    assert stats["clip_high"] == 0.28
    assert torch.isfinite(loss)
