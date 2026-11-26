"""配置化 SFT 训练脚本：full / lora / dora / adalora / qlora。

用法（先 conda activate qwen）：
  # 用 yaml 配置（推荐）
  python src/train_sft.py --config configs/a1_lora_r16_all.yaml
  # 或用命令行参数
  python src/train_sft.py --method lora --r 16 --targets all --lr 1e-4 --epochs 2
  # 冒烟：50 条数据、20 步
  python src/train_sft.py --method lora --limit 50 --batch-size 2 --grad-accum 2 --epochs 20 --max-steps 20 --save-dir outputs/smoke
"""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import torch
import yaml
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from utils import (  # noqa: E402
    PeakMemory,
    append_jsonl,
    build_prompt,
    read_jsonl,
    set_seed,
    write_json,
)

TARGET_PRESETS = {
    "all": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    "attn": ["q_proj", "k_proj", "v_proj", "o_proj"],
    "qkvo": ["q_proj", "k_proj", "v_proj", "o_proj"],
    "qv": ["q_proj", "v_proj"],
    "mlp": ["gate_proj", "up_proj", "down_proj"],
}

DEFAULTS = {
    "model": "Qwen/Qwen3-0.6B-Base",
    "data_dir": "data/processed",
    "limit": 0,
    "method": "lora",
    "r": 16,
    "alpha": 32,
    "dropout": 0.05,
    "targets": "all",
    "init_r": 32,
    "tinit": 100,
    "tfinal": 0,
    "lr": 1e-4,
    "epochs": 2,
    "batch_size": 4,
    "grad_accum": 8,
    "max_len": 768,
    "max_steps": 0,
    "warmup_ratio": 0.03,
    "weight_decay": 0.01,
    "grad_clip": 1.0,
    "grad_ckpt": True,
    "attn_implementation": "sdpa",
    "seed": 42,
    "log_every": 10,
    "save_dir": "outputs/run",
    "metrics": "results/metrics.jsonl",
    "run_id": None,
}


def build_parser():
    p = argparse.ArgumentParser(description="PEFT SFT 训练（项目 1）")
    p.add_argument("--config", default=None, help="yaml 配置文件；命令行参数优先级更高")
    p.add_argument("--model", default=None)
    p.add_argument("--data-dir", default=None)
    p.add_argument("--limit", type=int, default=None, help="只用前 N 条训练数据（冒烟），0=全部")
    p.add_argument("--method", default=None, choices=["full", "lora", "dora", "adalora", "qlora"])
    p.add_argument("--r", type=int, default=None)
    p.add_argument("--alpha", type=int, default=None)
    p.add_argument("--dropout", type=float, default=None)
    p.add_argument("--targets", default=None, choices=list(TARGET_PRESETS))
    p.add_argument("--init-r", type=int, default=None, help="AdaLoRA 初始 rank")
    p.add_argument("--tinit", type=int, default=None)
    p.add_argument("--tfinal", type=int, default=None, help="AdaLoRA 收敛步数，0=自动")
    p.add_argument("--lr", type=float, default=None)
    p.add_argument("--epochs", type=int, default=None)
    p.add_argument("--batch-size", type=int, default=None)
    p.add_argument("--grad-accum", type=int, default=None)
    p.add_argument("--max-len", type=int, default=None)
    p.add_argument("--max-steps", type=int, default=None, help="最多优化步数，0=按 epochs 跑完")
    p.add_argument("--warmup-ratio", type=float, default=None)
    p.add_argument("--weight-decay", type=float, default=None)
    p.add_argument("--grad-clip", type=float, default=None)
    p.add_argument("--grad-ckpt", action="store_true", default=None)
    p.add_argument("--no-grad-ckpt", dest="grad_ckpt", action="store_false")
    p.add_argument("--attn-implementation", default=None)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--log-every", type=int, default=None)
    p.add_argument("--save-dir", default=None)
    p.add_argument("--metrics", default=None)
    p.add_argument("--run-id", default=None)
    return p


