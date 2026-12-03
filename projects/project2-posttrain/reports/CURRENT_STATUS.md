# 项目 2.0 当前状态（2026-12-03）

## 1. 一句话

```text
SFT 多 seed 已完成；RL v2.3.8 gate 重跑中（PASS 工件待回传）；full 未启动、未放行；C 14/14 已完成。
```

## 2. 当前阶段

| 项 | 状态 |
|---|---|
| 项目 1（SFT/PEFT） | 已完成、审计通过 |
| 项目 2 SFT 多 seed | 训练完成；P5 24/24、A6 4/4 |
| SFT 结果口径 | seed43/44 两个 seed；不是严格 3 seed |
| RL 方案 | **v2.3.8**（release tag `rl-v23.8` = `42a69dc`；gate source commit = `7bfe04f`）；DPO/PPO/GRPO/DAPO 均在 B_band |
| Gate | **v2.3.8 重跑中**（clean tag 上唯一一次完整四方法）；canonical `reports/gate/` 为空，**v2.3.8 gate PASS 工件待回传**；v2.3.7 gate **FAIL** 已归档 `reviews/gate_v237_fail_20261203/`（唯一失败 `ppo:eos>0.05`，last-step 4 rollout 噪声）；v2.3.6 旧 PASS 归档 `reports/archive/gate_v236/`；v2.3.8 判据 = GRPO/PPO/DAPO 统一 `eos_last20>0.05` + last_step/trunc 诊断，预期 **46 checks**（旧 40 为 v2.3.6/v2.3.7 口径；PASS 后以 gate_decision 实际为准） |
| Full 放行 | **未放行**：v2.3.8 EOS 修订单已会签（auditor 22:45 / auditor3 22:40+22:42 / architect 22:49），gate 已启动、结果未出；待 **v2.3.8 gate PASS 回传核验 + final sign-off**；`scripts/check_gate_contract.py` 期望 tag `rl-v23.8` / commit `7bfe04f`，旧 PASS 会被拒绝 |
| C dev | 14/14；D1 1.7B seed44 pass@1=13.33% |
| Full | 未启动 |
| 面试官评分 | 72/100（full 结果后预计 78–82） |

## 3. 当前方案关键点

```text
DAPO：DS / clip-higher / token-level / overlong / KL=0 已实现
DPO：B_band 过滤后 503 pairs，与 PPO/GRPO/DAPO 同分布
PPO：G=4，500 步近似 equal-token；弱 baseline（v2.3.7 D1 0.1667 < SFT 0.1733、format 0.4933），gate 只可写“链路通过”
GRPO：G=8，B_band，KL=0.02
Gate v2.3.8：GRPO/PPO/DAPO EOS 统一 last20 加权聚合（K=20、阈值 0.05 不降）；last-step/trunc_rate_last20 仅诊断
本次 full：不跑 vLLM，不跑 pass@8
预算（canonical）：full package 61–79 GPU h；含 gate 65–85 GPU h；cap 100h
预算注：current v2.3 §12 旧表 86–114→69–91 为历史未砍上界（含 pass@8/旧 arm 假设），不再引用；frozen 文档待新版本修订
```

## 4. 重要边界

```text
DAPO 四机制：已实现，不代表四机制均有效
PPO：即使 v2.3.8 gate PASS，也只证明链路/弱 baseline；不得写“PPO 有效/优于 SFT”
2 seed / 1 seed LOO：只能方向性，不能强显著
K12：GSM8K 代理，不是线上用户数据
RLVR：final answer reward，不是人类偏好对齐
```

## 5. 当前入口

- 方案：`docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`（v2.3.8 见 §19/§20）
- 预注册：`reports/PREREGISTRATION_RL_20261202.md`（v2.3.8 见 §10.9）
- Preflight：`reports/FULL_PREFLIGHT_FINAL_20261203.md`（v2.3.6 快照，顶部有状态注记）
- Gate 判据修订 v2.3.8：`reports/GATE_CRITERIA_AMENDMENT_V238.md`
- SFT 结果：`reports/SFT_3SEED_RESULTS.md`
- Gate canonical（v2.3.8 PASS 待回传）：`reports/gate/`（当前为空）
- Gate 旧 PASS（v2.3.6，已作废、只读归档）：`reports/archive/gate_v236/`
- Gate v2.3.7 FAIL 原始证据：`reviews/gate_v237_fail_20261203/`
- Gate 首次 FAIL（v2.3.5 修订前）：`reviews/gate_fail_20261203/`
- Gate contract guard：`scripts/check_gate_contract.py`（期望 tag `rl-v23.8` / commit `7bfe04f` / DPO band pairs sha `0866…` / B_band sha `04c8…`）
- C 证据：`reports/evidence/`
- v2.3.8 最终审计：`reviews/final/audit_20261203-2242_v238_eos_addendum_auditor3.md`、`reviews/final/audit_20261203-2245_v238_eos_signoff.md`、`reviews/final/architecture_v238_eos_chain_countersign_20261203-2249.md`
- 面试评分：`reviews/final/hr_interview_score_20261203-2030.md`
- 文档维护记录：`reviews/final/doc_maintenance_20261203.md`

## 6. 口径注记（2026-12-03 文档维护）

- **预算**：只引用 **61–79（不含 gate）/65–85（含 gate）GPU h**（current v2.3 §17–§19、PREREG §10.6–10.8、FULL_PREFLIGHT）。current v2.3 §12 旧表（86–114→69–91）是 pass@8 移除前的未砍上界，**标历史、不引用**；frozen 文档不改，待下一版本修订。
- **Gate 工件分层**：canonical `reports/gate/` 只放 v2.3.8 回传工件；v2.3.6 PASS 归档 `reports/archive/gate_v236/`；v2.3.7 FAIL 归档 `reviews/gate_v237_fail_20261203/`（均不删、不覆盖）。
- **checks 数量**：v2.3.8 预期 **46**（v2.3.7 的 40 + GRPO/PPO/DAPO 各 2 项 last_step/trunc 诊断）；PASS 后统一按 `gate_decision.json` 实际值更新，不手写固定值。
- **runs_index**：仍是 v2.3.6 时 run（`gate_gate_s42_2f416f4_20261203-1652`，40 checks）；v2.3.8 gate PASS 后由 Lead 追加新 run。


## 6. 2026-12-04 gate PASS

```text
gate：PASS，46 checks / 0 failed
tag：rl-v23.8 = 7bfe04f（gate source）
canonical：reports/gate/（decision/summary/versions/B_band/四 records/raw log）
D1：SFT .1733 / DPO .16 / GRPO .20 / PPO .18 / DAPO .22
full：未启动，等待 final sign-off + 用户授权
```
