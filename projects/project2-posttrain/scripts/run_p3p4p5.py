#!/usr/bin/env python3
"""P3/P4/P5 orchestrator（Phase A 完成后启动）。

依赖：
  /workspace/PHASE_A_DONE
  /workspace/venv-vllm/bin/python（vLLM）
成功后才写 /workspace/ALL_4090_EXPERIMENTS_DONE；任何失败退出，不写标记。
"""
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
GEN = PROJ / "configs" / "generated"
VLLM = ROOT / "venv-vllm" / "bin" / "python"
MARKER = ROOT / "ALL_4090_EXPERIMENTS_DONE"


def log(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    print(line, flush=True)
    with open(LOGS / "p3p4p5_orchestrator.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def run(cmd, logname, env=None):
    log("RUN " + " ".join(str(c) for c in cmd))
    with open(LOGS / logname, "a", encoding="utf-8") as f:
        p = subprocess.run(cmd, cwd=str(PROJ), stdout=f, stderr=subprocess.STDOUT,
                           env={**os.environ, **(env or {})})
    if p.returncode != 0:
        log(f"FAIL rc={p.returncode} log={logname}")
        raise SystemExit(p.returncode)
    log(f"OK {logname}")


def wait_phase_a():
    while not (ROOT / "PHASE_A_DONE").exists():
        log("waiting PHASE_A_DONE")
        time.sleep(60)


def wait_vllm():
    if not VLLM.exists():
        log("vLLM venv missing; fallback HF sampling")
        return False
    for _ in range(120):
        p = subprocess.run([str(VLLM), "-c", "import vllm"], capture_output=True, text=True)
        if p.returncode == 0:
            log("vLLM import OK")
            return True
        log("vLLM not ready; waiting 30s")
        time.sleep(30)
    return False


def load_yaml(p):
    import yaml
    return yaml.safe_load(open(p, encoding="utf-8"))


def write_yaml(path, obj):
    import yaml
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(obj, f, allow_unicode=True, sort_keys=False)


def main():
    GEN.mkdir(parents=True, exist_ok=True)
    wait_phase_a()
    log("PHASE_A_DONE seen")
    vllm_ok = wait_vllm()
    run([sys.executable, "scripts/select_sft.py"], "select_sft.log")
    sel = json.loads((RES / "selected_sft.json").read_text(encoding="utf-8"))["selected"]
    adapter = sel["adapter"]
    log(f"selected {sel}")

    # ---- 0.6B preference pairs（vLLM） ----
    pairs06 = ROOT / "data/processed/dpo_pairs_06b.jsonl"
    if vllm_ok:
        run([str(VLLM), "scripts/sample_pairs_vllm.py", "--model", str(ROOT / "models/Qwen3-0.6B-Base-ms"),
             "--adapter", adapter, "--data", "data/processed/B.jsonl", "--out", str(pairs06),
             "--stats", str(ROOT / "data/processed/dpo_pairs_06b_stats.json"), "--k", "8", "--limit", "5000"],
            "sample_pairs_06b_vllm.log")
    else:
        run([sys.executable, "scripts/sample_pairs.py", "--model", str(ROOT / "models/Qwen3-0.6B-Base-ms"),
             "--adapter", adapter, "--data", "data/processed/B.jsonl", "--out", str(pairs06),
             "--stats", str(ROOT / "data/processed/dpo_pairs_06b_stats.json"), "--k", "8", "--limit", "1000",
             "--batch-prompts", "4", "--max-new-tokens", "512"], "sample_pairs_06b_hf.log")
    if not pairs06.exists() or pairs06.stat().st_size == 0:
        raise SystemExit("no 0.6B pairs")
    run([sys.executable, "scripts/build_bc_data.py", "--pairs", str(pairs06), "--out", str(ROOT / "data/processed/bc_06b.jsonl")],
        "build_bc.log")

    # ---- P3 DPO ----
    c = load_yaml(PROJ / "configs/server/p3/dpo_06b.yaml"); c["sft_adapter"] = adapter
    c["pairs"] = str(pairs06); c["save_dir"] = str(OUT / "p3_dpo_06b")
    write_yaml(GEN / "dpo_06b.yaml", c)
    run([sys.executable, "src/train_dpo.py", "--config", str(GEN / "dpo_06b.yaml")], "p3_dpo_06b.log")
    # ---- P3 GRPO ----
    c = load_yaml(PROJ / "configs/server/p3/grpo_06b.yaml"); c["sft_adapter"] = adapter
    write_yaml(GEN / "grpo_06b.yaml", c)
    run([sys.executable, "src/train_grpo.py", "--config", str(GEN / "grpo_06b.yaml")], "p3_grpo_06b.log")
    # ---- P3 PPO ----
    c = load_yaml(PROJ / "configs/server/p3/ppo_06b.yaml"); c["sft_adapter"] = adapter
    write_yaml(GEN / "ppo_06b.yaml", c)
    run([sys.executable, "src/train_ppo.py", "--config", str(GEN / "ppo_06b.yaml")], "p3_ppo_06b.log")
    # ---- P3 BC ----
    c = load_yaml(PROJ / "configs/server/p3/bc_06b.yaml"); c["init_adapter"] = adapter
    c["data"] = str(ROOT / "data/processed/bc_06b.jsonl"); c["save_dir"] = str(OUT / "p3_bc_06b")
    write_yaml(GEN / "bc_06b.yaml", c)
    run([sys.executable, "src/train_sft.py", "--config", str(GEN / "bc_06b.yaml"), "--max-steps", "300"], "p3_bc_06b.log")

    # ---- P4 1.7B DPO：D1 自采样 ----
    d1 = str(OUT / "d1_qwen17b_lora_r16")
    pairs17 = ROOT / "data/processed/dpo_pairs_17b.jsonl"
    if not VLLM.exists():
        raise SystemExit("vLLM missing; cannot sample 1.7B pairs")
    run([str(VLLM), "scripts/sample_pairs_vllm.py", "--model", str(ROOT / "models/Qwen3-1.7B-Base-ms"),
         "--adapter", d1, "--data", "data/processed/B.jsonl", "--out", str(pairs17),
         "--stats", str(ROOT / "data/processed/dpo_pairs_17b_stats.json"), "--k", "8", "--limit", "5000",
         "--gpu-memory-utilization", "0.85"], "sample_pairs_17b_vllm.log")
    c = load_yaml(PROJ / "configs/server/p4/dpo_17b.yaml"); c["sft_adapter"] = d1
    c["pairs"] = str(pairs17); c["save_dir"] = str(OUT / "p4_dpo_17b")
    write_yaml(GEN / "dpo_17b.yaml", c)
    run([sys.executable, "src/train_dpo.py", "--config", str(GEN / "dpo_17b.yaml")], "p4_dpo_17b.log")

    # ---- P5 评测：E 组四个子集 pass@1（vLLM）；F PPL ----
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
    for name, ad in arms.items():
        for src in ("gsm8k_test", "math500", "gsmsymbolic", "livemathbench"):
            out = RES / f"p5_{name}_{src}.json"
            run([str(VLLM), "scripts/eval_vllm.py", "--model", str(ROOT / "models/Qwen3-0.6B-Base-ms"),
                 "--adapter", ad, "--data", "data/processed/E.jsonl", "--out", str(out),
                 "--n-samples", "1", "--source", src], f"p5_{name}_{src}.log")
    # pass@8：0.6B 主臂在 GSM8K/MATH500
    for name, ad in (("selected_sft", adapter), ("p3_dpo", str(OUT / "p3_dpo_06b")),
                     ("p3_grpo", str(OUT / "p3_grpo_06b")), ("p3_ppo", str(OUT / "p3_ppo_06b"))):
        for src in ("gsm8k_test", "math500"):
            out = RES / f"p5_{name}_{src}_pass8.json"
            run([str(VLLM), "scripts/eval_vllm.py", "--model", str(ROOT / "models/Qwen3-0.6B-Base-ms"),
                 "--adapter", ad, "--data", "data/processed/E.jsonl", "--out", str(out),
                 "--n-samples", "8", "--k", "8", "--source", src], f"p5_{name}_{src}_pass8.log")
    # D1 / 1.7B DPO 的 GSM8K/MATH500
    for name, model, ad in (("d1", ROOT / "models/Qwen3-1.7B-Base-ms", d1),
                            ("p4_dpo_17b", ROOT / "models/Qwen3-1.7B-Base-ms", str(OUT / "p4_dpo_17b"))):
        for src in ("gsm8k_test", "math500"):
            out = RES / f"p5_{name}_{src}.json"
            run([str(VLLM), "scripts/eval_vllm.py", "--model", str(model), "--adapter", ad,
                 "--data", "data/processed/E.jsonl", "--out", str(out), "--n-samples", "1",
                 "--source", src], f"p5_{name}_{src}.log")
    for name, ad in arms.items():
        run([sys.executable, "scripts/eval_ppl.py", "--model", str(ROOT / "models/Qwen3-0.6B-Base-ms"),
             "--adapter", ad, "--data", "data/processed/F.jsonl", "--out", str(RES / f"p5_ppl_{name}.json")],
            f"p5_ppl_{name}.log")
    run([sys.executable, "scripts/aggregate_results.py"], "aggregate_results.log")
    MARKER.write_text(json.dumps({"selected": sel, "pairs06": str(pairs06), "pairs17": str(pairs17)},
                                 ensure_ascii=False, indent=2), encoding="utf-8")
    log("ALL_4090_EXPERIMENTS_DONE")


if __name__ == "__main__":
    main()
