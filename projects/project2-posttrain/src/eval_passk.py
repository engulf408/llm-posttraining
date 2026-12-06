"""pass@k evaluation (n samples per prompt, unbiased estimator).

Usage:
  python src/eval_passk.py --model ... --adapter ... --data E_math500.jsonl \
      --out passk.json --n 8 --k 1 4 8 --batch-prompts 4 --max-new-tokens 512

This is a secondary diagnostic; pass@1 remains the primary metric.
"""
from __future__ import annotations

import argparse
import json
import math
import signal
import sys
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from eval_verifier import verify  # noqa: E402


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def pass_at_k(n: int, c: int, k: int) -> float:
    if c <= 0:
        return 0.0
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


class _VerifyTimeout(Exception):
    pass


def verify_with_timeout(pred, gold, timeout_s: int):
    if timeout_s <= 0 or not hasattr(signal, "SIGALRM"):
        ok, norm = verify(pred, gold)
        return ok, norm, False

    def _handler(signum, frame):
        raise _VerifyTimeout()

    old = signal.signal(signal.SIGALRM, _handler)
    signal.setitimer(signal.ITIMER_REAL, float(timeout_s))
    try:
        ok, norm = verify(pred, gold)
        return ok, norm, False
    except _VerifyTimeout:
        return False, "", True
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0.0)
        signal.signal(signal.SIGALRM, old)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--k", nargs="+", type=int, default=[1, 4, 8])
    ap.add_argument("--batch-prompts", type=int, default=2)
    ap.add_argument("--max-new-tokens", type=int, default=512)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--verify-timeout", type=int, default=5)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    if args.n <= 0 or any(k <= 0 or k > args.n for k in args.k):
        raise SystemExit("need 0 < k <= n")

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
        args.model, dtype=torch.bfloat16, device_map={"": 0}, trust_remote_code=False
    )
    if args.adapter:
        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    counts = []
    fmt = 0
    eos_ct = 0
    total_len = 0
    t0 = time.time()
    with torch.inference_mode():
        for start in range(0, len(rows), args.batch_prompts):
            batch = rows[start : start + args.batch_prompts]
            prompts = [r["prompt"] for r in batch]
            golds = [r.get("answer", "") for r in batch]
            enc = tok(prompts, return_tensors="pt", padding=True, truncation=True,
                      max_length=1024).to("cuda")
            out = model.generate(
                **enc,
                max_new_tokens=args.max_new_tokens,
                do_sample=True,
                temperature=args.temperature,
                top_p=args.top_p,
                num_return_sequences=args.n,
                eos_token_id=tok.eos_token_id,
                pad_token_id=tok.pad_token_id,
            )
            prompt_len = enc["input_ids"].shape[1]
            gen = out[:, prompt_len:]
            texts = tok.batch_decode(gen, skip_special_tokens=True)
            for i in range(len(batch)):
                c = 0
                for j in range(args.n):
                    text = texts[i * args.n + j]
                    ok, _, _ = verify_with_timeout(text, golds[i], args.verify_timeout)
                    c += int(bool(ok))
                    fmt += int("\\boxed" in text)
                    eos_ct += int(tok.eos_token in text or text.rstrip().endswith("<|im_end|>"))
                    total_len += len(text)
                counts.append(c)
            if (start // args.batch_prompts) % 10 == 0:
                print(f"eval {min(start + len(batch), len(rows))}/{len(rows)} "
                      f"elapsed={time.time()-t0:.1f}s", flush=True)

    res = {
        "n": args.n,
        "k": args.k,
        "data": args.data,
        "adapter": args.adapter,
        "rows": len(rows),
        "prompt_pass_counts": counts,
        "pass@k": {str(k): sum(pass_at_k(args.n, c, k) for c in counts) / max(1, len(counts))
                   for k in args.k},
        "format_rate": fmt / max(1, len(counts) * args.n),
        "eos_rate": eos_ct / max(1, len(counts) * args.n),
        "avg_len": total_len / max(1, len(counts) * args.n),
        "seconds": round(time.time() - t0, 1),
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

