"""把 PEFT adapter 合并进 base，供不支持 DoRA 的 vLLM 评测（A3 专用）。"""
from __future__ import annotations

import argparse
from pathlib import Path

import torch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    base = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.bfloat16,
                                                 device_map={"": 0}, trust_remote_code=False)
    m = PeftModel.from_pretrained(base, args.adapter)
    merged = m.merge_and_unload()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    merged.save_pretrained(out)
    AutoTokenizer.from_pretrained(args.model, trust_remote_code=False).save_pretrained(out)
    print("merged", args.adapter, "->", out)


if __name__ == "__main__":
    main()
