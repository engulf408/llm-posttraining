#!/usr/bin/env python3
"""仅重跑 P5（1.7B DPO 已完成；不重训 P1/P3/P4）。所有成功后才写 ALL 标记。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path("/workspace")
PROJ = ROOT / "project2-posttrain"
OUT = ROOT / "outputs"
RES = ROOT / "results"
LOGS = ROOT / "logs"
VLLM = ROOT / "venv-vllm" / "bin" / "python"
MARKER = ROOT / "ALL_4090_EXPERIMENTS_DONE"


def log(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    print(line, flush=True)
    with open(LOGS / "p5_only.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def run(cmd, logname):
    log("RUN " + " ".join(str(c) for c in cmd))
    with open(LOGS / logname, "a", encoding="utf-8") as f:
        p = subprocess.run(cmd, cwd=str(PROJ), stdout=f, stderr=subprocess.STDOUT)
    if p.returncode != 0:
        log(f"FAIL rc={p.returncode} log={logname}")
        raise SystemExit(p.returncode)
    log(f"OK {logname}")


def main():
    sel = json.loads((RES / "selected_sft.json").read_text(encoding="utf-8"))["selected"]
    adapter = sel["adapter"]
    arms = {
        "selected_sft": adapter,
        "p3_dpo": str(OUT / "p3_dpo_06b"),
        "p3_grpo": str(OUT / "p3_grpo_06b"),
        "p3_ppo": str(OUT / "p3_ppo_06b"),
        "p3_bc": str(OUT / "p3_bc_06b"),
        "a6_gsm8k": str(OUT / "a6_gsm8k_lora_r16"),
        "a6p_ot3": str(OUT / "a6p_ot3_lora_r16"),
        "a2_lora_r64": str(OUT / "a2_lora_r64"),
        "a3_dora_r16": str(OUT / "a3_dora_r16"),
    }
    # pass@1：所有 0.6B 臂 × 4 子集
    for name, ad in arms.items():
        for src in ("gsm8k_test", "math500", "gsmsymbolic", "livemathbench"):
            out = RES / f"p5_{name}_{src}.json"
            if out.exists():
                log(f"SKIP existing {out}")
                continue
            if name == "a3_dora_r16":
                # vLLM 不支持 DoRA；用合并后的 base
                cmd = [str(VLLM), "scripts/eval_vllm.py",
                       "--model", str(ROOT / "models/Qwen3-0.6B-Base-ms-a3-merged"),
                       "--data", "data/processed/E.jsonl", "--out", str(out),
                       "--n-samples", "1", "--source", src]
            else:
                cmd = [str(VLLM), "scripts/eval_vllm.py", "--model", str(ROOT / "models/Qwen3-0.6B-Base-ms"),
                       "--adapter", ad, "--data", "data/processed/E.jsonl", "--out", str(out),
                       "--n-samples", "1", "--source", src]
            run(cmd, f"p5_{name}_{src}.log")
    # pass@8：主臂
    for name, ad in (("selected_sft", adapter), ("p3_dpo", str(OUT / "p3_dpo_06b")),
                     ("p3_grpo", str(OUT / "p3_grpo_06b")), ("p3_ppo", str(OUT / "p3_ppo_06b"))):
        for src in ("gsm8k_test", "math500"):
            out = RES / f"p5_{name}_{src}_pass8.json"
            run([str(VLLM), "scripts/eval_vllm.py", "--model", str(ROOT / "models/Qwen3-0.6B-Base-ms"),
                 "--adapter", ad, "--data", "data/processed/E.jsonl", "--out", str(out),
                 "--n-samples", "8", "--k", "8", "--source", src], f"p5_{name}_{src}_pass8.log")
    # 1.7B：D1 / P4 DPO
    d1 = str(OUT / "d1_qwen17b_lora_r16")
    for name, ad in (("d1", d1), ("p4_dpo_17b", str(OUT / "p4_dpo_17b"))):
        for src in ("gsm8k_test", "math500", "gsmsymbolic", "livemathbench"):
            out = RES / f"p5_{name}_{src}.json"
            if out.exists():
                log(f"SKIP existing {out}")
                continue
            run([str(VLLM), "scripts/eval_vllm.py", "--model", str(ROOT / "models/Qwen3-1.7B-Base-ms"),
                 "--adapter", ad, "--data", "data/processed/E.jsonl", "--out", str(out),
                 "--n-samples", "1", "--source", src, "--gpu-memory-utilization", "0.85"], f"p5_{name}_{src}.log")
    # PPL：0.6B 所有臂
    for name, ad in arms.items():
        run([sys.executable, "scripts/eval_ppl.py", "--model", str(ROOT / "models/Qwen3-0.6B-Base-ms"),
             "--adapter", ad, "--data", "data/processed/F.jsonl", "--out", str(RES / f"p5_ppl_{name}.json")],
            f"p5_ppl_{name}.log")
    # 汇总 + 完成标记
    run([sys.executable, "scripts/aggregate_results.py"], "aggregate_results.log")
    MARKER.write_text(json.dumps({"selected": sel, "pairs06": str(ROOT / "data/processed/dpo_pairs_06b.jsonl"),
                                  "pairs17": str(ROOT / "data/processed/dpo_pairs_17b.jsonl")},
                                 ensure_ascii=False, indent=2), encoding="utf-8")
    log("ALL_4090_EXPERIMENTS_DONE")


if __name__ == "__main__":
    main()
