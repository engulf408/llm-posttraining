"""生成 B3c 调参脚手架：12 个 lr pilot 配置 + 预算计划（不执行训练）。

输出：
- configs/server/tuning/{sft,dpo,grpo,ppo}_lr{...}.yaml
- results/aggregated/tuning_plan.json（2026-11-30 整改后：证据层集中在 results/aggregated/）
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG_DIR = ROOT / "configs" / "tuning"
RES = ROOT / "results" / "aggregated" / "tuning_plan.json"

GRIDS = {
    "sft": [5.0e-5, 1.0e-4, 2.0e-4],
    "dpo": [2.0e-5, 5.0e-5, 1.0e-4],
    "grpo": [5.0e-6, 1.0e-5, 2.0e-5],
    "ppo": [5.0e-6, 1.0e-5, 2.0e-5],
}
PER_METHOD_HOURS = 2.5
TOL = 0.10


def main() -> None:
    CFG_DIR.mkdir(parents=True, exist_ok=True)
    plan = {
        "frozen_date": "2026-11-28",
        "per_method_gpu_hours": PER_METHOD_HOURS,
        "tolerance": TOL,
        "methods": {},
        "total_gpu_hours": [9.0, 11.0],
        "note": "每方法 3 个 lr；同 G/H 调参集、同指标、paired bootstrap CI；test 不参与",
    }
    n = 0
    for method, lrs in GRIDS.items():
        m = {"configs": [], "per_config_gpu_minutes": [45, 55], "method_total_gpu_hours": [2.25, 2.75]}
        for i, lr in enumerate(lrs, 1):
            cfg = {
                "method": method,
                "lr": lr,
                "pilot_steps": {"sft": 300, "dpo": 100, "grpo": 100, "ppo": 100}[method],
                "tuning_split": "TUNE-G" if method == "sft" else "TUNE-H",
                "selection_metric": "pass@1_mean_k2" if method != "sft" else "pass@1_greedy",
                "seed": 42,
                "budget_minutes": 50,
                "note": "P0 脚手架；实际步数由 P0 实测 step time 换算；等方法 GPU 预算 2.5h±10%",
            }
            path = CFG_DIR / f"{method}_lr{i}_{lr:.1e}.yaml"
            path.write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")
            m["configs"].append(str(path.relative_to(ROOT)))
            n += 1
        plan["methods"][method] = m
    RES.parent.mkdir(parents=True, exist_ok=True)
    RES.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {n} configs -> {CFG_DIR}; plan -> {RES}")


if __name__ == "__main__":
    main()
