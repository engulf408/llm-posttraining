"""汇总 RL gate artifacts（不训练，只读 JSON）。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def read_json(path):
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = Path(args.runs)

    records = {}
    for name in ("dpo_06b_gate", "grpo_06b_gate", "ppo_06b_gate", "dapo_06b_gate"):
        p = root / name / "train_record.json"
        records[name] = read_json(p)

    evals = {}
    for name in ("a2_sft_D", "dpo_best_D", "grpo_D", "ppo_D", "dapo_D"):
        p = root / f"{name}.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            evals[name] = {"n": d.get("n"), "pass@1": d.get("pass@1"),
                           "format_rate": d.get("format_rate"),
                           "verify_timeouts": d.get("verify_timeouts")}

    out = {
        "records": {k: v for k, v in records.items() if v is not None},
        "evals": evals,
        "missing": {
            "records": [k for k, v in records.items() if v is None],
            "evals": [k for k in ("a2_sft_D", "dpo_best_D", "grpo_D", "ppo_D", "dapo_D") if k not in evals],
        },
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