def resolve_args():
    args = build_parser().parse_args()
    cfg = {}
    if args.config:
        with open(args.config, encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
    # ---- 配置校验：拼错的 key 默认会被静默忽略，必须显式报错 ----
    known = set(vars(args).keys()) - {"config"}
    unknown = [k for k in cfg if str(k).replace("-", "_") not in known]
    if unknown:
        raise SystemExit(
            f"配置文件里有未知字段（拼写错误？）: {unknown}\n可用字段: {sorted(known)}"
        )
    # 科学计数法坑：YAML 1.1 里 1e-4 会被解析成字符串，1.0e-4 才是 float
    numeric_fields = {"lr", "dropout", "warmup_ratio", "weight_decay", "grad_clip",
                      "init_r", "tinit", "tfinal", "max_steps"}
    for k, v in cfg.items():
        if str(k).replace("-", "_") in numeric_fields and isinstance(v, str):
            raise SystemExit(
                f"字段 {k} 被 YAML 解析成了字符串 {v!r}；科学计数法请写成 1.0e-4（带小数点）"
            )
    provided = {k for k, v in vars(args).items() if v is not None}
    for k, v in cfg.items():
        k = k.replace("-", "_")
        if k not in provided:
            setattr(args, k, v)
            provided.add(k)
    for k, v in DEFAULTS.items():
        if k not in provided:
            setattr(args, k, v)
    # 方法相关的默认值
    if "lr" not in provided:
        args.lr = 2e-5 if args.method == "full" else 1e-4
    for k in ("data_dir", "save_dir", "metrics"):
        v = Path(getattr(args, k))
        setattr(args, k, v if v.is_absolute() else ROOT / v)
    if args.run_id is None:
        args.run_id = f"{args.method}_r{args.r}_{args.targets}_lr{args.lr:g}_seed{args.seed}"
    return args


class SFTDataset(Dataset):
    """response-only loss mask：prompt 部分 label=-100，只在答案上算 loss。"""

    def __init__(self, rows, tokenizer, max_len):
        self.samples = []
        for r in rows:
            prompt = build_prompt(r["question"])
            resp = r["answer"].strip() + tokenizer.eos_token
            p_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
            r_ids = tokenizer(resp, add_special_tokens=False)["input_ids"]
            if len(r_ids) < 2:
                continue
            ids = (p_ids + r_ids)[:max_len]
            labels = ([-100] * len(p_ids) + r_ids)[:max_len]
            self.samples.append({"input_ids": ids, "labels": labels})

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, i):
        return self.samples[i]


def make_collate(pad_id):
    def collate(batch):
        max_len = max(len(x["input_ids"]) for x in batch)
        input_ids, labels, attn = [], [], []
        for x in batch:
            pad = max_len - len(x["input_ids"])
            input_ids.append(x["input_ids"] + [pad_id] * pad)
            labels.append(x["labels"] + [-100] * pad)
            attn.append([1] * len(x["input_ids"]) + [0] * pad)
        return {
            "input_ids": torch.tensor(input_ids, dtype=torch.long),
            "labels": torch.tensor(labels, dtype=torch.long),
            "attention_mask": torch.tensor(attn, dtype=torch.long),
        }

    return collate


def load_tokenizer(model_path):
    tok = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    return tok


