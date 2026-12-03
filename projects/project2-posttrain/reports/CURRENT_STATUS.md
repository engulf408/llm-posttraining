# 项目 2.0 当前状态（2026-12-04）

## 1. 一句话

```text
SFT 多 seed 已完成；RL v2.3.8 gate PASS（46/0，工件已入库、gate/full-launch sign-off 均已通过）；full 运行中（2026-12-04 01:47 启动，结果未出）；C 14/14 已完成。
```

## 2. 当前阶段

| 项 | 状态 |
|---|---|
| 项目 1（SFT/PEFT） | 已完成、审计通过 |
| 项目 2 SFT 多 seed | 训练完成；P5 24/24、A6 4/4；seed43/44 两 seed |
| RL 方案 | **v2.3.8**（gate source tag `rl-v23.8` = `7bfe04f`；release/full tag `rl-v23.9` = `52badc0`；gate artifacts commit `22cead7`） |
| **Gate** | **PASS：46 checks / 0 failed**；canonical `reports/gate/` **9 件已入库**（decision/summary/versions/B_band_manifest/四方法 record/`run_rl_gate_v238.log`）；`VERSIONS_MANIFEST.status=full_running`（gate 段=gate_pass）；`runs_index` 已追加 `gate_gate_s42_7bfe04f_20261204-0112`（PASS/46/0） |
| Gate D1（n=150，pass@1） | SFT .1733 / DPO .1600 / GRPO .2000 / PPO .1800 / **DAPO .2200**（仅链路+初步信号，不是方法结论） |
| **Gate/full-launch sign-off** | **已收口（均通过）**：auditor（0145→0148）、auditor2（final）、auditor3（0150）、architect（0140 不通过→0145 有条件→**0155 通过，技术/工件侧**）；用户已授权，**full 已启动** |
| **Full** | **运行中**：2026-12-04 01:47 CST 启动；launch tag `rl-v23.9` = `52badc0`；gate source `rl-v23.8` = `7bfe04f`；gate artifacts `22cead7`；**PID 1060586**；out `/workspace/outputs/rl_full`；log `/workspace/logs/rl_full/run_rl_full_v239.log`；**结果未出**（见 `reports/FULL_LAUNCH_20261204.md`） |
| 预算 | 冻结：full package **61–79 GPU h**（含 gate **65–85 GPU h**，cap 100h）；见 `reports/BUDGET_FREEZE.md` |
| 面试官评分 | 72/100（full 结果后预计 78–82） |

## 3. 当前方案关键点

```text
DAPO：DS / clip-higher / token-level / overlong / KL=0 已实现；gate PASS ≠ 四机制均有效
DPO：B_band 过滤后 503 pairs，与 PPO/GRPO/DAPO 同分布
PPO：G=4，500 步近似 equal-token；gate D1 .18 但 trunc/format 弱 → 只可写“链路通过/弱 baseline”
GRPO：G=8，B_band，KL=0.02
Gate v2.3.8：GRPO/PPO/DAPO EOS 统一 last20 加权（K=20、阈值 0.05 不降）；last-step/trunc 仅诊断
本次 full：不跑 vLLM，不跑 pass@8；E 只评一次
Full 运行：2026-12-04 01:47 CST 启动；launch tag rl-v23.9=52badc0；gate source rl-v23.8=7bfe04f；gate artifacts 22cead7；PID 1060586；结果未出
预算（冻结）：full package 61–79 GPU h；含 gate 65–85 GPU h；cap 100h
```

## 4. 重要边界

```text
gate 只是放行信号：DAPO .22 vs GRPO .20 是单 seed/40–50 步/n=150 初步信号，不能写“DAPO 显著/优于 GRPO”
PPO/DPO 只写弱 baseline：DPO .16 < SFT .1733；PPO .18 > SFT 但 trunc/format 弱；不写“有效/优于 SFT”
DAPO 四机制：已实现，不代表四机制均有效（LOO 由 full 回答）
2 seed / 1 seed LOO：只能方向性，不能强显著
K12：GSM8K 代理，不是线上用户数据；RLVR：final answer reward，不是人类偏好对齐
```

## 5. 当前入口

- 方案：`docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`（v2.3.8 见 §19/§20）
- 预注册：`reports/PREREGISTRATION_RL_20261202.md`（v2.3.8 见 §10.9）
- Gate 判据修订 v2.3.8：`reports/GATE_CRITERIA_AMENDMENT_V238.md`
- **Gate canonical 工件（9 件，已入库）**：`reports/gate/`
- Gate 版本/运行清单：`reports/gate/versions.json`、`reports/VERSIONS_MANIFEST.json`、`results/runs/runs_index.json`
- Gate 历史证据（不删）：v2.3.7 FAIL `reviews/gate_v237_fail_20261203/`；首次 FAIL `reviews/gate_fail_20261203/`；v2.3.6 PASS `reports/archive/gate_v236/`（作废）
- 预算冻结：`reports/BUDGET_FREEZE.md`
- **Full 启动记录（运行中）**：`reports/FULL_LAUNCH_20261204.md`（launch tag / gate source / PID / out / log）
- Full Preflight（v2.3.6 快照 + v2.3.8 状态段）：`reports/FULL_PREFLIGHT_FINAL_20261203.md`
- C 证据：`reports/evidence/`
- Gate/full-launch 最终签核：`reviews/final/audit_20261204-0148_v238_full_launch_signoff.md`、`reviews/final/final_signoff_20261204-0150_auditor3.md`、`reviews/final/full_signoff_v238_final_20261204.md`、`reviews/final/architecture_v239_final_resign_20261204-0155.md`
- full 启动监控（2026-12-04 01:47–01:58）：`reviews/final/audit_20261204-0150_v239_full_launch.md`、`reviews/final/full_launch_audit_20261204.md`、`reviews/final/full_monitoring_auditor3_20261204.md`、`reviews/final/architecture_full_monitor_20261204-0158.md`
- 面试评分：`reviews/final/hr_interview_score_20261203-2030.md`
- 文档维护记录：`reviews/final/doc_maintenance_20261203.md`

## 6. 口径注记（2026-12-04 文档维护）

- **版本映射**：gate source tag `rl-v23.8` = `7bfe04f`（gate 在 7bfe04f 跑）；gate artifacts commit = `22cead7`（工件入库 commit）；release/full tag `rl-v23.9` = `52badc0`（full 启动 tag）。报告不得把三者混写。
- **预算**：唯一口径 `BUDGET_FREEZE.md`（61–79 / 65–85 / cap100）；current v2.3 §12 旧表 86–114→69–91 为历史未砍上界，不引用。
- **checks**：v2.3.8 gate = **46 checks / 0 failed**（v2.3.6 旧 PASS 为 40 checks，仅历史；`runs_index` 旧条目保留为历史，不作当前依据）。
- **runs_index**：3 条——`gate_gate_s42_2f416f4_20261203-1652`（v2.3.6 旧口径，历史）、`gate_gate_s42_7bfe04f_20261204-0112`（v2.3.8 gate，PASS/46/0）、`full_launch_v239_52badc0_20261204-0147`（full launch，status=running）。
- **full run 块（已记录）**：`VERSIONS_MANIFEST.json` 的 `full` 块（status=running、launch tag/commit、pid、log、out、note）与 `runs_index` full_launch 条目均由 Lead 回填；结果/最终 run 指标待 full 完成后更新（不虚构）。
