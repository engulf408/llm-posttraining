"""P3：GRPO / DAPO-style 训练。

- 标准 GRPO：on-policy G=8、组内优势、k3 KL、clip=0.2、sample-level loss；
- DAPO full：clip-higher、dynamic sampling（继续采样填满 batch）、
  token-level total-token loss、overlong soft penalty、KL=0；
- rollout / old / ref logprob 全部用实际 sampled token，且在 eval 模式下；
- 记录 pre-filter zero-var、dropped groups/tokens、generated tokens、KL、clipfrac、EOS、长度。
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
    dapo_token_level = bool(cfg.get("dapo_token_level", False))
    dapo_max_attempts = int(cfg.get("dapo_max_attempts", 4))
    overlong_max_len = int(cfg.get("overlong_max_len", max_new))
    overlong_buffer_len = max(1, int(cfg.get("overlong_buffer_len", 128)))
    overlong_penalty_factor = float(cfg.get("overlong_penalty_factor", 0.2))
    total = args.max_steps or int(cfg.get("max_steps", 250))
    random.seed(int(cfg.get("seed", 42)))
    torch.manual_seed(int(cfg.get("seed", 42)))

    t0 = time.time()
    losses, rewards, zero_var = [], [], []
    log_rows = []

    for step in range(1, total + 1):
        # 1) 采样直到有效 group 填满 bs（DAPO dynamic sampling）
        all_group_rewards = []       # 所有候选 group（用于 pre-filter zero-var）
        accepted_group_rewards = []  # 有效 group，形状 [kept_bs, G]
        accepted_group_samples = []  # 与 accepted_group_rewards 对齐
        generated_tokens_total = 0
        accepted_tokens = 0
        dropped_groups = 0
        dropped_groups_tokens = 0
        overlong_penalized = 0
        overlong_eos_penalized = 0
        attempts = 0
        while len(accepted_group_rewards) < bs and attempts < dapo_max_attempts:
            need = bs - len(accepted_group_rewards)
            batch = [random.choice(rows) for _ in range(need)]
            prompts = [r["prompt"] for r in batch]
            enc = tok(prompts, return_tensors="pt", padding=True, truncation=True, max_length=1024).to("cuda")
            prompt_ids = [
                enc["input_ids"][bi][enc["attention_mask"][bi].bool()].tolist()
                for bi in range(len(batch))
            ]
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
            attempts += 1
            for bi, r in enumerate(batch):
                group_rewards = []
                group_samples = []
                for gi in range(G):
                    gen_ids = new_ids[bi * G + gi].tolist()
                    kept, hit_eos = trim_generated_ids(gen_ids, tok.eos_token_id)
                    text = tok.decode(kept, skip_special_tokens=True)
                    reward = 1.0 if verify(text, r.get("answer") or "") else 0.0
                    if dapo_overlong_shaping and len(kept) > overlong_max_len:
                        overlong_penalized += 1
                        if hit_eos:
                            overlong_eos_penalized += 1
                    if dapo_overlong_shaping:
                        reward = overlong_adjusted_reward(
                            reward,
                            len(kept),
                            hit_eos,
                            max_len=overlong_max_len,
                            buffer_len=overlong_buffer_len,
                            penalty_factor=overlong_penalty_factor,
                        )
                    group_rewards.append(reward)
                    group_samples.append((prompt_ids[bi], kept, hit_eos))
                    generated_tokens_total += len(kept)
                all_group_rewards.append(group_rewards)
                valid = (not dapo_dynamic_sampling) or (0.0 < sum(group_rewards) < float(G))
                if not valid:
                    dropped_groups += 1
                    dropped_groups_tokens += sum(len(s[1]) for s in group_samples)
                    continue
                accepted_group_rewards.append(group_rewards)
                accepted_group_samples.append(group_samples)
                accepted_tokens += sum(len(s[1]) for s in group_samples)

        if not accepted_group_rewards:
            rec = {
                "step": step,
                "loss": None,
                "reward": 0.0,
                "zero_var_all": 1.0 if all_group_rewards else 0.0,
                "zero_var_kept": 1.0,
                "dropped_groups": dropped_groups,
                "kept_groups": 0,
                "dropped_groups_tokens": dropped_groups_tokens,
                "generated_tokens_total": generated_tokens_total,
                "generated_tokens_kept": accepted_tokens,
                "eos_rate": 0.0,
                "trunc_rate": 1.0,
                "avg_len": 0.0,
                "attempts": attempts,
                "overlong_penalized": overlong_penalized,
                "overlong_eos_penalized": overlong_eos_penalized,
                "batch_filled": False,
                "nan_detected": False,
                "elapsed": round(time.time() - t0, 1),
            }
            log_rows.append(rec)
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if step % 5 == 0 or step == 1:
                print(f"step {step}/{total} all groups zero-var; skip update", flush=True)
            continue

        accepted = []
        for gidx, samples in enumerate(accepted_group_samples):
            for gi, (pids, kept, hit_eos) in enumerate(samples):
                accepted.append((pids, kept, gidx, gi, accepted_group_rewards[gidx][gi], hit_eos))

        batch_filled = len(accepted_group_rewards) >= bs
        rew = torch.tensor(accepted_group_rewards, device="cuda")
        adv = group_advantages(rew)
        zero_var_all = float((torch.tensor(all_group_rewards, device="cuda").std(dim=1) < 1e-4).float().mean())
        zero_var_kept = float((rew.std(dim=1) < 1e-4).float().mean())

        # 2) old/ref logprob（实际 token，eval 模式）
        old_items = []
        with torch.no_grad():
            for pids, kept, gidx, gi, reward, hit_eos in accepted:
                old_lp, mask = sequence_logps_from_ids(policy, pids, kept, requires_grad=False)
                if old_lp is None:
                    continue
                ref_lp, _ = sequence_logps_from_ids(ref, pids, kept, requires_grad=False)
                if ref_lp is None:
                    continue
                old_items.append((pids, kept, old_lp.detach(), mask, ref_lp.detach(), gidx, gi))

        policy.train()
        opt.zero_grad(set_to_none=True)
        total_loss = 0.0
        kl_vals, approx_kl_vals, clipfrac_vals = [], [], []
        total_tokens = max(1, sum(int(x[3].sum()) for x in old_items))
        n_updates = max(1, len(old_items))
        for pids, kept, old_lp, mask, ref_lp, gidx, gi in old_items:
            new_lp, _ = sequence_logps_from_ids(policy, pids, kept, requires_grad=True)
            if new_lp is None:
                continue
            m = mask[: new_lp.numel()].to("cuda")
            a = torch.full_like(new_lp, float(adv[gidx, gi]))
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
            weight = (int(mask.sum()) / total_tokens) if dapo_token_level else (1.0 / n_updates)
            (loss * weight).backward()
            total_loss += float(loss.detach()) * weight
            kl_vals.append(stats["kl"])
            approx_kl_vals.append(stats["approx_kl"])
            clipfrac_vals.append(stats["clipfrac"])

        grad_norm = torch.nn.utils.clip_grad_norm_(
            [p for p in policy.parameters() if p.requires_grad], 1.0
        )
        opt.step()
        losses.append(total_loss)
        rewards.append(float(rew.mean()))
        zero_var.append(zero_var_kept)
        eos_flags = [x[5] for x in accepted]
        trunc_flags = [(not x[5]) and len(x[1]) >= max_new for x in accepted]
        rec = {
            "step": step,
            "loss": total_loss,
            "reward": rewards[-1],
            "zero_var_all": zero_var_all,
            "zero_var_kept": zero_var_kept,
            "dropped_groups": dropped_groups,
            "kept_groups": len(accepted_group_rewards),
            "dropped_groups_tokens": dropped_groups_tokens,
            "generated_tokens_total": generated_tokens_total,
            "generated_tokens_kept": accepted_tokens,
            "eos_rate": sum(eos_flags) / max(1, len(eos_flags)),
            "trunc_rate": sum(trunc_flags) / max(1, len(trunc_flags)),
            "avg_len": sum(len(x[1]) for x in accepted) / max(1, len(accepted)),
            "kl": sum(kl_vals) / max(1, len(kl_vals)),
            "approx_kl": sum(approx_kl_vals) / max(1, len(approx_kl_vals)),
            "clipfrac": sum(clipfrac_vals) / max(1, len(clipfrac_vals)),
            "grad_norm": float(grad_norm),
            "valid_samples": len(old_items),
            "attempts": attempts,
            "overlong_penalized": overlong_penalized,
            "overlong_eos_penalized": overlong_eos_penalized,
            "batch_filled": batch_filled,
            "nan_detected": not bool(torch.isfinite(torch.tensor(total_loss)).item()),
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
                f"zero_var_all={rec['zero_var_all']:.2f} zero_var_kept={rec['zero_var_kept']:.2f} "
                f"kl={rec['kl']:.4f} eos={rec['eos_rate']:.2f} trunc={rec['trunc_rate']:.2f} "
                f"dropped={rec['dropped_groups']} attempts={rec['attempts']}",
                flush=True,
            )

    policy.save_pretrained(save_dir)
    tok.save_pretrained(save_dir)
    def _samples(r):
        return int(r.get("valid_samples") or r.get("samples") or 0)

    def _weighted_last_k(rows, key, k):
        tail = rows[-k:]
        total = sum(_samples(r) for r in tail)
        num = sum(float(r.get(key, 0.0)) * _samples(r) for r in tail)
        return (num / total) if total else None

    eos_count_total = sum(round(float(r.get("eos_rate", 0.0)) * _samples(r)) for r in log_rows)
    trunc_count_total = sum(round(float(r.get("trunc_rate", 0.0)) * _samples(r)) for r in log_rows)
    samples_total = sum(_samples(r) for r in log_rows)
    rec = {
        "run": str(save_dir),
        "config": args.config,
        "steps": len(log_rows),
        "first_loss": losses[0] if losses else None,
        "last_loss": losses[-1] if losses else None,
        "reward_mean": sum(rewards) / len(rewards) if rewards else None,
        "zero_var_all_mean": sum(r.get("zero_var_all", 0) for r in log_rows) / max(1, len(log_rows)),
        "zero_var_kept_rate": sum(zero_var) / len(zero_var) if zero_var else None,
        "batch_filled_rate": sum(1 for r in log_rows if r.get("batch_filled")) / max(1, len(log_rows)),
        "overlong_penalized_total": sum(int(r.get("overlong_penalized", 0)) for r in log_rows),
        "overlong_eos_penalized_total": sum(int(r.get("overlong_eos_penalized", 0)) for r in log_rows),
        "nan_detected": any(isinstance(r.get("loss"), float) and r["loss"] != r["loss"] for r in log_rows),
        "dapo_dynamic_sampling": dapo_dynamic_sampling,
        "dapo_overlong_shaping": dapo_overlong_shaping,
        "dapo_token_level": dapo_token_level,
        "last_eos_rate": log_rows[-1].get("eos_rate") if log_rows else None,
        "last_trunc_rate": log_rows[-1].get("trunc_rate") if log_rows else None,
        "eos_count_total": eos_count_total,
        "trunc_count_total": trunc_count_total,
        "samples_total": samples_total,
        "eos_rate_mean": (eos_count_total / samples_total) if samples_total else None,
        "eos_rate_last20": _weighted_last_k(log_rows, "eos_rate", 20),
        "trunc_rate_last20": _weighted_last_k(log_rows, "trunc_rate", 20),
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
