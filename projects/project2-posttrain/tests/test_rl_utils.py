"""RL 共享工具与 PPO KL 的最小单测（CPU；不加载真实模型）。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import rl_utils  # noqa: E402
from ppo import compute_gae, ppo_loss  # noqa: E402


class FakeTokenizer:
    """把普通字符映射为 ord；`<eos>` 映射为 999。"""

    eos_token = "<eos>"
    eos_token_id = 999
    pad_token = "<eos>"
    pad_token_id = 999

    def __call__(self, text, add_special_tokens=False):
        ids = []
        i = 0
        while i < len(text):
            if text.startswith(self.eos_token, i):
                ids.append(self.eos_token_id)
                i += len(self.eos_token)
            else:
                ids.append(ord(text[i]))
                i += 1
        return {"input_ids": ids}


def test_tokenize_preserves_eos_on_truncation():
    tok = FakeTokenizer()
    item = rl_utils.tokenize_prompt_response(tok, "ppp", "abcdef", max_len=6)
    assert item is not None
    assert len(item["input_ids"]) <= 6
    assert item["input_ids"][-1] == tok.eos_token_id
    assert item["labels"][-1] == tok.eos_token_id
    assert item["labels"][: item["prompt_len"]] == [-100] * item["prompt_len"]
    assert item["truncated"] is True


def test_tokenize_rejects_too_long_prompt():
    tok = FakeTokenizer()
    assert rl_utils.tokenize_prompt_response(tok, "pppppp", "a", max_len=5) is None


def test_response_mask_starts_at_last_prompt_token():
    mask = rl_utils.response_mask(prompt_len=3, target_len=5, device="cpu")
    assert mask.tolist() == [0.0, 0.0, 1.0, 1.0, 1.0]


def test_trim_generated_ids_keeps_real_eos_only():
    kept, hit = rl_utils.trim_generated_ids([1, 2, 3, 9, 9], 9)
    assert kept == [1, 2, 3, 9]
    assert hit is True
    kept, hit = rl_utils.trim_generated_ids([1, 2, 3], 9)
    assert kept == [1, 2, 3]
    assert hit is False


def test_eos_hit():
    assert rl_utils.eos_hit(torch.tensor([1, 2, 999]), 999) is True
    assert rl_utils.eos_hit(torch.tensor([1, 2, 3]), 999) is False


def test_ppo_kl_zero_when_policy_equals_ref():
    logps = torch.zeros(3)
    ref = torch.zeros(3)
    values = torch.zeros(3)
    loss, stats = ppo_loss(
        logps[None],
        logps[None],
        torch.zeros(3)[None],
        values[None],
        values[None],
        values[None],
        mask=torch.ones(3)[None],
        ref_logps=ref[None],
        kl_coef=0.02,
    )
    assert abs(stats["kl"]) < 1e-8
    assert abs(loss.item()) < 1e-8


def test_ppo_kl_positive_when_policy_differs():
    logps = torch.zeros(3)
    ref = torch.full((3,), 0.1)
    values = torch.zeros(3)
    loss, stats = ppo_loss(
        logps[None],
        logps[None],
        torch.zeros(3)[None],
        values[None],
        values[None],
        values[None],
        mask=torch.ones(3)[None],
        ref_logps=ref[None],
        kl_coef=0.02,
    )
    assert stats["kl"] > 0
    assert loss.item() > 0


def test_compute_gae_smoke():
    rewards = torch.ones(3, 1)
    values = torch.zeros(3, 1)
    dones = torch.ones(3, 1)
    adv, ret = compute_gae(rewards, values, dones, gamma=1.0, lam=1.0)
    assert ret.shape == rewards.shape
    assert torch.isfinite(adv).all()
