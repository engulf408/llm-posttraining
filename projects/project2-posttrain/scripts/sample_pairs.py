"""P3/P4：从 SFT 模型对 B 组 prompt 自采样 k=8，规则判对错，构 format-matched 偏好对。

用法：
  python scripts/sample_pairs.py --model /workspace/models/Qwen3-0.6B-Base-ms \
    --adapter /workspace/outputs/a1_lora_r16 --data data/processed/B.jsonl \
    --out data/processed/dpo_pairs_06b.jsonl --k 8 --limit 1000 --batch-prompts 4
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from reward_verifier import verify_detail  # noqa: E402


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def make_pairs(row, samples, max_pairs):
    good, bad = [], []
    for s in samples:
        d = verify_detail(s, row.get("answer") or "")
        if not d.pred_format_ok:
            continue
        (good if d.correct else bad).append(s)
    if not good or not bad:
        return []
    used_g, used_b, out = set(), set(), []
    cand = sorted(((i, j) for i in range(len(good)) for j in range(len(bad))),
                  key=lambda ij: abs(len(good[ij[0]]) - len(bad[ij[1]])))
    for gi, bi in cand:
        if gi in used_g or bi in used_b:
            continue
        used_g.add(gi); used_b.add(bi)
        out.append({"chosen": good[gi], "rejected": bad[bi]})
        if len(out) >= max_pairs:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stats", default=None)
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--limit", type=int, default=1000)
    ap.add_argument("--batch-prompts", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--max-new-tokens", type=int, default=512)
    ap.add_argument("--max-pairs-per-prompt", type=int, default=2)
    args = ap.parse_args()
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rows = read_jsonl(args.data)[: args.limit]
    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=False)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.bfloat16,
                                                 device_map={"": 0}, trust_remote_code=False)
    model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()
    pairs, stats = [], Counter()
    t0 = time.time()
    with torch.inference_mode():
        for start in range(0, len(rows), args.batch_prompts):
            batch = rows[start : start + args.batch_prompts]
            prompts = [r["prompt"] for r in batch]
            enc = tok(prompts, return_tensors="pt", padding=True, truncation=True, max_length=1024).to("cuda")
            out = model.generate(**enc, max_new_tokens=args.max_new_tokens, do_sample=True,
                                 temperature=args.temperature, top_p=args.top_p,
                                 num_return_sequences=args.k, pad_token_id=tok.pad_token_id)
            texts = tok.batch_decode(out[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
            for bi, r in enumerate(batch):
                samples = texts[bi * args.k : (bi + 1) * args.k]
                stats["samples"] += len(samples)
                for s in samples:
                    d = verify_detail(s, r.get("answer") or "")
                    if not d.pred_format_ok:
                        stats["format_fail"] += 1
                    else:
                        stats["format_ok"] += 1
                        stats["correct" if d.correct else "incorrect"] += 1
                made = make_pairs(r, samples, args.max_pairs_per_prompt)
                if made:
                    stats["prompts_with_pair"] += 1
                else:
                    stats["prompts_no_pairable"] += 1
                for mi, p in enumerate(made):
                    pairs.append({"id": f"{r.get('id', start+bi)}-p{mi}", "prompt": r["prompt"],
                                  "chosen": p["chosen"], "rejected": p["rejected"],
                                  "gold": r.get("answer"), "source": r.get("source")})
            print(f"sample {min(start+args.batch_prompts, len(rows))}/{len(rows)} "
                  f"pairs={len(pairs)} elapsed={time.time()-t0:.0f}s", flush=True)
    out_path = Path(args.out); out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for p in pairs:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    s = {"model": args.model, "adapter": args.adapter, "data": args.data, "k": args.k,
         "prompts": len(rows), "pairs": len(pairs), "seconds": round(time.time() - t0, 1),
         "stats": dict(stats)}
    if args.stats:
        Path(args.stats).write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
