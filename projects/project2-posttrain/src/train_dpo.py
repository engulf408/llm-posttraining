"""P3/P4：标准 DPO 训练（β=0.1；policy 从 SFT adapter 继续 LoRA，ref 冻结同起点）。"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import torch
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dpo_loss import dpo_accuracy, dpo_loss  # noqa: E402


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def enc_pair(tok, prompt, response, max_len):
    """把 (prompt, response) 编码；prompt 的 label 置 -100，只对 response 算 logprob。"""
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    r = tok(response.strip() + tok.eos_token, add_special_tokens=False)["input_ids"]
    ids = (p + r)[:max_len]
    labels = ([-100] * len(p) + r)[:max_len]
    return ids, labels


def logps_for(model, tok, ids, labels, max_len):
    """返回 response token 的 sum logprob（DPO 的 log pi(y|x)）。"""
    ids = ids[:max_len]; labels = labels[:max_len]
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
    tok = AutoTokenizer.from_pretrained(cfg["model"], trust_remote_code=False)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    policy = AutoModelForCausalLM.from_pretrained(cfg["model"], dtype=dtype, device_map={"": 0},
                                                  trust_remote_code=False)
    ref = AutoModelForCausalLM.from_pretrained(cfg["model"], dtype=dtype, device_map={"": 0},
                                               trust_remote_code=False)
    # policy 从 SFT adapter 继续训练；ref 是同一 SFT 起点的冻结副本
    policy = PeftModel.from_pretrained(policy, cfg["sft_adapter"], is_trainable=True)
    ref = PeftModel.from_pretrained(ref, cfg["sft_adapter"], is_trainable=False)
    policy.gradient_checkpointing_enable()
    policy.enable_input_require_grads()
    ref.eval()
    for p in ref.parameters():
        p.requires_grad_(False)
    save_dir = Path(args.save_dir or cfg["save_dir"])
    save_dir.mkdir(parents=True, exist_ok=True)
    opt = torch.optim.AdamW([p for p in policy.parameters() if p.requires_grad],
                            lr=float(cfg.get("lr", 5e-5)), weight_decay=float(cfg.get("weight_decay", 0.0)))
    bs = int(cfg.get("batch_size", 1)); ga = int(cfg.get("grad_accum", 8))
    max_len = int(cfg.get("max_len", 1024)); beta = float(cfg.get("beta", 0.1))
    epochs = int(cfg.get("epochs", 1)); total = args.max_steps or math.ceil(len(rows) / (bs * ga)) * epochs
    step, micro, t0, losses, accs = 0, 0, time.time(), [], []
    policy.train(); opt.zero_grad(set_to_none=True)
    for epoch in range(epochs):
        for i in range(0, len(rows), bs):
            batch = rows[i:i+bs]
            if len(batch) < bs: continue
            loss_batch = 0.0
            for r in batch:
                ids_w, lab_w = enc_pair(tok, r["prompt"], r["chosen"], max_len)
                ids_l, lab_l = enc_pair(tok, r["prompt"], r["rejected"], max_len)
                # chosen/rejected 的 policy logprob；ref 只前向，不建图
                pc_w = logps_for(policy, tok, ids_w, lab_w, max_len)
                pc_l = logps_for(policy, tok, ids_l, lab_l, max_len)
                with torch.no_grad():
                    rf_w = logps_for(ref, tok, ids_w, lab_w, max_len)
                    rf_l = logps_for(ref, tok, ids_l, lab_l, max_len)
                loss, c, rj = dpo_loss(pc_w[None], pc_l[None], rf_w[None], rf_l[None], beta=beta)
                (loss / (bs * ga)).backward()
                loss_batch += float(loss.detach())
                accs.append(float(dpo_accuracy(c, rj)))
            micro += 1
            losses.append(loss_batch / bs)
            if micro % ga == 0:
                torch.nn.utils.clip_grad_norm_([p for p in policy.parameters() if p.requires_grad], 1.0)
                opt.step(); opt.zero_grad(set_to_none=True); step += 1
                if step % 10 == 0 or step == 1:
                    print(f"step {step}/{total} loss={losses[-1]:.4f} acc={accs[-1]:.3f} elapsed={time.time()-t0:.0f}s", flush=True)
                if args.max_steps and step >= args.max_steps:
                    break
        if args.max_steps and step >= args.max_steps:
            break
    policy.save_pretrained(save_dir)
    tok.save_pretrained(save_dir)
    rec = {"run": str(save_dir), "config": args.config, "steps": step,
           "first_loss": losses[0] if losses else None, "last_loss": losses[-1] if losses else None,
           "avg_last20": sum(losses[-20:]) / max(1, len(losses[-20:])) if losses else None,
           "acc_last20": sum(accs[-20:]) / max(1, len(accs[-20:])) if accs else None,
           "pairs": len(rows), "seconds": round(time.time()-t0, 1),
           "peak_gpu_gb": round(torch.cuda.max_memory_allocated()/2**30, 2)}
    (save_dir / "train_record.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(rec, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
