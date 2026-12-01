"""项目 2.0 P1 SFT 训练（LoRA / QLoRA / DoRA；response-only loss）。

数据 schema（processed JSONL）：
    {"prompt": "...", "response": "...", "answer": "...", "group": "A", ...}

训练目标：
- prompt token 的 label 设为 -100，不计算 loss；
- response token + EOS 计算 next-token cross entropy；
- 因此模型只学习“如何回答”，不学习复述题目。

用法：
  python src/train_sft.py --config configs/server/phase_a/a1_lora_r16.yaml
  python src/train_sft.py --config ... --max-steps 10 --limit 32 --save-dir outputs/smoke

注意：
- 这里不涉及 RL/DPO；该脚本只做 SFT/PEFT；
- `init_adapter` 用于 BC（从 SFT adapter 继续训练）；
- 所有路径由 YAML 配置给出；服务器配置使用 /workspace，本地调试用 configs/local。
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import torch
import yaml
from torch.utils.data import DataLoader, Dataset

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def read_jsonl(path):
    """读取 JSONL；空行跳过，返回 list[dict]。"""
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def set_seed(seed=42):
    """固定 Python / NumPy / PyTorch / CUDA 的随机种子。

    注意：只能减小随机性，不能保证不同 GPU/驱动下完全 bitwise 一致。
    """
    import random

    import numpy as np

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


class SFTDataset(Dataset):
    """把 prompt/response 编码成固定长度以内的 input_ids + labels。

    labels 的关键约定：
    - prompt 部分 = -100（PyTorch CrossEntropy 会忽略）；
    - response 部分 = 原始 token id；
    - 截断统一从右侧截断，避免超过 max_len。
    """

    def __init__(self, rows, tokenizer, max_len):
        self.items = []
        for r in rows:
            prompt = r.get("prompt") or r.get("question") or ""
            resp = r.get("response") or r.get("answer") or ""
            if not prompt or not resp:
                # 缺字段的样本直接跳过，避免把空 prompt 喂进模型
                continue
            p_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
            r_ids = tokenizer(resp.strip() + tokenizer.eos_token, add_special_tokens=False)["input_ids"]
            if len(r_ids) < 2:
                # 至少需要 response + EOS 两个 token
                continue
            ids = (p_ids + r_ids)[:max_len]
            labels = ([-100] * len(p_ids) + r_ids)[:max_len]
            self.items.append({"input_ids": ids, "labels": labels})

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        return self.items[i]


def make_collate(pad_id):
    """构造 batch：左侧不 padding（这里统一右侧 padding）。

    input_ids: [B, T]
    labels:    [B, T]，padding 位置为 -100
    attention_mask: [B, T]，padding 位置为 0
    """

    def collate(batch):
        m = max(len(x["input_ids"]) for x in batch)
        ids, labels, attn = [], [], []
        for x in batch:
            pad = m - len(x["input_ids"])
            ids.append(x["input_ids"] + [pad_id] * pad)
            labels.append(x["labels"] + [-100] * pad)
            attn.append([1] * len(x["input_ids"]) + [0] * pad)
        return {"input_ids": torch.tensor(ids), "labels": torch.tensor(labels),
                "attention_mask": torch.tensor(attn)}
    return collate


def build_model(cfg):
    """按配置构建 tokenizer + 模型（LoRA/QLoRA/DoRA/全参或 init_adapter）。

    关键分支：
    - qlora：4bit 量化 base + prepare_model_for_kbit_training；
    - init_adapter：从已有 PEFT adapter 继续训练（BC 用）；
    - lora/dora：在 all-linear 的 7 个投影层上注入 adapter；
    - 其余：全参 SFT。
    """
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(cfg["model"], trust_remote_code=False)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16

    if cfg.get("method") == "qlora":
        # 4bit NF4 量化；计算 dtype 用 bf16，double quant 降低量化开销
        from transformers import BitsAndBytesConfig

        bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                 bnb_4bit_use_double_quant=True,
                                 bnb_4bit_compute_dtype=torch.bfloat16)
        model = AutoModelForCausalLM.from_pretrained(cfg["model"], quantization_config=bnb,
                                                     device_map={"": 0}, trust_remote_code=False)
        from peft import prepare_model_for_kbit_training

        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=cfg.get("grad_ckpt", True))
    else:
        model = AutoModelForCausalLM.from_pretrained(cfg["model"], torch_dtype=dtype,
                                                     device_map={"": 0}, trust_remote_code=False)

    if cfg.get("grad_ckpt", True):
        # 用时间换显存；gradient checkpointing 需要输入 requires_grad
        model.gradient_checkpointing_enable()

    if cfg.get("init_adapter"):
        # BC：从已有 SFT adapter 继续训练，而不是新建 adapter
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, cfg["init_adapter"], is_trainable=True)
        model.enable_input_require_grads()
        return tok, model

    if cfg.get("method") in ("lora", "qlora", "dora"):
        # 默认覆盖 attention + MLP 的 7 个线性层；DoRA 与 LoRA 共用同一入口
        from peft import LoraConfig, get_peft_model

        targets = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
        lc = LoraConfig(r=int(cfg.get("r", 16)), lora_alpha=int(cfg.get("alpha", 32)),
                        lora_dropout=float(cfg.get("dropout", 0.05)), bias="none",
                        task_type="CAUSAL_LM", target_modules=targets,
                        use_dora=cfg.get("method") == "dora")
        model = get_peft_model(model, lc)
        model.enable_input_require_grads()

    return tok, model


def main():
    """训练入口：读配置 → 建模型/数据 → 训练 → 保存 adapter → 写 metrics。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--max-steps", type=int, default=0, help="0=按 epochs 跑完")
    ap.add_argument("--limit", type=int, default=0, help="只取前 N 条，调试用")
    ap.add_argument("--save-dir", default=None, help="覆盖配置中的输出目录")
    ap.add_argument("--metrics", default=None, help="覆盖 metrics JSONL 路径")
    args = ap.parse_args()

    # 1) 配置与路径
    cfg = yaml.safe_load(open(args.config, encoding="utf-8"))
    cfg["_config"] = args.config
    save_dir = Path(args.save_dir or cfg.get("save_dir", "outputs/run"))
    metrics = Path(args.metrics or cfg.get("metrics", "results/metrics.jsonl"))
    save_dir.mkdir(parents=True, exist_ok=True)
    metrics.parent.mkdir(parents=True, exist_ok=True)

    # 2) 模型与数据
    set_seed(int(cfg.get("seed", 42)))
    tok, model = build_model(cfg)
    rows = read_jsonl(cfg["data"])
    if args.limit:
        rows = rows[: args.limit]
    ds = SFTDataset(rows, tok, int(cfg.get("max_len", 1024)))
    dl = DataLoader(ds, batch_size=int(cfg.get("batch_size", 4)), shuffle=True,
                    collate_fn=make_collate(tok.pad_token_id))

    # 3) 训练步数 / warmup / 优化器
    grad_accum = int(cfg.get("grad_accum", 8))
    epochs = int(cfg.get("epochs", 2))
    steps_per_epoch = max(1, math.ceil(len(ds) / (int(cfg.get("batch_size", 4)) * grad_accum)))
    total_steps = args.max_steps or steps_per_epoch * epochs
    warmup = int(total_steps * float(cfg.get("warmup_ratio", 0.03)))
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],
                            lr=float(cfg.get("lr", 1e-4)), weight_decay=float(cfg.get("weight_decay", 0.0)))

    def lr_lambda(step):
        # 线性 warmup + cosine decay；返回的是 lr 的倍率
        if step < warmup:
            return step / max(1, warmup)
        prog = (step - warmup) / max(1, total_steps - warmup)
        return 0.5 * (1 + math.cos(math.pi * prog))

    sched = torch.optim.lr_scheduler.LambdaLR(opt, lr_lambda)

    # 4) 训练循环
    model.train()
    torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    step, micro, losses = 0, 0, []
    for epoch in range(epochs):
        for batch in dl:
            batch = {k: v.to("cuda") for k, v in batch.items()}
            out = model(**batch)
            # loss 除以 grad_accum：多个 micro-batch 累积后等价于大 batch
            loss = out.loss / grad_accum
            loss.backward()
            micro += 1
            losses.append(float(out.loss.detach()))
            if micro % grad_accum == 0:
                # 梯度裁剪后更新；注意这里只对 requires_grad 的参数裁剪（LoRA 友好）
                torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad],
                                               float(cfg.get("grad_clip", 1.0)))
                opt.step()
                sched.step()
                opt.zero_grad(set_to_none=True)
                step += 1
                if step % 10 == 0 or step == 1:
                    print(f"step {step}/{total_steps} loss={losses[-1]:.4f} "
                          f"lr={sched.get_last_lr()[0]:.2e} elapsed={time.time()-t0:.1f}s", flush=True)
                if (args.max_steps and step >= args.max_steps) or (not args.max_steps and step >= total_steps):
                    break
        if (args.max_steps and step >= args.max_steps) or (not args.max_steps and step >= total_steps):
            break

    # 5) 保存与记录（metrics JSONL 追加；train_record.json 单次运行快照）
    peak = torch.cuda.max_memory_allocated() / 2**30
    model.save_pretrained(save_dir)
    tok.save_pretrained(save_dir)
    rec = {"run": str(save_dir), "config": args.config, "steps": step,
           "first_loss": losses[0] if losses else None, "last_loss": losses[-1] if losses else None,
           "avg_last20": sum(losses[-20:]) / max(1, len(losses[-20:])) if losses else None,
           "peak_gpu_gb": round(peak, 2), "seconds": round(time.time() - t0, 1),
           "rows": len(ds), "max_len": cfg.get("max_len"), "seed": cfg.get("seed", 42)}
    with open(metrics, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    (save_dir / "train_record.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(rec, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
