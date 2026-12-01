"""P3：标准 GRPO（on-policy G=8，组内优势，k3 KL=0.02，clip=0.2）。"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import torch
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from grpo import group_advantages, grpo_loss  # noqa: E402
from reward_verifier import verify  # noqa: E402


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def seq_logps(model, tok, prompt, response, max_len, requires_grad=False):
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    r = tok(response.strip() + tok.eos_token, add_special_tokens=False)["input_ids"]
    ids = (p + r)[:max_len]
    if len(ids) <= len(p):
        return None, None
    x = torch.tensor([ids], device="cuda")
    ctx = torch.enable_grad() if requires_grad else torch.no_grad()
    with ctx:
        out = model(input_ids=x, attention_mask=torch.ones_like(x))
        logits = out.logits[0, :-1]
        target = torch.tensor(ids[1:], device="cuda")
        logp_all = torch.log_softmax(logits, dim=-1)
        token_lp = logp_all.gather(1, target[:, None]).squeeze(1)
        mask = torch.zeros_like(target, dtype=torch.float32)
        start = max(0, len(p) - 1)
        mask[start:] = 1.0
    return token_lp, mask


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
    ref = AutoModelForCausalLM.from_pretrained(cfg["model"], dtype=dtype, device_map={"": 0},
                                               trust_remote_code=False)
    policy = PeftModel.from_pretrained(policy, cfg["sft_adapter"], is_trainable=True)
    ref = PeftModel.from_pretrained(ref, cfg["sft_adapter"], is_trainable=False)
    policy.gradient_checkpointing_enable(); policy.enable_input_require_grads()
    ref.eval(); [p.requires_grad_(False) for p in ref.parameters()]
    save_dir = Path(cfg["save_dir"]); save_dir.mkdir(parents=True, exist_ok=True)
    opt = torch.optim.AdamW([p for p in policy.parameters() if p.requires_grad],
                            lr=float(cfg.get("lr", 1e-5)), weight_decay=0.0)
    bs = int(cfg.get("batch_prompts", 2)); G = int(cfg.get("group_size", 8))
    max_len = int(cfg.get("max_len", 1024)); max_new = int(cfg.get("max_new_tokens", 512))
    clip = float(cfg.get("clip", 0.2)); kl_coef = float(cfg.get("kl_coef", 0.02))
    total = args.max_steps or int(cfg.get("max_steps", 250))
    random.seed(int(cfg.get("seed", 42)))
    t0 = time.time(); losses, rewards, zero_var = [], [], []
    policy.train()
    for step in range(1, total + 1):
        batch = [random.choice(rows) for _ in range(bs)]
        prompts = [r["prompt"] for r in batch]
        enc = tok(prompts, return_tensors="pt", padding=True, truncation=True, max_length=1024).to("cuda")
        # 1) on-policy rollout：每个 prompt 采 G 条（G=8），温度 0.8 / top-p 0.95
        with torch.inference_mode():
            out = policy.generate(**enc, max_new_tokens=max_new, do_sample=True, temperature=0.8,
                                  top_p=0.95, num_return_sequences=G, pad_token_id=tok.pad_token_id)
        texts = tok.batch_decode(out[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
        group_rewards, sq = [], []
        for bi, r in enumerate(batch):
            rs = texts[bi*G:(bi+1)*G]
            g = [1.0 if verify(s, r.get("answer") or "") else 0.0 for s in rs]
            group_rewards.append(g); sq.append((r, rs))
        # 2) 规则 reward：verify 返回 True/False -> 1/0；每个 prompt 一个 group
        rew = torch.tensor(group_rewards, device="cuda")
        adv = group_advantages(rew)  # [B,G]；zero-var group 的 adv=0
        # 3) 逐样本重算 logprob：old/ref 只前向，new 需要梯度
        total_loss = 0.0
        opt.zero_grad(set_to_none=True)
        for bi, (r, rs) in enumerate(sq):
            for gi, resp in enumerate(rs):
                old_lp, mask = seq_logps(policy, tok, r["prompt"], resp, max_len, requires_grad=False)
                if old_lp is None:
                    continue
                ref_lp, _ = seq_logps(ref, tok, r["prompt"], resp, max_len, requires_grad=False)
                new_lp, _ = seq_logps(policy, tok, r["prompt"], resp, max_len, requires_grad=True)
                m = mask[: old_lp.numel()].to("cuda")
                a = torch.full_like(old_lp, float(adv[bi, gi]))
                loss, _ = grpo_loss(new_lp[None], old_lp[None], a[None], mask=m[None], ref_logps=ref_lp[None],
                                    clip=clip, kl_coef=kl_coef)
                # 对 batch 内所有 prompt/样本的 loss 求平均，再反传
                (loss / (bs * G)).backward()
                total_loss += float(loss.detach())
        torch.nn.utils.clip_grad_norm_([p for p in policy.parameters() if p.requires_grad], 1.0)
        opt.step()
        losses.append(total_loss / (bs * G))
        rewards.append(float(rew.mean())); zero_var.append(float((rew.std(dim=1) < 1e-4).float().mean()))
        if step % 5 == 0 or step == 1:
            print(f"step {step}/{total} loss={losses[-1]:.4f} reward={rewards[-1]:.3f} "
                  f"zero_var={zero_var[-1]:.2f} elapsed={time.time()-t0:.0f}s", flush=True)
    policy.save_pretrained(save_dir); tok.save_pretrained(save_dir)
    rec = {"run": str(save_dir), "config": args.config, "steps": total,
           "first_loss": losses[0] if losses else None, "last_loss": losses[-1] if losses else None,
           "reward_mean": sum(rewards)/len(rewards) if rewards else None,
           "zero_var_rate": sum(zero_var)/len(zero_var) if zero_var else None,
           "seconds": round(time.time()-t0, 1), "peak_gpu_gb": round(torch.cuda.max_memory_allocated()/2**30, 2)}
    (save_dir/"train_record.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(rec, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
