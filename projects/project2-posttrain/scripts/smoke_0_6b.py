"""本地 12G 冒烟：0.6B LoRA / QLoRA / DPO / 1.7B 前向。

只做功能/显存/速度冒烟，不产出实验结论；结果写入 results/smoke/。
"""

from __future__ import annotations

import os

import argparse
import copy
import json
import math
import sys
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.common import read_jsonl  # noqa: E402
from src.dpo_loss import dpo_accuracy, dpo_loss  # noqa: E402

MODEL = os.environ.get("PROJECT2_MODEL_06B", "D:/models/Qwen3-0.6B-Base")
MODEL_17B = os.environ.get("PROJECT2_MODEL_17B", "D:/models/Qwen3-1.7B-Base")
SMOKE_DIR = ROOT / "results" / "smoke"
PROMPT_TEMPLATE = "问题：{q}\n请逐步推理，并在最后一行以 #### 给出最终答案。\n答案："
DATA = Path(os.environ.get("PROJECT2_SMOKE_DATA", "C:/Users/33709/Desktop/大模型后训练实习/projects/sft-peft-lab/data/processed/train.jsonl"))


def peak_gb() -> float:
    return torch.cuda.max_memory_allocated() / 2**30 if torch.cuda.is_available() else 0.0


def load_tokenizer(model_path: str):
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(model_path, trust_remote_code=False)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    return tok


def load_model(model_path: str, qlora: bool = False):
    from transformers import AutoModelForCausalLM, BitsAndBytesConfig

    kwargs = dict(trust_remote_code=False, torch_dtype=torch.bfloat16, device_map={"": 0})
    if qlora:
        kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        kwargs.pop("torch_dtype", None)
    model = AutoModelForCausalLM.from_pretrained(model_path, **kwargs)
    model.config.use_cache = False
    return model


def lora_model(model, r=16, alpha=32):
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

    if getattr(model, "is_loaded_in_4bit", False):
        model = prepare_model_for_kbit_training(model)
    cfg = LoraConfig(
        r=r, lora_alpha=alpha, lora_dropout=0.05, bias="none",
        task_type="CAUSAL_LM", target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )
    model = get_peft_model(model, cfg)
    model.gradient_checkpointing_enable()
    if hasattr(model, "enable_input_require_grads"):
        model.enable_input_require_grads()
    model.print_trainable_parameters()
    return model


def make_sft_batch(tok, prompt, answer, max_len=1024):
    p_ids = tok(prompt, add_special_tokens=False)["input_ids"]
    a_ids = tok(answer, add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
    ids = (p_ids + a_ids)[:max_len]
    labels = [-100] * min(len(p_ids), len(ids)) + ids[len(p_ids):]
    return {"input_ids": torch.tensor([ids]), "labels": torch.tensor([labels])}


def run_lora(qlora: bool, steps: int, out: dict):
    tok = load_tokenizer(MODEL)
    model = lora_model(load_model(MODEL, qlora=qlora))
    rows = read_jsonl(DATA)[: max(steps, 1)]
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-4)
    torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    losses = []
    model.train()
    for i, row in enumerate(rows):
        prompt = row.get("prompt") or PROMPT_TEMPLATE.format(q=row["question"])
        answer = row.get("response") or row.get("answer")
        batch = {k: v.to("cuda") for k, v in make_sft_batch(tok, prompt, answer).items()}
        out_ = model(**batch)
        loss = out_.loss
        loss.backward()
        opt.step()
        opt.zero_grad(set_to_none=True)
        losses.append(float(loss.detach()))
    out.update({
        "mode": "qlora" if qlora else "lora",
        "steps": len(rows),
        "first_loss": losses[0] if losses else None,
        "last_loss": losses[-1] if losses else None,
        "peak_gpu_gb": round(peak_gb(), 2),
        "seconds": round(time.time() - t0, 1),
    })
    del model
    torch.cuda.empty_cache()


