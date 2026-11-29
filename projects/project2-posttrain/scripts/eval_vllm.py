"""P5：vLLM 批量评测（pass@1 / pass@k / format；optionally source filter）。"""
from __future__ import annotations

import argparse
import json
import math
import sys

sys.set_int_max_str_digits(0)
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from eval_verifier import verify  # noqa: E402


def _ok(pred, gold):
    r = verify(pred, gold)
    return bool(r[0]) if isinstance(r, tuple) else bool(r)


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def pass_at_k(n, c, k):
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-samples", type=int, default=1)
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--source", default=None)
    ap.add_argument("--chunk", type=int, default=64)
    ap.add_argument("--max-tokens", type=int, default=512)
    ap.add_argument("--gpu-memory-utilization", type=float, default=0.85)
    args = ap.parse_args()
    from vllm import LLM, SamplingParams
    from vllm.lora.request import LoRARequest

    rows = read_jsonl(args.data)
    if args.source:
        rows = [r for r in rows if r.get("source") == args.source]
    if args.limit:
        rows = rows[: args.limit]
    llm = LLM(model=args.model, dtype="bfloat16", max_model_len=2048, enable_lora=bool(args.adapter),
              max_lora_rank=64, gpu_memory_utilization=args.gpu_memory_utilization, enforce_eager=True,
              trust_remote_code=False)
    sp = SamplingParams(n=args.n_samples, temperature=0.0 if args.n_samples == 1 else 0.8,
                        top_p=0.95, max_tokens=args.max_tokens)
    lora = LoRARequest("sft", 1, args.adapter) if args.adapter else None
    results = []
    for start in range(0, len(rows), args.chunk):
        chunk = rows[start : start + args.chunk]
        outs = llm.generate([r["prompt"] for r in chunk], sp, lora_request=lora)
        for r, o in zip(chunk, outs):
            texts = [x.text for x in o.outputs]
            oks = [_ok(t, r.get("answer") or "") for t in texts]
            results.append({"id": r.get("id"), "source": r.get("source"), "prompt": r["prompt"],
                            "gold": r.get("answer"), "outputs": texts, "oks": oks})
        print(f"eval {min(start+args.chunk, len(rows))}/{len(rows)}", flush=True)
    p1 = sum(r["oks"][0] for r in results) / max(1, len(results))
    ks = [args.k] if args.k <= args.n_samples else []
    pk = {str(k): sum(pass_at_k(len(r["oks"]), sum(r["oks"]), k) for r in results) / max(1, len(results))
          for k in ks}
    fmt = sum(1 for r in results if "####" in r["outputs"][0] or "\\boxed" in r["outputs"][0]) / max(1, len(results))
    out = {"model": args.model, "adapter": args.adapter, "data": args.data, "source": args.source,
           "n": len(results), "n_samples": args.n_samples, "pass@1": p1, "pass@k": pk,
           "format_rate": fmt, "results": results}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "results"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
