"""0.6B 本地评测冒烟（HF generate，非 vLLM）：base 在 selection dev 子集上的 pass@1。"""

from __future__ import annotations

import os

import json
import sys
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.common import read_jsonl  # noqa: E402
from src.eval_verifier import backend_info, verify  # noqa: E402

MODEL = os.environ.get("PROJECT2_MODEL_06B", "D:/models/Qwen3-0.6B-Base")
PROMPT = "问题：{q}\n请逐步推理，并在最后一行以 #### 给出最终答案。\n答案："
OUT = ROOT / "results" / "smoke"


def main(n: int = 10):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rows = read_jsonl(ROOT / "data" / "processed" / "C.jsonl")[:n]
    tok = AutoTokenizer.from_pretrained(MODEL)
    tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16, device_map={"": 0})
    model.eval()
    correct, preds = 0, []
    t0 = time.time()
    for r in rows:
        x = tok(r.get("prompt") or PROMPT.format(q=r["question"]), return_tensors="pt").to("cuda")
        with torch.no_grad():
            y = model.generate(**x, max_new_tokens=256, do_sample=False, pad_token_id=tok.pad_token_id)
        text = tok.decode(y[0][x["input_ids"].shape[1]:], skip_special_tokens=True)
        ok, norm = verify(text, r.get("gold") or r.get("answer"))
        correct += int(bool(ok))
        preds.append({"id": r.get("id"), "ok": bool(ok), "gold_norm": norm, "pred": text[:300]})
    out = {"model": MODEL, "n": len(rows), "pass@1": correct / max(1, len(rows)), "seconds": round(time.time() - t0, 1),
           "backend": backend_info(), "preds": preds, "note": "base model, HF generate, smoke only"}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "smoke_eval_base.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "preds"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10)
    a = ap.parse_args()
    main(a.n)
