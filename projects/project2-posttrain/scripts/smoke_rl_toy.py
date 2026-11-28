"""GRPO / PPO 本地 toy 冒烟（0.6B，无 rollout；验证 loss/反向/显存）。

真实 on-policy rollout 冒烟在 24G 租卡上做；本脚本只证明标准 loss 能在本地模型上反传。
"""

from __future__ import annotations

import os

import copy
import json
import sys
import time
from pathlib import Path

import torch
import torch.nn as nn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.common import read_jsonl  # noqa: E402
from src.grpo import group_advantages, grpo_loss  # noqa: E402
from src.ppo import compute_gae, ppo_loss  # noqa: E402

MODEL = os.environ.get("PROJECT2_MODEL_06B", "D:/models/Qwen3-0.6B-Base")
DATA = Path(os.environ.get("PROJECT2_SMOKE_DATA", "C:/Users/33709/Desktop/大模型后训练实习/projects/sft-peft-lab/data/processed/train.jsonl"))
OUT = ROOT / "results" / "smoke"
PROMPT = "问题：{q}\n请逐步推理，并在最后一行以 #### 给出最终答案。\n答案："


def load():
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import LoraConfig, get_peft_model

    tok = AutoTokenizer.from_pretrained(MODEL)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    base = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16, device_map={"": 0})
    base.config.use_cache = False
    ref = copy.deepcopy(base).eval()
    for p in ref.parameters():
        p.requires_grad_(False)
    cfg = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, bias="none", task_type="CAUSAL_LM",
                     target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
    policy = get_peft_model(base, cfg)
    policy.gradient_checkpointing_enable()
    policy.enable_input_require_grads()
    return tok, policy, ref


def seq_logp(model, tok, prompt, resp, requires_grad=False):
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    r = tok(resp, add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
    ids = (p + r)[:1024]
    start = min(len(p), len(ids) - 1)
    x = torch.tensor([ids], device="cuda")
    with torch.enable_grad() if requires_grad else torch.no_grad():
        out = model(x, output_hidden_states=True)
        logits, hidden = out.logits[0], out.hidden_states[-1][0]
        logp = torch.log_softmax(logits.float(), dim=-1)
        vals = torch.stack([logp[t - 1, ids[t]] for t in range(start + 1, len(ids))])
        return vals.sum(), vals, hidden[start : len(ids)].mean(0)


def run(mode: str, steps: int = 2):
    tok, policy, ref = load()
    value_head = nn.Linear(policy.config.hidden_size, 1).to("cuda", dtype=torch.bfloat16)
    params = [p for p in policy.parameters() if p.requires_grad] + list(value_head.parameters())
    opt = torch.optim.AdamW(params, lr=1e-5)
    rows = read_jsonl(DATA)[:2]
    torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    losses = []
    policy.train()
    for step in range(steps):
        group_logps, group_rewards, group_masks, seq_values = [], [], [], []
        for row in rows:
            prompt = row.get("prompt") or PROMPT.format(q=row["question"])
            gold = str(row.get("gold") or row.get("answer"))
            cands = [row.get("response") or row.get("answer"), "答案是 0。\n#### 0"]
            rewards = [1.0 if f"#### {gold}" in c else 0.0 for c in cands]
            logps, vals_list, hidden_list = [], [], []
            for c in cands:
                lp, tok_lp, h = seq_logp(policy, tok, prompt, c, requires_grad=True)
                logps.append(lp)
                vals_list.append(tok_lp)
                hidden_list.append(h)
            group_logps.append(torch.stack(logps))
            group_rewards.append(torch.tensor(rewards, device="cuda"))
            group_masks.append(torch.ones(1, len(vals_list[0]), device="cuda"))
            seq_values.append(value_head(torch.stack(hidden_list)).squeeze(-1))
        if mode == "grpo":
            logps = torch.cat([a.unsqueeze(0) for a in group_logps], dim=0)  # [B,G]
            adv = group_advantages(torch.stack(group_rewards))
            # toy: 每个候选的 token logp 求和作为序列 logp；mask 全 1
            loss, stats = grpo_loss(logps[:, :1], logps[:, :1].detach(), adv[:, :1], mask=torch.ones_like(logps[:, :1]))
        else:
            logps_c = torch.stack([a[0] for a in group_logps])  # 每个 prompt 的 chosen
            adv = torch.stack([r[0] - v[0] for r, v in zip(group_rewards, seq_values)])
            values = torch.stack([v[0] for v in seq_values]).unsqueeze(1)
            returns = values + adv.unsqueeze(1)
            loss, stats = ppo_loss(logps_c.unsqueeze(1), logps_c.detach().unsqueeze(1), adv.unsqueeze(1),
                                   values, values.detach(), returns,
                                   mask=torch.ones_like(logps_c.unsqueeze(1)), value_coef=0.5,
                                   entropy=None)
        loss.backward()
        opt.step()
        opt.zero_grad(set_to_none=True)
        losses.append(float(loss.detach()))
    OUT.mkdir(parents=True, exist_ok=True)
    result = {"mode": mode, "steps": steps, "losses": losses,
              "peak_gpu_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2),
              "seconds": round(time.time() - t0, 1),
              "note": "toy loss/backward smoke; no on-policy rollout"}
    (OUT / f"smoke_{mode}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["grpo", "ppo"], required=True)
    ap.add_argument("--steps", type=int, default=2)
    a = ap.parse_args()
    run(a.mode, a.steps)
