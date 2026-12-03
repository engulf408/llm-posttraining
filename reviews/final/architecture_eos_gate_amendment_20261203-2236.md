# 会签：PPO EOS=0 诊断与 gate 判据修订（工件/判据一致性）

- 会签人：项目架构师 / architect（task-77 持续工件职责；**只读**、未跑 GPU、未启动 full）
- 时间：2026-12-03 22:36（Asia/Shanghai）
- 快照：`HEAD = 8e3bc8f`（未打 tag；最新 tag `rl-v23.7`→9d1bec6）；工作区有未提交实现：`M scripts/check_gate.py`、`M src/train_ppo.py`，以及 untracked `reviews/final/ppo_eos_diagnosis_20261203.md`、`reviews/final/ppo_eos_diagnosis_countersign_20261203.md`（auditor2）；`reports/gate/` canonical 为空；full 未启动。
- 对象：`reviews/final/ppo_eos_diagnosis_20261203.md` + 当前在途 EOS 补丁。

## 结论：**有条件通过**

EOS 诊断方向成立：last-step 仅 4 条 rollout（p=0.5 全截断概率 6.25%）不足以做硬 gate；但当前**只改了 PPO**，GRPO/DAPO 仍用 last-step，且变更未 pre-register、v2.3.7 FAIL 原始证据未归档、版本链/contract guard 仍是 v2.3.7——这些是**判据一致性/工件链 P0**，关闭后才允许重跑。**不得只重跑 PPO 或拼结果。**

## 1. 诊断核验（同意方向）

- PPO 最后 5 步 EOS 0.50/0.50/0.25/0.25/0.00，其他步也出现 0；只是间歇性截断，不是全程未学。
- PPO D1 pass@1=0.1667 < SFT 0.1733、format=0.4933 → 应写“PPO 弱/截断偏高”，不能写“PPO 没问题/有效”。
- 用 `last_eos_rate`（单 step 4 条）做硬判据统计上不成立；主判据应用**最后 K 步聚合**（auditor2 建议 K=10–20，当前实现为 last20，可接受但须 pre-register）；**不建议用全 40 步 mean**（会掩盖末期崩塌）。

## 2. 判据一致性 P0（必须修）

| # | P0 | 问题 | 修复 |
|---|---|---|---|
| P0-1 | EOS 估计器只改 PPO，方法间不一致 | 当前在途 `check_gate.py`：PPO 用 `eos_rate_last20>0.05` 硬判据 + last-step diagnostic；**GRPO/DAPO 仍是 `last_eos_rate>0.05`**。同一 gate 内三种 online 方法用不同 EOS 估计器，且 last-step 噪声同样适用于 GRPO/DAPO | 对 **GRPO/PPO/DAPO 统一**使用同一 last-K 加权 EOS 主判据（K=20，按 samples 加权），三个 `last_step_eos`/`trunc_last20` 全部只诊断；阈值保持 >0.05，不得降到 0 |
| P0-2 | 记录字段只补 PPO | train_ppo 在途加 `eos_count_total/samples_total/eos_rate_mean/eos_rate_last20/trunc_rate_last20`；**train_grpo 未加**对应字段/计数（DAPO 复用 train_grpo），check_gate 无法统一读取 | train_grpo 也记录 `eos_count_total/samples_total/eos_rate_last20/trunc_rate_last20`（按 accepted group/samples 计数）；两方法字段同名同义；避免用 `round(rate*samples)` 反推计数（可保存整数 `eos_count`，P1） |
| P0-3 | 未 pre-register 且无 FAIL 归档 | PREREG/current/FROZEN 无 EOS 修订记录；v2.3.7 gate FAIL 的 decision/summary/versions/records/PPO log 未入库（`reports/gate` 为空，只有诊断文字） | 写 v2.3.8 amendment（PREREG §10.9/FROZEN/current §20）：定义 last-20 样本加权 EOS、阈值不变、GRPO/PPO/DAPO 同口径；归档 v2.3.7 FAIL（如 `reviews/gate_v237_fail_20261203/`）后再清/重跑 |
| P0-4 | 版本链/contract 未更新 | 当前 tag rl-v23.7=9d1bec6 不含在途 EOS 补丁；`run_rl_full` 的 gate contract 仍期望 tag rl-v23.7/commit 9d1bec6；HEAD 8e3bc8f 未 tag | EOS 补丁+amendment+FAIL 归档提交为 clean commit/new tag（如 rl-v23.8）；同步 VERSIONS `git.commit/tag`、`run_rl_full` 的 `GATE_TAG_EXPECTED/GATE_COMMIT_EXPECTED`、gate contract 期望值；gate 重跑用 `GATE_COMMIT/GATE_TAG` 写入 versions |
| P0-5 | 重跑/判定语义未定 | PREREG §6 仍写“gate FAIL → 不进入 full”；诊断 §3.4 建议 PPO 仍 FAIL 时不阻塞 DAPO 主实验（PPO 标不稳定 baseline）。两种语义不能看到结果后再选 | 在 amendment 中**先**明确：① 若 PPO last-20 聚合仍 FAIL，是否 global gate FAIL，还是 PPO 降级为 baseline、full 只跑 gate-passed 方法；② 记录到 PREREG/gate_decision 字段（per-method status） |