def _logprob_resp(model, tok, prompt: str, response: str, max_len=1024):
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    r = tok(response, add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
    ids = (p + r)[:max_len]
    start = min(len(p), len(ids) - 1)
    x = torch.tensor([ids], device="cuda")
    with torch.no_grad() if not model.training else torch.enable_grad():
        logits = model(x).logits[0]
        logp = torch.log_softmax(logits.float(), dim=-1)
        # 预测下一个 token：位置 t 的 logits 对应 ids[t+1]
        vals = [logp[t - 1, ids[t]] for t in range(start + 1, len(ids))]
        return torch.stack(vals).sum() if vals else torch.tensor(0.0, device="cuda")


def run_dpo(steps: int, out: dict, beta: float = 0.1):
    tok = load_tokenizer(MODEL)
    policy = lora_model(load_model(MODEL, qlora=False))
    ref = copy.deepcopy(load_model(MODEL, qlora=False))
    ref.eval()
    for p in ref.parameters():
        p.requires_grad_(False)
    rows = read_jsonl(DATA)[: max(steps, 1)]
    opt = torch.optim.AdamW([p for p in policy.parameters() if p.requires_grad], lr=5e-5)
    torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    losses = []
    policy.train()
    for row in rows:
        prompt = row.get("prompt") or PROMPT_TEMPLATE.format(q=row["question"])
        chosen = row.get("response") or row.get("answer")
        rejected = "答案是 0。\n#### 0"
        pc = _logprob_resp(policy, tok, prompt, chosen)
        pr = _logprob_resp(policy, tok, prompt, rejected)
        rc = _logprob_resp(ref, tok, prompt, chosen)
        rr = _logprob_resp(ref, tok, prompt, rejected)
        loss, c, r = dpo_loss(pc.unsqueeze(0), pr.unsqueeze(0), rc.unsqueeze(0), rr.unsqueeze(0), beta=beta)
        loss.backward()
        opt.step()
        opt.zero_grad(set_to_none=True)
        losses.append(float(loss.detach()))
    out.update({
        "mode": "dpo",
        "steps": len(rows),
        "first_loss": losses[0] if losses else None,
        "last_loss": losses[-1] if losses else None,
        "peak_gpu_gb": round(peak_gb(), 2),
        "seconds": round(time.time() - t0, 1),
        "note": "synthetic rejected; smoke only",
    })
    del policy, ref
    torch.cuda.empty_cache()


def run_forward_17b(out: dict):
    weights = Path(MODEL_17B) / "model.safetensors"
    if not weights.exists() or weights.stat().st_size < 100_000_000:
        out["mode"] = "forward_17b"
        out["status"] = "skipped: weights not ready (model.safetensors missing/incomplete)"
        return
    tok = load_tokenizer(MODEL_17B)
    model = load_model(MODEL_17B, qlora=False)
    x = tok("问题：1+1=?\n答案：", return_tensors="pt").to("cuda")
    torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    with torch.no_grad():
        model(**x)
    out.update({"mode": "forward_17b", "status": "ok", "peak_gpu_gb": round(peak_gb(), 2), "seconds": round(time.time() - t0, 2)})
    del model
    torch.cuda.empty_cache()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="all", choices=["lora", "qlora", "dpo", "forward_17b", "all"])
    ap.add_argument("--steps", type=int, default=10)
    args = ap.parse_args()
    SMOKE_DIR.mkdir(parents=True, exist_ok=True)
    out = {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}
    modes = ["lora", "qlora", "dpo", "forward_17b"] if args.mode == "all" else [args.mode]
    for m in modes:
        print(f"=== smoke {m} ===", flush=True)
        if m == "lora":
            run_lora(False, args.steps, out)
        elif m == "qlora":
            run_lora(True, args.steps, out)
        elif m == "dpo":
            run_dpo(min(args.steps, 20), out)
        elif m == "forward_17b":
            run_forward_17b(out)
        path = SMOKE_DIR / f"smoke_{m}.json"
        path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(out, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
