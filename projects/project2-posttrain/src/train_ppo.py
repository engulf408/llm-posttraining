"""P3：PPO 训练（共享 policy/value、GAE、clip、entropy、ref/KL）。

本轮 RL 修复点：
- 加 ref model 与 KL（默认 0.02），修复旧版“无 ref/KL”；
- 每 prompt 采样 G 条（默认 4），修复旧版 G=1；
- rollout / old logprob / ref logprob 在 `policy.eval()` 下计算；
- old/ref/new logprob 直接用实际采样 token，不 decode 后重 tokenize，也不人工补 EOS；
- 记录 reward、EOS/截断率、长度、policy/value loss、entropy、clipfrac、KL、EV、grad norm。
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
from rl_utils import response_mask, sequence_logps_from_ids, trim_generated_ids  # noqa: E402


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


class ValueHead(nn.Module):
    def __init__(self, hidden):
        super().__init__()
        self.v = nn.Linear(hidden, 1)

    def forward(self, h):
        return self.v(h).squeeze(-1)


def rollout_forward_from_ids(model, value_head, ids, prompt_len, requires_grad=False):
    """用实际 sampled token ids 计算 logprob/value/entropy/mask。"""
    x = torch.tensor([ids], device="cuda")
    ctx = torch.enable_grad() if requires_grad else torch.no_grad()
    with ctx:
        out = model(
            input_ids=x,
            attention_mask=torch.ones_like(x),
            output_hidden_states=True,
        )
        logits = out.logits[0, :-1]
        target = torch.tensor(ids[1:], device="cuda", dtype=torch.long)
        lp = torch.log_softmax(logits, -1).gather(1, target[:, None]).squeeze(1)
        vals = value_head(out.hidden_states[-1][0, :-1])
        mask = response_mask(prompt_len, target.numel(), device=lp.device)
        probs = torch.softmax(logits, -1)
        ent = -(probs * torch.log(probs + 1e-8)).sum(-1)
    return lp, vals, ent, mask


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--max-steps", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--save-dir", default=None)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config, encoding="utf-8"))
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rows = read_jsonl(cfg["data"])
    if args.limit:
        rows = rows[: args.limit]
    if not rows:
        raise SystemExit(f"PPO 数据为空: {cfg['data']}")

    tok = AutoTokenizer.from_pretrained(cfg["model"], trust_remote_code=False)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "left"
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16

    policy = AutoModelForCausalLM.from_pretrained(
        cfg["model"], torch_dtype=dtype, device_map={"": 0}, trust_remote_code=False
    )
    ref = AutoModelForCausalLM.from_pretrained(
        cfg["model"], torch_dtype=dtype, device_map={"": 0}, trust_remote_code=False
    )
    policy = PeftModel.from_pretrained(policy, cfg["sft_adapter"], is_trainable=True)
    ref = PeftModel.from_pretrained(ref, cfg["sft_adapter"], is_trainable=False)
    policy.gradient_checkpointing_enable()
    policy.enable_input_require_grads()
    ref.eval()
    for p in ref.parameters():
        p.requires_grad_(False)

    hidden = (
        policy.config.hidden_size
        if hasattr(policy.config, "hidden_size")
        else policy.config.text_config.hidden_size
    )
    vh = ValueHead(hidden).to("cuda", dtype=dtype)
    save_dir = Path(args.save_dir or cfg["save_dir"])
    save_dir.mkdir(parents=True, exist_ok=True)
    log_path = save_dir / "train_log.jsonl"
    params = [p for p in policy.parameters() if p.requires_grad] + list(vh.parameters())
    opt = torch.optim.AdamW(params, lr=float(cfg.get("lr", 1e-5)))

    bs = int(cfg.get("batch_prompts", 2))
    G = int(cfg.get("group_size", 4))
    max_new = int(cfg.get("max_new_tokens", 512))
    ppo_epochs = int(cfg.get("ppo_epochs", 2))
    clip = float(cfg.get("clip", 0.2))
    value_coef = float(cfg.get("value_coef", 0.5))
    entropy_coef = float(cfg.get("entropy_coef", 0.01))
    kl_coef = float(cfg.get("kl_coef", 0.02))
    temperature = float(cfg.get("temperature", 0.8))
    top_p = float(cfg.get("top_p", 0.95))
    total = args.max_steps or int(cfg.get("max_steps", 250))
    random.seed(int(cfg.get("seed", 42)))
    torch.manual_seed(int(cfg.get("seed", 42)))

    t0 = time.time()
    generated_tokens_total = 0
    recs = []
    for step in range(1, total + 1):
        batch = [random.choice(rows) for _ in range(bs)]
        prompts = [r["prompt"] for r in batch]
        enc = tok(
            prompts,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=1024,
        ).to("cuda")
        prompt_ids = [
            enc["input_ids"][bi][enc["attention_mask"][bi].bool()].tolist()
            for bi in range(len(batch))
        ]

        # 1) rollout 必须在 eval 模式：关闭 LoRA dropout
        policy.eval()
        vh.eval()
        with torch.inference_mode():
            out = policy.generate(
                **enc,
                max_new_tokens=max_new,
                do_sample=True,
                temperature=temperature,
                top_p=top_p,
                num_return_sequences=G,
                pad_token_id=tok.pad_token_id,
            )
        new_ids = out[:, enc["input_ids"].shape[1] :]

        samples = []
        eos_flags, lengths, trunc_flags = [], [], []
        for bi, r in enumerate(batch):
            for gi in range(G):
                gen_ids = new_ids[bi * G + gi].tolist()
                kept, hit_eos = trim_generated_ids(gen_ids, tok.eos_token_id)
                # reward 用文本；logprob 用实际 token ids
                text = tok.decode(kept, skip_special_tokens=True)
                reward = 1.0 if verify(text, r.get("answer") or "") else 0.0
                eos_flags.append(hit_eos)
                lengths.append(len(kept))
                trunc_flags.append((not hit_eos) and len(gen_ids) >= max_new)
                ids = list(prompt_ids[bi]) + list(kept)
                old = rollout_forward_from_ids(
                    policy, vh, ids, len(prompt_ids[bi]), requires_grad=False
                )
                if old is None:
                    continue
                lp, vals, ent, mask = old
                ref_lp, _ = sequence_logps_from_ids(
                    ref, prompt_ids[bi], kept, requires_grad=False
                )
                if ref_lp is None:
                    continue
                n = lp.numel()
                rewards = torch.zeros(n, device="cuda")
                rewards[-1] = reward
                dones = torch.zeros(n, device="cuda")
                dones[-1] = 1.0
                adv, ret = compute_gae(rewards[:, None], vals[:, None], dones[:, None])
                generated_tokens_total += len(ids) - len(prompt_ids[bi])
                samples.append(
                    (
                        ids,
                        len(prompt_ids[bi]),
                        lp.detach(),
                        vals.detach(),
                        adv[:, 0],
                        ret[:, 0],
                        reward,
                        ref_lp.detach(),
                    )
                )

        if not samples:
            continue

        # 2) 更新阶段切回 train，重算 new logprob/value
        policy.train()
        vh.train()
        opt.zero_grad(set_to_none=True)
        total_loss = 0.0
        agg = {
            "policy_loss": [],
            "value_loss": [],
            "entropy": [],
            "clipfrac": [],
            "approx_kl": [],
            "kl": [],
            "explained_var": [],
        }
        n_updates = max(1, len(samples) * ppo_epochs)
        for _ in range(ppo_epochs):
            for (
                ids,
                prompt_len,
                old_lp,
                old_vals,
                adv,
                ret,
                _reward,
                ref_lp,
            ) in samples:
                new = rollout_forward_from_ids(
                    policy, vh, ids, prompt_len, requires_grad=True
                )
                if new is None:
                    continue
                lp, vals, ent, mask = new
                n = min(lp.numel(), old_lp.numel())
                loss, stats = ppo_loss(
                    lp[:n][None],
                    old_lp[:n][None],
                    adv[:n][None],
                    vals[:n][None],
                    old_vals[:n][None],
                    ret[:n][None],
                    mask=mask[:n][None],
                    clip=clip,
                    value_coef=value_coef,
                    entropy_coef=entropy_coef,
                    entropy=ent[:n][None],
                    ref_logps=ref_lp[:n][None],
                    kl_coef=kl_coef,
                )
                (loss / n_updates).backward()
                total_loss += float(loss.detach())
                for key in agg:
                    if key != "explained_var":
                        agg[key].append(stats[key])
                with torch.no_grad():
                    var_ret = ret[:n].var()
                    ev = (
                        float(1.0 - (ret[:n] - vals[:n]).var() / var_ret)
                        if float(var_ret) > 1e-8
                        else 0.0
                    )
                agg["explained_var"].append(ev)

        grad_norm = torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        rec = {
            "step": step,
            "loss": total_loss / n_updates,
            "reward": sum(s[6] for s in samples) / len(samples),
            "eos_rate": sum(eos_flags) / max(1, len(eos_flags)),
            "trunc_rate": sum(trunc_flags) / max(1, len(trunc_flags)),
            "avg_len": sum(lengths) / max(1, len(lengths)),
            "samples": len(samples),
            "grad_norm": float(grad_norm),
            "elapsed": round(time.time() - t0, 1),
        }
        for key, vals in agg.items():
            rec[key] = sum(vals) / max(1, len(vals))
        recs.append(rec)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if step % 5 == 0 or step == 1:
            print(
                f"step {step}/{total} loss={rec['loss']:.4f} reward={rec['reward']:.3f} "
                f"eos={rec['eos_rate']:.2f} trunc={rec['trunc_rate']:.2f} kl={rec['kl']:.4f} "
                f"clipfrac={rec['clipfrac']:.3f} value={rec['value_loss']:.3f} "
                f"ev={rec['explained_var']:.3f}",
                flush=True,
            )

    policy.save_pretrained(save_dir)
    tok.save_pretrained(save_dir)
    torch.save(vh.state_dict(), save_dir / "value_head.pt")
    def _weighted_last_k(recs, key, k):
        tail = recs[-k:]
        total = sum(int(r.get("samples", 0)) for r in tail)
        num = sum(float(r.get(key, 0.0)) * int(r.get("samples", 0)) for r in tail)
        return (num / total) if total else None

    eos_count_total = sum(round(float(r.get("eos_rate", 0.0)) * int(r.get("samples", 0))) for r in recs)
    trunc_count_total = sum(round(float(r.get("trunc_rate", 0.0)) * int(r.get("samples", 0))) for r in recs)
    samples_total = sum(int(r.get("samples", 0)) for r in recs)
    out = {
        "run": str(save_dir),
        "config": args.config,
        "steps": len(recs),
        "last_loss": recs[-1]["loss"] if recs else None,
        "last_reward": recs[-1]["reward"] if recs else None,
        "reward_mean": (sum(r["reward"] for r in recs) / len(recs)) if recs else None,
        "nan_detected": any(isinstance(r.get("loss"), float) and r["loss"] != r["loss"] for r in recs),
        "last_eos_rate": recs[-1]["eos_rate"] if recs else None,
        "last_trunc_rate": recs[-1]["trunc_rate"] if recs else None,
        "eos_count_total": eos_count_total,
        "trunc_count_total": trunc_count_total,
        "samples_total": samples_total,
        "eos_rate_mean": (eos_count_total / samples_total) if samples_total else None,
        "trunc_rate_mean": (trunc_count_total / samples_total) if samples_total else None,
        "eos_rate_last20": _weighted_last_k(recs, "eos_rate", 20),
        "trunc_rate_last20": _weighted_last_k(recs, "trunc_rate", 20),
        "last_kl": recs[-1]["kl"] if recs else None,
        "last_clipfrac": recs[-1]["clipfrac"] if recs else None,
        "first_value_loss": recs[0]["value_loss"] if recs else None,
        "last_value_loss": recs[-1]["value_loss"] if recs else None,
        "value_loss_reduction": ((recs[0]["value_loss"] - recs[-1]["value_loss"]) / recs[0]["value_loss"]) if len(recs) > 1 and recs[0]["value_loss"] else None,
        "last_explained_var": recs[-1]["explained_var"] if recs else None,
        "generated_tokens_total": generated_tokens_total,
        "seconds": round(time.time() - t0, 1),
        "peak_gpu_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2),
        "log": str(log_path),
    }
    (save_dir / "train_record.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
