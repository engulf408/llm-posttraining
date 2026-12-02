"""P3/P4：DPO 训练（policy 从 SFT adapter 继续，ref 冻结同起点）。

本轮 RL 修复点：
- 保留 EOS 的截断（复用 rl_utils），避免长 response 丢 EOS；
- 可选 SFT replay，降低偏好优化对 SFT 推理分布的破坏；
- 可选 dev 早停 + checkpoint 保存，便于定位“训练 acc 上升、benchmark 下降”；
- 记录 DPO margin/acc、replay loss、dev pass@1。
"""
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
from dpo_loss import dpo_accuracy, dpo_loss  # noqa: E402
from rl_utils import evaluate_pass1, tokenize_prompt_response  # noqa: E402


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def logps_for(model, ids, labels, max_len):
    """返回 response token 的 sum logprob（DPO 的 log pi(y|x)）。"""
    ids = ids[:max_len]
    labels = labels[:max_len]
    x = torch.tensor([ids], device="cuda")
    y = torch.tensor([labels], device="cuda")
    out = model(input_ids=x, attention_mask=torch.ones_like(x))
    logits = out.logits[0, :-1]
    target = y[0, 1:]
    mask = target != -100
    if mask.sum() == 0:
        return torch.tensor(0.0, device="cuda")
    logp = torch.log_softmax(logits[mask], dim=-1)
    return logp.gather(1, target[mask, None]).squeeze(1).sum()