## 3. P1（不阻断本轮会签，full 前/报告前）

1. last-K 建议同时报告样本数与 Wilson/Clopper–Pearson CI（K=20 时 PPO 约 80 samples、GRPO/DAPO 约 160 samples；避免把 0.05 阈值当精确边界）。
2. `eos_count_total` 用 round(rate*samples) 反推会在 4/8 样本粒度产生舍入偏差；建议每步直接记整数 `eos_count`。
3. gate `checks` 从 40 增至 43（新增 PPO diagnostics）后，preflight/文档中的“40 checks”需同步为实际数量（或按版本声明）。
4. PPO 截断/长度问题需在 full 报告列 avg_len/trunc_mean/EOS，不只 EOS；PPO D1 0.1667 只写“弱 baseline”。
5. 诊断引用的 v2.3.7 原始 FAIL 证据必须可审计（当前只有报告文字；无 gitignored 以外的 decision/records/log 入库）。
6. 本次 amendment 后仍只允许**一次完整四方法 gate 重跑**；不得只重跑 PPO、不得拼接旧结果；重跑后不得再改判据（除 bug+新会签）。

## 4. 结论与条件

- **通过/有条件/不通过：有条件通过。**
- **允许重跑 gate 的前提**：P0-1..P0-5 关闭——① GRPO/PPO/DAPO 统一 last-20 加权 EOS 主判据 + last-step/trunc 诊断；② train_ppo/train_grpo 记录同名字段；③ amendment（PREREG/FROZEN/current）+ v2.3.7 FAIL 原始证据归档；④ clean commit/new tag + VERSIONS/gate contract 同步；⑤ 明确“PPO 聚合仍 FAIL 时”的 global/per-method 语义；然后**只重跑一次全四方法 gate**，PASS 后才 final sign-off/full。
- **full：仍不启动**；本次未跑 GPU、未启动 full。

> 本报告写 `reviews/final`；task-77 持续工件审计保持 in_progress。

## 附注（22:40 快照，审查期间新增）

审查过程中工作区出现 Lead 的 `projects/project2-posttrain/reports/GATE_CRITERIA_AMENDMENT_V238.md`（untracked）及 PREREG §10.9 / FROZEN / current v2.3 草案修改：

- ✅ 该草案已明确：last20 聚合、阈值不降、**last20 仍 FAIL → global gate FAIL、不启动 full、不做 DAPO 单独绕过**（与 PREREG §6 一致；本报告 P0-5 的“失败语义”条件已满足）。
- ❌ 但草案仍是 **PPO-only**（GRPO/DAPO 仍 last-step；`train_grpo` 未改）；P0-1/P0-2 仍未关闭。
- ❌ v2.3.7 FAIL 原始证据仍未归档（`reviews/gate_v237_fail_20261203/` 不存在）；P0-3 未关闭。
- ❌ 新 tag/contract/VERSIONS 还没更新（HEAD 8e3bc8f 未 tag，VERSIONS 仍 gate_rerun_in_progress/rl-v23.7）；P0-4 未关闭。
- 结论不变：上述 P0 关闭并 commit/new tag 后才允许重跑一次全四方法 gate；当前 full 仍未启动。
