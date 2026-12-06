"""Diagnose the B_band holdout hang: print batch/row before verification,
dump Python stacks periodically, and use a short verifier timeout."""
from __future__ import annotations

import argparse
import faulthandler
import json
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


class VerifyTimeout(Exception):
    pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--start", type=int, default=96)
    ap.add_argument("--limit", type=int, default=8)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--max-new-tokens", type=int, default=512)
    ap.add_argument("--verify-timeout", type=int, default=5)
    ap.add_argument("--dump-preds", default=None)
    args = ap.parse_args()

    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    faulthandler.dump_traceback_later(30, repeat=True, file=sys.stderr)
    rows = read_jsonl(args.data)[args.start : args.start + args.limit]
    print(f"DIAG rows {args.start}..{args.start + len(rows) - 1}", flush=True)
    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=False)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(
        args.model, dtype=torch.bfloat16, device_map={"": 0}, trust_remote_code=False
    )
    model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    with torch.inference_mode():
        for start in range(0, len(rows), args.batch_size):
            batch = rows[start : start + args.batch_size]
            print("BATCH", args.start + start, "ids", [r["id"] for r in batch], flush=True)
            prompts = [r["prompt"] for r in batch]
            enc = tok(prompts, return_tensors="pt", padding=True, truncation=True,
                      max_length=1024).to("cuda")
            t0 = time.time()
            out = model.generate(
                **enc, max_new_tokens=args.max_new_tokens, do_sample=False,
                eos_token_id=tok.eos_token_id, pad_token_id=tok.pad_token_id,
            )
            print(f"GENERATED batch in {time.time()-t0:.1f}s", flush=True)
            prompt_len = enc["input_ids"].shape[1]
            texts = tok.batch_decode(out[:, prompt_len:], skip_special_tokens=True)
            for i, r in enumerate(batch):
                idx = args.start + start + i
                print(f"PRED {idx} id={r['id']} text_head={texts[i][:120]!r}", flush=True)
                if args.dump_preds:
                    from pathlib import Path as _Path
                    _Path(args.dump_preds).parent.mkdir(parents=True, exist_ok=True)
                    with open(args.dump_preds, "a", encoding="utf-8") as _f:
                        import json as _json
                        _f.write(_json.dumps({"idx": idx, "id": r["id"], "pred": texts[i], "gold": r.get("answer", "")}, ensure_ascii=False) + "\n")
                print(f"VERIFY_START {idx}", flush=True)
                old = signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(VerifyTimeout()))
                signal.setitimer(signal.ITIMER_REAL, float(args.verify_timeout))
                try:
                    ok, norm = verify(texts[i], r.get("answer", ""))
                    print(f"VERIFY_OK {idx} ok={ok} norm={norm!r}", flush=True)
                except VerifyTimeout:
                    print(f"VERIFY_TIMEOUT {idx}", flush=True)
                finally:
                    signal.setitimer(signal.ITIMER_REAL, 0.0)
                    signal.signal(signal.SIGALRM, old)
    print("DIAG_DONE", flush=True)


if __name__ == "__main__":
    main()