def sft_replay_loss(model, tok, row, max_len):
    """在 A 组 SFT 数据上做 CE replay；不改 SFT 数据/训练代码。"""
    item = tokenize_prompt_response(tok, row.get("prompt", ""), row.get("response", ""), max_len)
    if item is None:
        return None
    x = torch.tensor([item["input_ids"]], device="cuda")
    y = torch.tensor([item["labels"]], device="cuda")
    out = model(input_ids=x, attention_mask=torch.ones_like(x), labels=y)
    return out.loss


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

    rows = read_jsonl(cfg["pairs"])
    if args.limit:
        rows = rows[: args.limit]
    replay_rows = read_jsonl(cfg["sft_replay_data"]) if cfg.get("sft_replay_data") else []
    dev_rows = read_jsonl(cfg["dev_data"]) if cfg.get("dev_data") else []
    random.seed(int(cfg.get("seed", 42)))
    torch.manual_seed(int(cfg.get("seed", 42)))

    tok = AutoTokenizer.from_pretrained(cfg["model"], trust_remote_code=False)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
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
        lr=float(cfg.get("lr", 5e-6)),
        weight_decay=float(cfg.get("weight_decay", 0.0)),
    )
    bs = int(cfg.get("batch_size", 1))
    ga = int(cfg.get("grad_accum", 8))
    max_len = int(cfg.get("max_len", 1024))
    beta = float(cfg.get("beta", 0.3))
    epochs = int(cfg.get("epochs", 1))
    total = (
        args.max_steps
        or int(cfg.get("max_steps", 0))
        or math.ceil(len(rows) / (bs * ga)) * epochs
    )
    replay_ratio = float(cfg.get("sft_replay_ratio", 0.0))
    replay_bs = int(cfg.get("sft_replay_batch", 1))
    save_every = int(cfg.get("save_every", 0))
    dev_every = int(cfg.get("dev_every", 0))
    patience = int(cfg.get("early_stop_patience", 0))
    best_acc = -1.0
    best_step = None
    best_dir = save_dir / "best"
    bad_evals = 0

    step, micro, t0 = 0, 0, time.time()
    losses, accs, replay_losses, margins = [], [], [], []
    policy.train()
    opt.zero_grad(set_to_none=True)
    stop = False

    for epoch in range(epochs):
        order = list(rows)
        random.shuffle(order)
        for i in range(0, len(order), bs):
            batch = order[i : i + bs]
            if len(batch) < bs:
                continue
            loss_batch = 0.0
            for r in batch:
                w = tokenize_prompt_response(tok, r["prompt"], r["chosen"], max_len)
                l = tokenize_prompt_response(tok, r["prompt"], r["rejected"], max_len)
                if w is None or l is None:
                    continue
                pc_w = logps_for(policy, w["input_ids"], w["labels"], max_len)
                pc_l = logps_for(policy, l["input_ids"], l["labels"], max_len)
                with torch.no_grad():
                    rf_w = logps_for(ref, w["input_ids"], w["labels"], max_len)
                    rf_l = logps_for(ref, l["input_ids"], l["labels"], max_len)
                loss, c, rj = dpo_loss(pc_w[None], pc_l[None], rf_w[None], rf_l[None], beta=beta)
                (loss / (bs * ga)).backward()
                loss_batch += float(loss.detach())
                accs.append(float(dpo_accuracy(c, rj)))
                margins.append(float((c - rj).mean()))

            # SFT replay：只在有 A 数据时执行
            if replay_rows and replay_ratio > 0:
                replay_loss = torch.tensor(0.0, device="cuda")
                n_replay = 0
                for _ in range(replay_bs):
                    rr = random.choice(replay_rows)
                    rl = sft_replay_loss(policy, tok, rr, max_len)
                    if rl is not None:
                        replay_loss = replay_loss + rl
                        n_replay += 1
                if n_replay:
                    replay_loss = replay_loss / n_replay
                    (replay_loss * replay_ratio / (bs * ga)).backward()
                    replay_losses.append(float(replay_loss.detach()))

            micro += 1
            losses.append(loss_batch / bs)
            if micro % ga == 0:
                grad_norm = torch.nn.utils.clip_grad_norm_(
                    [p for p in policy.parameters() if p.requires_grad], 1.0
                )
                opt.step()
                opt.zero_grad(set_to_none=True)
                step += 1
                rec = {
                    "step": step,
                    "loss": losses[-1],
                    "acc": accs[-1] if accs else None,
                    "margin": margins[-1] if margins else None,
                    "replay_loss": replay_losses[-1] if replay_losses else None,
                    "grad_norm": float(grad_norm),
                    "elapsed": round(time.time() - t0, 1),
                }
                if step % 10 == 0 or step == 1:
                    print(json.dumps(rec, ensure_ascii=False), flush=True)
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")

                if save_every and step % save_every == 0:
                    ckpt = save_dir / f"checkpoint-{step}"
                    policy.save_pretrained(ckpt)
                    tok.save_pretrained(ckpt)

                if dev_rows and dev_every and step % dev_every == 0:
                    dev = evaluate_pass1(
                        policy,
                        tok,
                        dev_rows,
                        max_new_tokens=int(cfg.get("dev_max_new_tokens", 256)),
                        max_prompt_len=int(cfg.get("dev_max_prompt_len", 1024)),
                    )
                    rec["dev"] = dev
                    print(json.dumps({"step": step, "dev": dev}, ensure_ascii=False), flush=True)
                    with open(log_path, "a", encoding="utf-8") as f:
                        f.write(json.dumps({"step": step, "dev": dev}, ensure_ascii=False) + "\n")
                    if patience > 0:
                        if dev["pass@1"] > best_acc:
                            best_acc = dev["pass@1"]
                            best_step = step
                            bad_evals = 0
                            policy.save_pretrained(best_dir)
                            tok.save_pretrained(best_dir)
                        else:
                            bad_evals += 1
                            if bad_evals >= patience:
                                stop = True
                if stop or (args.max_steps and step >= args.max_steps) or step >= total:
                    break
            if stop or (args.max_steps and step >= args.max_steps) or step >= total:
                break
        if stop or (args.max_steps and step >= args.max_steps) or step >= total:
            break

    policy.save_pretrained(save_dir)
    tok.save_pretrained(save_dir)
    rec = {
        "run": str(save_dir),
        "config": args.config,
        "steps": step,
        "first_loss": losses[0] if losses else None,
        "last_loss": losses[-1] if losses else None,
        "avg_last20": sum(losses[-20:]) / max(1, len(losses[-20:])) if losses else None,
        "acc_last20": sum(accs[-20:]) / max(1, len(accs[-20:])) if accs else None,
        "margin_last20": sum(margins[-20:]) / max(1, len(margins[-20:])) if margins else None,
        "replay_last20": sum(replay_losses[-20:]) / max(1, len(replay_losses[-20:])) if replay_losses else None,
        "pairs": len(rows),
        "sft_replay_rows": len(replay_rows),
        "dev_rows": len(dev_rows),
        "best_dev_acc": best_acc if best_acc >= 0 else None,
        "best_step": best_step,
        "best_path": str(best_dir) if best_step is not None else None,
        "nan_detected": any(isinstance(x, float) and x != x for x in (losses + accs + margins)),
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
