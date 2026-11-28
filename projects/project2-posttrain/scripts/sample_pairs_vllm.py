"""P3/P4：vLLM 加速的自采样偏好对生成（与 sample_pairs.py 同规则）。

运行于 /workspace/venv-vllm：
  /workspace/venv-vllm/bin/python scripts/sample_pairs_vllm.py \
    --model /workspace/models/Qwen3-0.6B-Base-ms --adapter /workspace/outputs/a1_lora_r16 \
    --data data/processed/B.jsonl --out data/processed/dpo_pairs_06b.jsonl --k 8 --limit 5000
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
from reward_verifier import verify_detail  # noqa: E402
from sample_pairs import make_pairs, read_jsonl  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stats", default=None)
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--limit", type=int, default=5000)
    ap.add_argument("--chunk", type=int, default=64)
    ap.add_argument("--max-pairs-per-prompt", type=int, default=2)
    ap.add_argument("--max-tokens", type=int, default=512)
    ap.add_argument("--gpu-memory-utilization", type=float, default=0.85)
    args = ap.parse_args()
    from vllm import LLM, SamplingParams
    from vllm.lora.request import LoRARequest

    rows = read_jsonl(args.data)[: args.limit]
    llm = LLM(model=args.model, dtype="bfloat16", max_model_len=2048,
              enable_lora=True, max_lora_rank=64, gpu_memory_utilization=args.gpu_memory_utilization,
              trust_remote_code=False)
    sp = SamplingParams(n=args.k, temperature=0.8, top_p=0.95, max_tokens=args.max_tokens)
    lora = LoRARequest("sft", 1, args.adapter)
    pairs, stats = [], Counter()
    t0 = time.time()
    for start in range(0, len(rows), args.chunk):
        chunk = rows[start : start + args.chunk]
        outs = llm.generate([r["prompt"] for r in chunk], sp, lora_request=lora)
        for r, o in zip(chunk, outs):
            samples = [x.text for x in o.outputs]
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
                pairs.append({"id": f"{r.get('id', start)}-p{mi}", "prompt": r["prompt"],
                              "chosen": p["chosen"], "rejected": p["rejected"],
                              "gold": r.get("answer"), "source": r.get("source")})
        print(f"sample {min(start+args.chunk, len(rows))}/{len(rows)} pairs={len(pairs)} "
              f"elapsed={time.time()-t0:.0f}s", flush=True)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        for p in pairs:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    s = {"backend": "vllm", "model": args.model, "adapter": args.adapter, "data": args.data,
         "k": args.k, "prompts": len(rows), "pairs": len(pairs),
         "seconds": round(time.time() - t0, 1), "stats": dict(stats)}
    if args.stats:
        Path(args.stats).write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
