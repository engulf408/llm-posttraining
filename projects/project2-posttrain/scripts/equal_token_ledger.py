"""Equal generated-token ledger（骨架）：汇总在线 rollout + 离线数据生成 + DAPO 丢弃 token。

- GRPO/DAPO：从 train_log.jsonl 的 generated_tokens_total 累加；
- DPO/BC：从 pairs/bc 数据按 tokenizer 统计 chosen+rejected 的 token 数（生成成本）；
- PPO：若 train_record 无 token 字段，标 missing，需在 train_ppo 补账；
- 输出每臂 total_generated_tokens / optimizer_steps / wall_seconds / note。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

# 按实际 run 目录枚举；兼容 gate 旧布局
METHODS = ("dpo_06b_gate", "grpo_06b_gate", "ppo_06b_gate", "dapo_06b_gate")


def read_json(p):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def read_jsonl(p):
    p = Path(p)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def token_len(tokenizer, text):
    return len(tokenizer(text, add_special_tokens=False)["input_ids"]) if tokenizer else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--pairs", default="data/processed/dpo_pairs_06b.jsonl")
    ap.add_argument("--bc-data", default="data/processed/bc_06b.jsonl")
    ap.add_argument("--tokenizer", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    runs = Path(args.runs)
    tokenizer = None
    if args.tokenizer:
        from transformers import AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained(args.tokenizer, trust_remote_code=False)

    ledger = {}
    discovered = [d.name for d in runs.iterdir() if d.is_dir() and (d / "train_record.json").exists()] if runs.exists() else []
    names = discovered or list(METHODS)
    for name in names:
        rec = read_json(runs / name / "train_record.json")
        logs = read_jsonl(runs / name / "train_log.jsonl")
        total = None
        if logs:
            vals = [r.get("generated_tokens_total") for r in logs if r.get("generated_tokens_total") is not None]
            total = sum(vals) if vals else None
        if total is None and rec and rec.get("generated_tokens_total") is not None:
            total = rec.get("generated_tokens_total")
        ledger[name] = {
            "steps": rec.get("steps") if rec else None,
            "seconds": rec.get("seconds") if rec else None,
            "generated_tokens_total": total,
            "note": "online rollouts" if total is not None else "missing token accounting",
        }

    offline = {}
    pairs = read_jsonl(args.pairs)
    if tokenizer and pairs:
        offline["dpo_pairs"] = {
            "n_pairs": len(pairs),
            "tokens": sum(token_len(tokenizer, r.get("chosen", "")) + token_len(tokenizer, r.get("rejected", "")) for r in pairs),
        }
    if tokenizer:
        bc = read_jsonl(args.bc_data)
        if bc:
            offline["bc_data"] = {"n": len(bc), "tokens": sum(token_len(tokenizer, r.get("response", "")) for r in bc)}

    out = {"runs": ledger, "offline_generation": offline,
           "note": "offline tokens 是生成成本估计；PPO/DPO 需在训练日志补 token 账本后才能严格 equal-token"}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