def build_model(args, tokenizer, total_steps):
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    if args.method == "qlora":
        from transformers import BitsAndBytesConfig

        bnb = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        model = AutoModelForCausalLM.from_pretrained(
            args.model, quantization_config=bnb, device_map={"": 0}, trust_remote_code=True
        )
        from peft import prepare_model_for_kbit_training

        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=args.grad_ckpt)
    else:
        model = AutoModelForCausalLM.from_pretrained(
            args.model,
            torch_dtype=dtype,
            attn_implementation=args.attn_implementation,
            trust_remote_code=True,
        ).to("cuda")
        if args.grad_ckpt:
            model.gradient_checkpointing_enable()

    if args.method != "full":
        from peft import AdaLoraConfig, LoraConfig, get_peft_model

        if args.method in ("lora", "dora", "qlora"):
            lcfg = LoraConfig(
                r=args.r,
                lora_alpha=args.alpha,
                lora_dropout=args.dropout,
                bias="none",
                target_modules=TARGET_PRESETS[args.targets],
                task_type="CAUSAL_LM",
                use_dora=(args.method == "dora"),
            )
        else:  # adalora
            # ⚠️ peft 的 tfinal 语义：保留最后 tfinal 步固定为 target_r（final fine-tuning），
            # 不是"绝对停止步"。裁剪窗口 = [tinit, total_step - tfinal]。
            # 旧代码把 tfinal 当绝对步（total_steps-50），会让窗口为空、根本不剪枝，等于 rank=init_r 的 LoRA。
            tinit = int(args.tinit)
            tfinal = int(args.tfinal) if args.tfinal and args.tfinal > 0 else 50
            if tinit >= total_steps - tfinal:
                raise SystemExit(
                    f"AdaLoRA 配置不合法：需要 tinit({tinit}) < total_step({total_steps}) - tfinal({tfinal})。\n"
                    "请减小 tinit/tfinal，或增加总步数（epochs 或 max_steps）。"
                )
            lcfg = AdaLoraConfig(
                init_r=args.init_r,
                target_r=args.r,
                tinit=tinit,
                tfinal=tfinal,
                deltaT=10,
                lora_alpha=args.alpha,
                lora_dropout=args.dropout,
                bias="none",
                target_modules=TARGET_PRESETS[args.targets],
                task_type="CAUSAL_LM",
                total_step=total_steps,
                orth_reg_weight=0.5,
            )
        model = get_peft_model(model, lcfg)
        if args.grad_ckpt and hasattr(model, "enable_input_require_grads"):
            model.enable_input_require_grads()
    model.train()
    return model


