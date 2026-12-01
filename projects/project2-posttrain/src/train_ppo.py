"""P3：PPO 训练（共享 policy/value、GAE、clip=0.2、value=0.5、entropy=0.01）。

⚠️ 已知实现差异（2026-11-30 诊断）：
- 冻结设计要求 G=4、KL=0.02；
- 当前代码每 prompt 只采 1 条，且没有 ref model / KL 项；
- 因此本脚本产出的“PPO 全 0”只能说明该实现未按设计跑通，
  不能作为“PPO 方法失败”的结论。详见 reports/RL_DIAGNOSIS_20261130.md。
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

import torch
import torch.nn as nn
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ppo import compute_gae, ppo_loss  # noqa: E402
from reward_verifier import verify  # noqa: E402


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


class ValueHead(nn.Module):
    def __init__(self, hidden):
        super().__init__()
        self.v = nn.Linear(hidden, 1)

    def forward(self, h):
        return self.v(h).squeeze(-1)


def rollout_forward(model, value_head, tok, prompt, response, max_len, requires_grad=False):
    # prompt 的 label 不参与 policy loss；只保留 response token + EOS
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    r = tok(response.strip() + tok.eos_token, add_special_tokens=False)["input_ids"]
    ids = (p + r)[:max_len]
    if len(ids) <= len(p) + 1:
        return None
    x = torch.tensor([ids], device="cuda")
    ctx = torch.enable_grad() if requires_grad else torch.no_grad()
    with ctx:
        out = model(input_ids=x, attention_mask=torch.ones_like(x), output_hidden_states=True)
        logits = out.logits[0, :-1]
        target = torch.tensor(ids[1:], device="cuda")
        lp = torch.log_softmax(logits, -1).gather(1, target[:, None]).squeeze(1)
        # value head 与 policy 共享 hidden states；mask 从 response 起点开始
        vals = value_head(out.hidden_states[-1][0, :-1])
        mask = torch.zeros_like(target, dtype=torch.float32)
        mask[max(0, len(p) - 1):] = 1.0
        probs = torch.softmax(logits, -1)
        ent = -(probs * torch.log(probs + 1e-8)).sum(-1)
    return lp, vals, ent, mask


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--max-steps", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config, encoding="utf-8"))
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rows = read_jsonl(cfg["data"])
    if args.limit:
        rows = rows[: args.limit]
    tok = AutoTokenizer.from_pretrained(cfg["model"], trust_remote_code=False)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "left"
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    policy = AutoModelForCausalLM.from_pretrained(cfg["model"], dtype=dtype, device_map={"": 0},
                                                  trust_remote_code=False)
    policy = PeftModel.from_pretrained(policy, cfg["sft_adapter"], is_trainable=True)
    policy.gradient_checkpointing_enable(); policy.enable_input_require_grads()
    hidden = policy.config.hidden_size if hasattr(policy.config, "hidden_size") else policy.config.text_config.hidden_size
    vh = ValueHead(hidden).to("cuda", dtype=dtype)
    save_dir = Path(cfg["save_dir"]); save_dir.mkdir(parents=True, exist_ok=True)
    params = [p for p in policy.parameters() if p.requires_grad] + list(vh.parameters())
    opt = torch.optim.AdamW(params, lr=float(cfg.get("lr", 1e-5)))
    bs = int(cfg.get("batch_prompts", 2)); max_len = int(cfg.get("max_len", 1024))
    max_new = int(cfg.get("max_new_tokens", 512)); ppo_epochs = int(cfg.get("ppo_epochs", 2))
    total = args.max_steps or int(cfg.get("max_steps", 250))
    random.seed(int(cfg.get("seed", 42)))
    t0 = time.time(); recs = []
    policy.train(); vh.train()
    for step in range(1, total + 1):
        batch = [random.choice(rows) for _ in range(bs)]
        prompts = [r["prompt"] for r in batch]
        enc = tok(prompts, return_tensors="pt", padding=True, truncation=True, max_length=1024).to("cuda")
        # 1) rollout：当前实现每个 prompt 只生成 1 条（与设计 G=4 不一致）
        with torch.inference_mode():
            out = policy.generate(**enc, max_new_tokens=max_new, do_sample=True, temperature=0.8,
                                  top_p=0.95, pad_token_id=tok.pad_token_id)
        texts = tok.batch_decode(out[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
        samples = []
        for r, resp in zip(batch, texts):
            reward = 1.0 if verify(resp, r.get("answer") or "") else 0.0
            old = rollout_forward(policy, vh, tok, r["prompt"], resp, max_len, requires_grad=False)
            if old is None:
                continue
            lp, vals, ent, mask = old
            n = lp.numel()
            # 2) 只有最后一个 token 给 reward，其余 token reward=0；GAE 再反传
            rewards = torch.zeros(n, device="cuda"); rewards[-1] = reward
            dones = torch.zeros(n, device="cuda"); dones[-1] = 1.0
            adv, ret = compute_gae(rewards[:, None], vals[:, None], dones[:, None])
            samples.append((r, resp, lp.detach(), vals.detach(), mask, adv[:, 0], ret[:, 0], reward))
        if not samples:
            continue
        # 3) PPO 多 epoch 更新：重算 new logprob/value，与 old 做 ratio
        opt.zero_grad(set_to_none=True)
        total_loss = 0.0
        for epoch in range(ppo_epochs):
            for (r, resp, old_lp, old_vals, mask, adv, ret, reward) in samples:
                new = rollout_forward(policy, vh, tok, r["prompt"], resp, max_len, requires_grad=True)
                if new is None:
                    continue
                lp, vals, ent, m = new
                n = min(lp.numel(), old_lp.numel())
                loss, _ = ppo_loss(lp[:n][None], old_lp[:n][None], adv[:n][None], vals[:n][None],
                                   old_vals[:n][None], ret[:n][None], mask=m[:n][None],
                                   clip=float(cfg.get("clip", 0.2)), value_coef=float(cfg.get("value_coef", 0.5)),
                                   entropy_coef=float(cfg.get("entropy_coef", 0.01)), entropy=ent[:n][None])
                (loss / (len(samples) * ppo_epochs)).backward()
                total_loss += float(loss.detach())
        torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step()
        rec = {"step": step, "loss": total_loss / (len(samples) * ppo_epochs),
               "reward": sum(s[-1] for s in samples) / len(samples)}
        recs.append(rec)
        if step % 5 == 0 or step == 1:
            print(f"step {step}/{total} loss={rec['loss']:.4f} reward={rec['reward']:.2f} elapsed={time.time()-t0:.0f}s", flush=True)
    policy.save_pretrained(save_dir); tok.save_pretrained(save_dir)
    torch.save(vh.state_dict(), save_dir / "value_head.pt")
    out = {"run": str(save_dir), "config": args.config, "steps": len(recs),
           "last_loss": recs[-1]["loss"] if recs else None, "last_reward": recs[-1]["reward"] if recs else None,
           "seconds": round(time.time()-t0, 1), "peak_gpu_gb": round(torch.cuda.max_memory_allocated()/2**30, 2)}
    (save_dir/"train_record.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
