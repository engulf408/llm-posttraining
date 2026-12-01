"""GRPO 静态难度过滤（N1）：只保留 SFT pass rate 在 band 内的 prompt。

设计依据：GRPO 的 zero-var 过高（0.6B 0.522）说明大量 prompt 整组全对/全错；
先做 N1 静态筛选，再训练，比无脑增加 step 更有效。

用法：
  python scripts/build_grpo_band.py --model ... --adapter ... \
      --data data/processed/B.jsonl --out data/processed/B_band.jsonl \
      --n1 8 --lo 0.2 --hi 0.8
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from reward_verifier import verify_detail  # noqa: E402


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stats", default=None)
    ap.add_argument("--n1", type=int, default=8)
    ap.add_argument("--lo", type=float, default=0.2)
    ap.add_argument("--hi", type=float, default=0.8)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--batch-prompts", type=int, default=4)
    ap.add_argument("--max-new-tokens", type=int, default=512)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.manual_seed(args.seed)
    rows = read_jsonl(args.data)
    if args.limit:
        rows = rows[: args.limit]
    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=False)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=torch.bfloat16, device_map={"": 0}, trust_remote_code=False
    )
    model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    kept, stats = [], {"prompts": len(rows), "samples": 0, "correct": 0, "format_ok": 0}
    t0 = time.time()
    with torch.inference_mode():
        for start in range(0, len(rows), args.batch_prompts):
            batch = rows[start : start + args.batch_prompts]
            prompts = [r["prompt"] for r in batch]
            enc = tok(
                prompts, return_tensors="pt", padding=True, truncation=True, max_length=1024
            ).to("cuda")
            out = model.generate(
                **enc,
                max_new_tokens=args.max_new_tokens,
                do_sample=True,
                temperature=args.temperature,
                top_p=args.top_p,
                num_return_sequences=args.n1,
                pad_token_id=tok.pad_token_id,
            )
            texts = tok.batch_decode(out[:, enc["input_ids"].shape[1] :], skip_special_tokens=True)
            for bi, r in enumerate(batch):
                samples = texts[bi * args.n1 : (bi + 1) * args.n1]
                n_ok = 0
                n_fmt = 0
                for s in samples:
                    d = verify_detail(s, r.get("answer") or "")
                    stats["samples"] += 1
                    stats["correct"] += int(d.correct)
                    stats["format_ok"] += int(d.pred_format_ok)
                    n_ok += int(d.correct)
                    n_fmt += int(d.pred_format_ok)
                rate = n_ok / max(1, len(samples))
                if args.lo <= rate <= args.hi:
                    kept.append({**r, "pass_rate": rate, "n1": len(samples), "n1_format_ok": n_fmt})
            print(
                f"band {min(start + args.batch_prompts, len(rows))}/{len(rows)} "
                f"kept={len(kept)} elapsed={time.time() - t0:.0f}s",
                flush=True,
            )

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for r in kept:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary = {
        "data": args.data,
        "out": args.out,
        "n1": args.n1,
        "band": [args.lo, args.hi],
        "kept": len(kept),
        "kept_ratio": len(kept) / max(1, len(rows)),
        "stats": stats,
        "seconds": round(time.time() - t0, 1),
    }
    if args.stats:
        Path(args.stats).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