def main():
    args = resolve_args()
    if not torch.cuda.is_available():
        raise SystemExit("没有检测到 CUDA，请在 qwen 环境且 GPU 可用时运行。")
    set_seed(args.seed)

    tok = load_tokenizer(args.model)
    rows = read_jsonl(Path(args.data_dir) / "train.jsonl")
    if args.limit:
        rows = rows[: args.limit]
    ds = SFTDataset(rows, tok, args.max_len)
    if len(ds) == 0:
        raise SystemExit("训练集为空，检查 data/processed/train.jsonl 与 max_len。")
    loader = DataLoader(
        ds,
        batch_size=args.batch_size,
        shuffle=True,
        collate_fn=make_collate(tok.pad_token_id),
        pin_memory=True,
        drop_last=False,
    )

    steps_per_epoch = math.ceil(len(loader) / args.grad_accum)
    if args.max_steps:
        total_steps = args.max_steps
        epochs_run = math.ceil(args.max_steps / steps_per_epoch)
    else:
        # 实际优化步数 = floor(micro-batch 总数 / grad_accum)（micro 计数跨 epoch 连续，余数会累积）
        total_steps = max(1, (len(loader) * args.epochs) // args.grad_accum)
        epochs_run = args.epochs

    model = build_model(args, tok, total_steps)
    params = [p for p in model.parameters() if p.requires_grad]
    n_trainable = sum(p.numel() for p in params)
    n_total = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(params, lr=args.lr, weight_decay=args.weight_decay, betas=(0.9, 0.95))
    warmup = max(1, int(total_steps * args.warmup_ratio))

    def lr_lambda(step):
        if step < warmup:
            return step / max(1, warmup)
        prog = (step - warmup) / max(1, total_steps - warmup)
        return 0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * prog))

    sched = torch.optim.lr_scheduler.LambdaLR(opt, lr_lambda)

    print(
        f"[run] id={args.run_id} method={args.method} r={args.r} targets={args.targets} "
        f"lr={args.lr:g} steps={total_steps} train_examples={len(ds)}"
    )
    print(
        f"[model] trainable={n_trainable/1e6:.3f}M / total={n_total/1e6:.3f}M "
        f"({n_trainable/max(1,n_total):.3%})"
    )

    mem = PeakMemory()
    mem.__enter__()
    t0 = time.time()
    last_log = t0
    tokens = 0
    step = 0
    micro = 0
    loss_sum = 0.0
    loss_cnt = 0
    final_loss = float("nan")
    stop = False

    for epoch in range(epochs_run):
        for batch in loader:
            batch = {k: v.to("cuda", non_blocking=True) for k, v in batch.items()}
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
                out = model(**batch, use_cache=False)
                loss = out.loss / args.grad_accum
            loss.backward()
            micro += 1
            tokens += int(batch["attention_mask"].sum())
            loss_sum += out.loss.item()
            loss_cnt += 1
            if micro % args.grad_accum == 0:
                torch.nn.utils.clip_grad_norm_(params, args.grad_clip)
                opt.step()
                sched.step()
                # ⚠️ peft 的 AdaLoRA 不会自动剪枝：必须在 backward 后、zero_grad 前手动调度！
                # update_and_allocate 内部用 p.grad 更新重要性分数，再按 tinit/tfinal/deltaT 裁剪。
                if args.method == "adalora":
                    model.base_model.update_and_allocate(step)
                opt.zero_grad(set_to_none=True)
                step += 1
                final_loss = loss_sum / max(1, loss_cnt)
                if step % args.log_every == 0 or step == 1:
                    if args.method == "adalora":
                        rp = getattr(model.peft_config["default"], "rank_pattern", {}) or {}
                        kept = int(sum(sum(v) for v in rp.values())) if rp else -1
                        print(f"[adalora] kept-rank sum={kept} (init {args.init_r}×{len(rp) or '?'} modules)")
                    now = time.time()
                    dt = max(1e-6, now - last_log)
                    print(
                        f"step {step}/{total_steps} loss {final_loss:.4f} "
                        f"lr {sched.get_last_lr()[0]:.2e} "
                        f"tok/s {tokens/dt:.0f} "
                        f"peak {torch.cuda.max_memory_allocated()/2**30:.2f}GB"
                    )
                    last_log = now
                    tokens = 0
                    loss_sum = 0.0
                    loss_cnt = 0
                if args.max_steps and step >= args.max_steps:
                    stop = True
                    break
        if stop:
            break

    train_seconds = time.time() - t0
    mem.__exit__()

    # AdaLoRA 剪枝效果校验：最终保留 rank 预算（期望接近 target_r × 模块数）
    adalora_stats = {}
    if args.method == "adalora":
        rp = getattr(model.peft_config["default"], "rank_pattern", {}) or {}
        n_mod = len(rp)
        kept = int(sum(sum(v) for v in rp.values())) if rp else 0
        avg = kept / n_mod if n_mod else 0.0
        adalora_stats = {
            "final_kept_rank_sum": kept,
            "final_modules": n_mod,
            "final_avg_rank": round(avg, 3),
            "target_avg_rank": args.r,
            "init_avg_rank": args.init_r,
        }
        print(f"[adalora] final avg rank={avg:.1f} (target {args.r}, init {args.init_r}, modules {n_mod})")
        if n_mod and avg > args.r * 1.5:
            print("[warn] 最终平均 rank 明显高于 target：可能没有剪枝（检查 update_and_allocate 调用与 tinit/tfinal 窗口）")

    # 保存
    save_dir = Path(args.save_dir)
    save_dir.mkdir(parents=True, exist_ok=True)
    if args.method == "full":
        model.save_pretrained(save_dir)
        tok.save_pretrained(save_dir)
    else:
        model.save_pretrained(save_dir)
    run_cfg = {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(args).items()}
    write_json(save_dir / "run_config.json", run_cfg)

    record = {
        "run_id": args.run_id,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "method": args.method,
        "model": args.model,
        "r": args.r,
        "alpha": args.alpha,
        "targets": args.targets,
        "lr": args.lr,
        "epochs": epochs_run,
        "batch_size": args.batch_size,
        "grad_accum": args.grad_accum,
        "max_len": args.max_len,
        "seed": args.seed,
        "limit": args.limit,
        "train_examples": len(ds),
        "total_steps": total_steps,
        "trainable_params": n_trainable,
        "total_params": n_total,
        "trainable_ratio": n_trainable / max(1, n_total),
        "final_loss": final_loss,
        "train_seconds": round(train_seconds, 1),
        "peak_mem_gb": round(mem.peak_gb, 2),
        "save_dir": str(save_dir),
    }
    if adalora_stats:
        record.update(adalora_stats)
    append_jsonl(args.metrics, record)
    print("\n[done]", json.dumps(record, ensure_ascii=False))
    print(f"模型/适配器已保存到: {save_dir}")


if __name__ == "__main__":
    main()
