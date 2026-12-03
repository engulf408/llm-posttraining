"""Gate 判据检查：数值化验收 DPO/GRPO/PPO/DAPO，失败 exit 1。

输入 gate_summary.json（make_gate_summary.py 产物），输出 gate_decision。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

REQUIRED_RECORDS = ["dpo_06b_gate", "grpo_06b_gate", "ppo_06b_gate", "dapo_06b_gate"]
REQUIRED_EVALS = ["a2_sft_D", "dpo_best_D", "grpo_D", "ppo_D", "dapo_D"]


def get(d, *keys, default=None):
    cur = d
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def finite(x):
    return isinstance(x, (int, float)) and x == x and abs(x) != float("inf")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    s = json.loads(Path(args.summary).read_text(encoding="utf-8"))
    recs = s.get("records", {})
    evals = s.get("evals", {})
    checks = []

    def add(name, ok, actual=None, expected=None, reason=""):
        checks.append({"name": name, "pass": bool(ok), "actual": actual, "expected": expected, "reason": reason})

    for k in REQUIRED_RECORDS:
        add(f"record:{k}", k in recs and recs[k], k in recs, "present")
    for k in REQUIRED_EVALS:
        add(f"eval:{k}", k in evals and evals[k], k in evals, "present")

    # DPO
    dpo = recs.get("dpo_06b_gate") or {}
    dpo_best = get(dpo, "best_dev_acc")
    dpo_path = get(dpo, "best_path")
    sft = get(evals, "a2_sft_D", "pass@1")
    add("dpo:best_path", bool(dpo_path), dpo_path, "exists")
    add("dpo:best_dev_acc>=sft-2pp", finite(dpo_best) and finite(sft) and dpo_best >= sft - 0.02, dpo_best, f">={sft - 0.02 if finite(sft) else None}")
    add("dpo:no_nan", not dpo.get("nan_detected", False), dpo.get("nan_detected"), False)
    add("dpo:margin>0", finite(dpo.get("margin_last20")) and dpo["margin_last20"] > 0, dpo.get("margin_last20"), ">0")
    add("dpo:acc>0", finite(dpo.get("acc_last20")) and dpo["acc_last20"] > 0, dpo.get("acc_last20"), ">0 (non-degenerate)")

    # GRPO
    g = recs.get("grpo_06b_gate") or {}
    add("grpo:reward>0.1", finite(g.get("reward_mean")) and g["reward_mean"] > 0.1, g.get("reward_mean"), ">0.1")
    add("grpo:zero_var_all<0.35", finite(g.get("zero_var_all_mean")) and g["zero_var_all_mean"] < 0.35, g.get("zero_var_all_mean"), "<0.35")
    grpo_eos = g.get("eos_rate_last20")
    add("grpo:eos_last20>0.05", finite(grpo_eos) and grpo_eos > 0.05, grpo_eos, ">0.05 (last20 aggregate)")
    checks.append({"name": "grpo:eos_last_step_diagnostic", "pass": True, "actual": g.get("last_eos_rate"), "expected": "diagnostic", "reason": "last-step 噪声大；仅诊断"})
    checks.append({"name": "grpo:trunc_last20_diagnostic", "pass": True, "actual": g.get("trunc_rate_last20"), "expected": "diagnostic", "reason": "截断率仅诊断"})
    add("grpo:kl<=0.1", finite(g.get("last_kl")) and g["last_kl"] <= 0.1, g.get("last_kl"), "<=0.1")
    checks.append({"name": "grpo:kl_lower_diagnostic", "pass": True, "actual": g.get("last_kl"), "expected": "diagnostic", "reason": "低 KL 不等于没学；只记录"})
    add("grpo:clipfrac<=0.5", finite(g.get("last_clipfrac")) and g["last_clipfrac"] <= 0.5, g.get("last_clipfrac"), "<=0.5")
    checks.append({"name": "grpo:clipfrac_lower_diagnostic", "pass": True, "actual": g.get("last_clipfrac"), "expected": "diagnostic", "reason": "40 步小更新；下限不硬失败"})
    add("grpo:no_nan", not g.get("nan_detected", False), g.get("nan_detected"), False)

    # PPO
    p = recs.get("ppo_06b_gate") or {}
    add("ppo:reward_mean>0.1", finite(p.get("reward_mean")) and p["reward_mean"] > 0.1, p.get("reward_mean"), ">0.1")
    add("ppo:no_nan", not p.get("nan_detected", False), p.get("nan_detected"), False)
    ppo_eos = p.get("eos_rate_last20")
    add("ppo:eos_last20>0.05", finite(ppo_eos) and ppo_eos > 0.05, ppo_eos, ">0.05 (last20 aggregate)")
    checks.append({"name": "ppo:eos_last_step_diagnostic", "pass": True, "actual": p.get("last_eos_rate"), "expected": "diagnostic", "reason": "单 batch 4 条噪声大；仅诊断"})
    checks.append({"name": "ppo:trunc_last20_diagnostic", "pass": True, "actual": p.get("trunc_rate_last20"), "expected": "diagnostic", "reason": "截断率仅诊断"})
    add("ppo:kl<=0.1", finite(p.get("last_kl")) and p["last_kl"] <= 0.1, p.get("last_kl"), "<=0.1")
    checks.append({"name": "ppo:kl_lower_diagnostic", "pass": True, "actual": p.get("last_kl"), "expected": "diagnostic", "reason": "低 KL 不等于没学；只记录"})
    add("ppo:clipfrac<=0.5", finite(p.get("last_clipfrac")) and p["last_clipfrac"] <= 0.5, p.get("last_clipfrac"), "<=0.5")
    checks.append({"name": "ppo:clipfrac_lower_diagnostic", "pass": True, "actual": p.get("last_clipfrac"), "expected": "diagnostic", "reason": "40 步小更新；下限不硬失败"})
    # EV 只诊断；value loss 降>=30% 或 EV>-1 二者满足其一才算通过
    ev = p.get("last_explained_var")
    vlr = p.get("value_loss_reduction")
    add("ppo:value_loss_or_ev", (finite(vlr) and vlr >= 0.3) or (finite(ev) and ev > -1.0), {"value_loss_reduction": vlr, "ev": ev}, ">=0.3 or >-1")
    checks.append({"name": "ppo:ev_diagnostic", "pass": True, "actual": ev, "expected": "diagnostic", "reason": "EV 不参与硬失败"})

    # DAPO
    d = recs.get("dapo_06b_gate") or {}
    add("dapo:reward>0.10", finite(d.get("reward_mean")) and d["reward_mean"] > 0.10, d.get("reward_mean"), ">0.10")
    add("dapo:zero_var_all<0.35", finite(d.get("zero_var_all_mean")) and d["zero_var_all_mean"] < 0.35, d.get("zero_var_all_mean"), "<0.35")
    dapo_eos = d.get("eos_rate_last20")
    add("dapo:eos_last20>0.05", finite(dapo_eos) and dapo_eos > 0.05, dapo_eos, ">0.05 (last20 aggregate)")
    checks.append({"name": "dapo:eos_last_step_diagnostic", "pass": True, "actual": d.get("last_eos_rate"), "expected": "diagnostic", "reason": "last-step 噪声大；仅诊断"})
    checks.append({"name": "dapo:trunc_last20_diagnostic", "pass": True, "actual": d.get("trunc_rate_last20"), "expected": "diagnostic", "reason": "截断率仅诊断"})
    # DAPO clipfrac 只诊断，不参与硬失败（与 PREREG/PPO EV 一致）
    checks.append({"name": "dapo:clipfrac_diagnostic", "pass": True, "actual": d.get("last_clipfrac"), "expected": "diagnostic", "reason": "0.02 是 GRPO 阈值，不适用于 DAPO"})
    add("dapo:batch_filled>=0.9", finite(d.get("batch_filled_rate")) and d["batch_filled_rate"] >= 0.9, d.get("batch_filled_rate"), ">=0.9")
    add("dapo:token_level", d.get("dapo_token_level") is True, d.get("dapo_token_level"), True)
    add("dapo:overlong_shaping", d.get("dapo_overlong_shaping") is True, d.get("dapo_overlong_shaping"), True)
    add("dapo:kl=0", finite(d.get("last_kl")) and abs(d["last_kl"]) < 1e-9, d.get("last_kl"), "0.0")
    add("dapo:no_nan", not d.get("nan_detected", False), d.get("nan_detected"), False)

    passed = all(c["pass"] for c in checks)
    decision = {"gate_decision": "PASS" if passed else "FAIL", "checks": checks}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(decision, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(decision, ensure_ascii=False, indent=2))
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
