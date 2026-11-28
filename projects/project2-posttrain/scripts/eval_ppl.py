"""P5：PPL 评测（F 组；response-only / full 两种口径可扩展）。"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--max-len", type=int, default=1024)
    args = ap.parse_args()
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rows = read_jsonl(args.data)
    if args.limit:
        rows = rows[: args.limit]
    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=False)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.bfloat16,
                                                 device_map={"": 0}, trust_remote_code=False)
    if args.adapter:
        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()
    nll, ntok = 0.0, 0
    with torch.inference_mode():
        for r in rows:
            text = r.get("text") or (r.get("prompt", "") + r.get("response", ""))
            enc = tok(text, return_tensors="pt", truncation=True, max_length=args.max_len).to("cuda")
            out = model(**enc, labels=enc["input_ids"])
            cnt = int(enc["attention_mask"].sum().item())
            nll += float(out.loss) * cnt
            ntok += cnt
    res = {"model": args.model, "adapter": args.adapter, "data": args.data, "rows": len(rows),
           "tokens": ntok, "nll": nll, "ppl": math.exp(nll / max(1, ntok))}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
