"""P3：GRPO 训练（on-policy G=8、组内优势、k3 KL、clip=0.2）。

本轮 RL 修复点：
- rollout / old logprob / ref logprob 在 `policy.eval()` 下计算；
- 更新阶段再 `policy.train()`，保证 old/new logprob 的 dropout 口径一致；
- old/ref/new logprob 直接用实际采样 token（prompt_ids + generated_ids），
  不再 decode 成文本后重新 tokenize，也不人工补 EOS；
- 记录 reward、zero-var、EOS 率、截断率、长度、KL、clipfrac、grad norm。
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

import torch
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dapo import dynamic_sample_keep, overlong_adjusted_reward  # noqa: E402
from grpo import group_advantages, grpo_loss  # noqa: E402
from reward_verifier import verify  # noqa: E402
from rl_utils import sequence_logps_from_ids, trim_generated_ids  # noqa: E402


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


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
        raise SystemExit(f"GRPO 数据为空: {cfg['data']}")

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

    save_dir = Path(args.save_dir or cfg["save_dir"])
    save_dir.mkdir(parents=True, exist_ok=True)
    log_path = save_dir / "train_log.jsonl"
    opt = torch.optim.AdamW(
        [p for p in policy.parameters() if p.requires_grad],
        lr=float(cfg.get("lr", 1e-5)),
        weight_decay=float(cfg.get("weight_decay", 0.0)),
    )
    bs = int(cfg.get("batch_prompts", 2))
    G = int(cfg.get("group_size", 8))
    max_new = int(cfg.get("max_new_tokens", 512))
    clip = float(cfg.get("clip", 0.2))
    clip_low = float(cfg.get("clip_low", clip))
    clip_high = float(cfg.get("clip_high", clip))
    kl_coef = float(cfg.get("kl_coef", 0.02))
    temperature = float(cfg.get("temperature", 0.8))
    top_p = float(cfg.get("top_p", 0.95))
    dapo_dynamic_sampling = bool(cfg.get("dapo_dynamic_sampling", False))
    dapo_overlong_shaping = bool(cfg.get("dapo_overlong_shaping", False))
    overlong_penalty = float(cfg.get("overlong_penalty", 0.2))
    overlong_threshold = int(cfg.get("overlong_threshold", max_new))
    dapo_token_level = bool(cfg.get("dapo_token_level", True))  # 现有 GRPO 已 token-level，记录供 LOO
    total = args.max_steps or int(cfg.get("max_steps", 250))
    random.seed(int(cfg.get("seed", 42)))
    torch.manual_seed(int(cfg.get("seed", 42)))

    t0 = time.time()
    losses, rewards, zero_var = [], [], []
    log_rows = []
    for step in range(1, total + 1):
        batch = [random.choice(rows) for _ in range(bs)]
        prompts = [r["prompt"] for r in batch]
        enc = tok(prompts, return_tensors="pt", padding=True, truncation=True, max_length=1024).to("cuda")
        # 实际 prompt token（去掉 left padding）
        prompt_ids = [
            enc["input_ids"][bi][enc["attention_mask"][bi].bool()].tolist()
            for bi in range(len(batch))
        ]

        # 1) rollout 必须在 eval 模式：关闭 LoRA dropout
        policy.eval()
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

        group_rewards, samples, eos_flags, lengths, trunc_flags = [], [], [], [], []
        for bi, r in enumerate(batch):
            g = []
            for gi in range(G):
                gen_ids = new_ids[bi * G + gi].tolist()
                kept, hit_eos = trim_generated_ids(gen_ids, tok.eos_token_id)
                # 只用于 reward 的文本解码；logprob 不重新 tokenize
                text = tok.decode(kept, skip_special_tokens=True)
                reward = 1.0 if verify(text, r.get("answer") or "") else 0.0
                if dapo_overlong_shaping:
                    reward = overlong_adjusted_reward(
                        reward, len(kept), hit_eos,
                        threshold=overlong_threshold, penalty=overlong_penalty,
                    )
                g.append(reward)
                eos_flags.append(hit_eos)
                lengths.append(len(kept))
                trunc_flags.append((not hit_eos) and len(gen_ids) >= max_new)
                samples.append((bi, gi, prompt_ids[bi], kept))
            group_rewards.append(g)

        generated_tokens_total = int(new_ids.ne(tok.pad_token_id).sum())
        rew_all = torch.tensor(group_rewards, device="cuda")
        zero_var_all = float((rew_all.std(dim=1) < 1e-4).float().mean())
        group_lengths = [
            sum(lengths[bi * G : (bi + 1) * G]) for bi in range(len(batch))
        ]

        # DAPO-style zero-var filtering：丢弃全对/全错的 group；保留的 group 才参与更新
        if dapo_dynamic_sampling:
            keep = dynamic_sample_keep(group_rewards, G)
            dropped_groups = len(group_rewards) - len(keep)
            if not keep:
                rec = {
                    "step": step,
                    "loss": None,
                    "reward": 0.0,
                    "zero_var": 1.0,
                    "zero_var": zero_var_all,
                    "zero_var_kept": 1.0,
                    "dropped_groups": dropped_groups,
                    "kept_groups": 0,
                    "dropped_groups_tokens": sum(group_lengths),
                    "generated_tokens_total": generated_tokens_total,
                    "eos_rate": sum(eos_flags) / max(1, len(eos_flags)),
                    "trunc_rate": sum(trunc_flags) / max(1, len(trunc_flags)),
                    "avg_len": sum(lengths) / max(1, len(lengths)),
                    "elapsed": round(time.time() - t0, 1),
                }
                log_rows.append(rec)
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                if step % 5 == 0 or step == 1:
                    print(f"step {step}/{total} all groups zero-var; skip update", flush=True)
                continue
            adv_index = {bi: i for i, bi in enumerate(keep)}
            dropped_groups_tokens = sum(
                group_lengths[bi] for bi in range(len(group_rewards)) if bi not in adv_index
            )
            rew = torch.tensor([group_rewards[bi] for bi in keep], device="cuda")
            adv = group_advantages(rew)
            samples = [s for s in samples if s[0] in adv_index]
        else:
            dropped_groups = 0
            dropped_groups_tokens = 0
            adv_index = {bi: bi for bi in range(len(group_rewards))}
            rew = torch.tensor(group_rewards, device="cuda")
            adv = group_advantages(rew)

        # 2) old/ref logprob 使用实际 sampled token，且在 eval 下计算
        old_items = []
        with torch.no_grad():
            for bi, gi, pids, kept in samples:
                old_lp, mask = sequence_logps_from_ids(policy, pids, kept, requires_grad=False)
                if old_lp is None:
                    continue
                ref_lp, _ = sequence_logps_from_ids(ref, pids, kept, requires_grad=False)
                if ref_lp is None:
                    continue
                old_items.append((pids, kept, old_lp.detach(), mask, ref_lp.detach(), bi, gi))

        policy.train()
        opt.zero_grad(set_to_none=True)
        total_loss = 0.0
        kl_vals, approx_kl_vals, clipfrac_vals = [], [], []
        for pids, kept, old_lp, mask, ref_lp, bi, gi in old_items:
            if bi not in adv_index:
                continue
            new_lp, _ = sequence_logps_from_ids(policy, pids, kept, requires_grad=True)
            if new_lp is None:
                continue
            m = mask[: new_lp.numel()].to("cuda")
            a = torch.full_like(new_lp, float(adv[adv_index[bi], gi]))
            loss, stats = grpo_loss(
                new_lp[None],
                old_lp[None],
                a[None],
                mask=m[None],
                ref_logps=ref_lp[None],
                clip=clip,
                clip_low=clip_low,
                clip_high=clip_high,
                kl_coef=kl_coef,
            )
            (loss / max(1, len(old_items))).backward()
            total_loss += float(loss.detach())
            kl_vals.append(stats["kl"])
            approx_kl_vals.append(stats["approx_kl"])
            clipfrac_vals.append(stats["clipfrac"])

        grad_norm = torch.nn.utils.clip_grad_norm_(
            [p for p in policy.parameters() if p.requires_grad], 1.0
        )
        opt.step()
        steps_effective = max(1, len(old_items))
        losses.append(total_loss / steps_effective)
        rewards.append(float(rew.mean()))
        zero_var.append(float((rew.std(dim=1) < 1e-4).float().mean()))
        rec = {
            "step": step,
            "loss": losses[-1],
            "reward": rewards[-1],
            "zero_var": zero_var_all,
            "zero_var_kept": zero_var[-1],
            "eos_rate": sum(eos_flags) / max(1, len(eos_flags)),
            "trunc_rate": sum(trunc_flags) / max(1, len(trunc_flags)),
            "avg_len": sum(lengths) / max(1, len(lengths)),
            "kl": sum(kl_vals) / max(1, len(kl_vals)),
            "approx_kl": sum(approx_kl_vals) / max(1, len(approx_kl_vals)),
            "clipfrac": sum(clipfrac_vals) / max(1, len(clipfrac_vals)),
            "grad_norm": float(grad_norm),
            "valid_samples": len(old_items),
            "dropped_groups": dropped_groups,
            "kept_groups": len(adv),
            "dropped_groups_tokens": dropped_groups_tokens,
            "generated_tokens_total": generated_tokens_total,
            "generated_tokens_kept": max(0, generated_tokens_total - dropped_groups_tokens),
            "clip_low": clip_low,
            "clip_high": clip_high,
            "dapo_token_level": dapo_token_level,
            "elapsed": round(time.time() - t0, 1),
        }
        log_rows.append(rec)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if step % 5 == 0 or step == 1:
            print(
                f"step {step}/{total} loss={rec['loss']:.4f} reward={rec['reward']:.3f} "
                f"zero_var={rec['zero_var']:.2f} kl={rec['kl']:.4f} "
                f"eos={rec['eos_rate']:.2f} trunc={rec['trunc_rate']:.2f} "
                f"clipfrac={rec['clipfrac']:.3f}",
                flush=True,
            )

    policy.save_pretrained(save_dir)
    tok.save_pretrained(save_dir)
    rec = {
        "run": str(save_dir),
        "config": args.config,
        "steps": len(log_rows),
        "first_loss": losses[0] if losses else None,
        "last_loss": losses[-1] if losses else None,
        "reward_mean": sum(rewards) / len(rewards) if rewards else None,
        "zero_var_rate": sum(zero_var) / len(zero_var) if zero_var else None,
        "last_eos_rate": log_rows[-1].get("eos_rate") if log_rows else None,
        "last_trunc_rate": log_rows[-1].get("trunc_rate") if log_rows else None,
        "last_kl": log_rows[-1].get("kl") if log_rows else None,
        "last_clipfrac": log_rows[-1].get("clipfrac") if log_rows else None,
        "seconds": round(time.time() - t0, 1),
        "peak_gpu_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2),
        "log": str(log_path),
    }
    (save_dir / "train_record.json").write_text(
        json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(rec, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
