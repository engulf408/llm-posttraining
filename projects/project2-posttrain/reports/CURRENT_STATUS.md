# 项目 2.0 当前状态（2026-12-03）

## 1. 一句话

```text
SFT 多 seed 已完成；RL v2.3.7 gate 重跑中（PASS 工件待回传）；full 未启动、未放行；C 14/14 已完成。
```

## 2. 当前阶段

| 项 | 状态 |
|---|---|
| 项目 1（SFT/PEFT） | 已完成、审计通过 |
| 项目 2 SFT 多 seed | 训练完成；P5 24/24、A6 4/4 |
| SFT 结果口径 | seed43/44 两个 seed；不是严格 3 seed |
| RL 方案 | v2.3.7（tag `rl-v23.7` = `9d1bec6`）；DPO/PPO/GRPO/DAPO 均在 B_band |
| Gate | v2.3.7 重跑中；canonical `reports/gate/` **已清空**（v2.3.6 旧 PASS 已归档 `reports/archive/gate_v236/` 并标“已作废”，不得作放行依据）；**v2.3.7 gate PASS 工件待回传**；`scripts/check_gate_contract.py` 已接入 full guard，旧 PASS 会被拒绝 |
| Full 放行 | **未放行**：auditor3 基线接管（2026-12-03 20:52，task-78）维持“不确认 gate PASS、不 final sign-off”；待 v2.3.7 gate 重跑 PASS 工件回传核验 + final sign-off |
| C dev | 14/14；D1 1.7B seed44 pass@1=13.33% |
| Full | 未启动 |
| 面试官评分 | 72/100（full 结果后预计 78–82） |

## 3. 当前方案关键点

```text
DAPO：DS / clip-higher / token-level / overlong / KL=0 已实现
DPO：B_band 过滤后 503 pairs，与 PPO/GRPO/DAPO 同分布
PPO：G=4，500 步近似 equal-token
GRPO：G=8，B_band，KL=0.02
本次 full：不跑 vLLM，不跑 pass@8
预算（canonical）：full package 61–79 GPU h；含 gate 65–85 GPU h；cap 100h
预算注：current v2.3 §12 旧表 86–114→69–91 为历史未砍上界（含 pass@8/旧 arm 假设），不再引用；frozen 文档待新版本修订
```

## 4. 重要边界

```text
DAPO 四机制：已实现，不代表四机制均有效
2 seed / 1 seed LOO：只能方向性，不能强显著
K12：GSM8K 代理，不是线上用户数据
RLVR：final answer reward，不是人类偏好对齐
```

## 5. 当前入口

- 方案：`docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`
- 预注册：`reports/PREREGISTRATION_RL_20261202.md`
- Preflight：`reports/FULL_PREFLIGHT_FINAL_20261203.md`（v2.3.6 快照，顶部有状态注记）
- SFT 结果：`reports/SFT_3SEED_RESULTS.md`
- Gate canonical（v2.3.7 PASS 待回传）：`reports/gate/`（当前为空）
- Gate 旧 PASS（v2.3.6，已作废、只读归档）：`reports/archive/gate_v236/`
- Gate contract guard：`scripts/check_gate_contract.py`（full 放行前校验 tag/commit/pairs/B_band sha）
- Gate 首次 FAIL 原始证据：`reviews/gate_fail_20261203/`
- C 证据：`reports/evidence/`
- 最新基线审计（auditor3，工作区更新版 20:52）：`reviews/final/final_crosscheck_20261203-2052_v237_baseline_auditor3.md`
- 面试评分：`reviews/final/hr_interview_score_20261203-2030.md`
- 文档维护记录：`reviews/final/doc_maintenance_20261203.md`

## 6. 口径注记（2026-12-03 文档维护）

- **预算**：只引用 **61–79（不含 gate）/65–85（含 gate）GPU h**（current v2.3 §17–§19、PREREG §10.6–10.8、FULL_PREFLIGHT）。current v2.3 §12 旧表（86–114→69–91）是 pass@8 移除前的未砍上界，**标历史、不引用**；frozen 文档不改，待下一版本（如 v2.3.8）修订。
- **Gate 工件**：v2.3.6 PASS 已归档 `reports/archive/gate_v236/`（不删）；canonical `reports/gate/` 只放 v2.3.7 重跑回传工件。
- **runs_index**：仍是 v2.3.6 时 run（`gate_gate_s42_2f416f4_20261203-1652`）；v2.3.7 gate 回传后由 Lead 追加新 run。
