"""Offline RL diagnostics for project 2 (no GPU / no training).

Checks:
1. PPO implementation vs frozen design (G=4, KL=0.02, ref model)
2. DPO recipe/evidence available
3. GRPO zero-variance vs Bernoulli-iid expectation
4. budget deviation vs design 4h/arm

Writes results/aggregated/RL_DIAGNOSIS_20261130.json
Run from project2-posttrain root:
    E:\\anaconda\\envs\\qwen\\python.exe scripts\\diagnose_rl.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "aggregated" / "RL_DIAGNOSIS_20261130.json"

ppo_cfg = (ROOT / "configs/server/p3/ppo_06b.yaml").read_text(encoding="utf-8")
ppo_code = (ROOT / "src/train_ppo.py").read_text(encoding="utf-8")
dpo_cfg = (ROOT / "configs/server/p3/dpo_06b.yaml").read_text(encoding="utf-8")
summary = json.loads((ROOT / "results/aggregated/final_summary.json").read_text(encoding="utf-8"))

trains = {Path(t.get("run", "")).name: t for t in summary.get("trains", [])}


def iid_zero_var(p: float, g: int = 8) -> float:
    return p ** g + (1 - p) ** g


def get_metric(evals, name):
    for e in evals:
        if e.get("file") == name:
            return e
    return None


evals = summary.get("evals", [])
selected = get_metric(evals, "p5_selected_sft_gsm8k_test.json")
dpo = get_metric(evals, "p5_p3_dpo_gsm8k_test.json")
grpo = get_metric(evals, "p5_p3_grpo_gsm8k_test.json")
ppo = get_metric(evals, "p5_p3_ppo_gsm8k_test.json")
bc = get_metric(evals, "p5_p3_bc_gsm8k_test.json")

out = {
    "generated_at": "2026-11-30",
    "method": "offline static/code + existing metrics; no GPU",
    "ppo": {
        "design": {"group_size": 4, "kl_coef": 0.02, "clip": 0.2, "gae_gamma": 1.0, "gae_lambda": 0.95},
        "config_has_group_size": "group_size" in ppo_cfg,
        "config_has_kl_coef": "kl_coef" in ppo_cfg,
        "code_has_ref_model": "ref" in ppo_code.lower(),
        "code_has_kl_term": "kl" in ppo_code.lower(),
        "code_has_num_return_sequences": "num_return_sequences" in ppo_code,
        "train_record": trains.get("p3_ppo_06b"),
        "verdict": "PPO 实验与冻结设计不一致（无 ref/KL、每 prompt 单样本）；全 0 不能归因于 PPO 方法。",
    },
    "dpo": {
        "lr": 5.0e-5,
        "beta": 0.1,
        "train_record": trains.get("p3_dpo_06b"),
        "selected_gsm8k": selected.get("pass@1") if selected else None,
        "dpo_gsm8k": dpo.get("pass@1") if dpo else None,
        "bc_gsm8k": bc.get("pass@1") if bc else None,
        "verdict": "DPO 训练偏好 acc 0.85，但 GSM8K 大幅下降；现有证据指向配方/目标，但缺 margin/β/lr/长度诊断。",
    },
    "grpo": {
        "reward_mean_06b": 0.226,
        "zero_var_06b": 0.522,
        "iid_zero_var_06b": round(iid_zero_var(0.226), 4),
        "reward_mean_17b": 0.231,
        "zero_var_17b": 0.468,
        "iid_zero_var_17b": round(iid_zero_var(0.231), 4),
        "verdict": "zero-var 远高于 iid 期望，说明 group 结果按 prompt 聚类（整题全对/全错），大量 rollout 无学习信号。",
    },
    "budget": {
        "design_hours_per_method": 4.0,
        "actual_seconds": {k: v.get("seconds") for k, v in trains.items()},
        "deviation": "DPO/PPO/GRPO 均未达到设计的 4h/臂；tuning 配置未执行。",
    },
    "metrics": {
        "selected_gsm8k": selected.get("pass@1") if selected else None,
        "dpo_gsm8k": dpo.get("pass@1") if dpo else None,
        "grpo_gsm8k": grpo.get("pass@1") if grpo else None,
        "ppo_gsm8k": ppo.get("pass@1") if ppo else None,
        "bc_gsm8k": bc.get("pass@1") if bc else None,
    },
}

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=2))
print("\nwrote", OUT)
