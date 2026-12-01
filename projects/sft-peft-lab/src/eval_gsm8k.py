"""GSM8K 评测：greedy 生成 + 答案抽取 + 准确率 / 格式错误率 / 平均长度。

用法（先 conda activate qwen）：
  # 评测基座（A0）
  python src/eval_gsm8k.py --model D:\\models\\Qwen3-0.6B-Base --limit 200 --tag base
  # 评测 SFT 适配器
  python src/eval_gsm8k.py --model D:\\models\\Qwen3-0.6B-Base --adapter outputs/a1_lora_r16_all --tag a1
  # 单条调试
  python src/eval_gsm8k.py --model ... --limit 5 --save-preds
"""

import argparse
import json
import sys
import time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from utils import (  # noqa: E402
    PeakMemory,
    build_prompt,
    extract_gold,
    extract_pred,
    has_answer_format,
    is_correct,
    read_jsonl,
    write_json,
)

DEFAULTS = {
    "data": "data/processed/test.jsonl",
    "limit": 0,
    "batch_size": 16,
    "max_new_tokens": 512,
    "max_prompt_len": 1024,
    "out": "results/eval.json",
}


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, help="基座 HF id 或本地路径")
    p.add_argument("--adapter", default=None, help="LoRA/DoRA 适配器目录（不填=评测基座）")
    p.add_argument("--data", default=str(ROOT / DEFAULTS["data"]))
    p.add_argument("--limit", type=int, default=DEFAULTS["limit"], help="只评测前 N 条，0=全部 1319 条")
    p.add_argument("--batch-size", type=int, default=DEFAULTS["batch_size"])
    p.add_argument("--max-new-tokens", type=int, default=DEFAULTS["max_new_tokens"])
    p.add_argument("--max-prompt-len", type=int, default=DEFAULTS["max_prompt_len"])
    p.add_argument("--tag", default="", help="结果文件名后缀，如 base / a1_lora")
    p.add_argument("--out", default=None, help="结果 json 路径，默认 results/eval_<tag>.json")
    p.add_argument("--merge", action="store_true", help="把适配器 merge 进基座再评测（测推理速度）")
    p.add_argument("--save-preds", action="store_true", help="额外保存逐条预测 jsonl")
    return p.parse_args()


def main():
    args = parse_args()
    if not torch.cuda.is_available():
        raise SystemExit("没有检测到 CUDA。")
    data_path = Path(args.data) if Path(args.data).is_absolute() else ROOT / args.data
    # 数据：GSM8K test；limit 只用于本地调试
    rows = read_jsonl(data_path)
    if args.limit:
        rows = rows[: args.limit]
    out_path = args.out or f"results/eval_{args.tag or 'base'}.json"
    out_path = Path(out_path) if Path(out_path).is_absolute() else ROOT / out_path

    # left padding：批量 generate 时新增 token 从右侧续写
    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "left"

    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        torch_dtype=torch.bfloat16,
        attn_implementation="sdpa",
        trust_remote_code=True,
    ).to("cuda")
    if args.adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, args.adapter)
        if args.merge:
            try:
                model = model.merge_and_unload()
                model = model.to(torch.bfloat16)  # DoRA merge 后权重可能变 float32，和 bf16 输入不匹配
                print("[info] 适配器已 merge 进基座")
            except Exception as e:  # DoRA/AdaLoRA 的 merge 支持随 peft 版本变化
                print(f"[warn] merge 失败，继续用 adapter 推理: {e}")
    model.eval()

    mem = PeakMemory()
    mem.__enter__()
    t0 = time.time()
    n_correct = n_fmt_err = 0
    lens = []
    preds = []
    for i in range(0, len(rows), args.batch_size):
        batch = rows[i : i + args.batch_size]
        prompts = [build_prompt(r["question"]) for r in batch]
        enc = tok(
            prompts, return_tensors="pt", padding=True, truncation=True, max_length=args.max_prompt_len
        ).to("cuda")
        with torch.no_grad():
            out = model.generate(
                **enc,
                max_new_tokens=args.max_new_tokens,
                do_sample=False,
                pad_token_id=tok.pad_token_id,
                eos_token_id=tok.eos_token_id,
            )
        gen = out[:, enc["input_ids"].shape[1] :]
        texts = tok.batch_decode(gen, skip_special_tokens=True)
        for j, (r, text) in enumerate(zip(batch, texts)):
            pred = extract_pred(text)
            gold = extract_gold(r["answer"])
            ok = is_correct(pred, gold)
            fmt_ok = has_answer_format(text)
            n_correct += int(ok)
            n_fmt_err += int(not fmt_ok)
            lens.append(int((gen[j] != tok.pad_token_id).sum().item()))
            preds.append(
                {
                    "id": r["id"],
                    "pred": pred,
                    "gold": gold,
                    "correct": ok,
                    "format_ok": fmt_ok,
                    "output": text,
                }
            )
        print(f"[{min(i + args.batch_size, len(rows))}/{len(rows)}] acc={n_correct/max(1,len(lens)):.4f}")

    elapsed = time.time() - t0
    mem.__exit__()
    n = len(rows)
    result = {
        "tag": args.tag,
        "model": args.model,
        "adapter": args.adapter,
        "merged": bool(args.merge),
        "data": str(data_path),
        "n": n,
        "accuracy": n_correct / max(1, n),
        "format_error_rate": n_fmt_err / max(1, n),
        "avg_output_tokens": sum(lens) / max(1, len(lens)),
        "elapsed_seconds": round(elapsed, 1),
        "peak_mem_gb": round(mem.peak_gb, 2),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    write_json(out_path, result)
    if args.save_preds:
        pred_path = out_path.with_suffix(".preds.jsonl")
        with open(pred_path, "w", encoding="utf-8") as f:
            for p in preds:
                f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print("\n[result]", json.dumps(result, ensure_ascii=False, indent=2))
    print(f"结果已写入: {out_path}")


if __name__ == "__main__":
    main()
