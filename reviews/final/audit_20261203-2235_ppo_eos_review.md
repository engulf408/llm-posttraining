# PPO EOS=0 诊断与判据修订评审（task-75 持续审计，2026-12-03 22:35）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：`reviews/final/ppo_eos_diagnosis_20261203.md`、v2.3.7 gate PPO FAIL、`train_ppo.py`、`check_gate.py`
- 结论：**有条件通过（诊断成立；修订方向可接受）**。必须先把“原始 last-step FAIL → 聚合 EOS 修订”冻结并提交，再只重跑一次完整四方法 gate；不得只重跑 PPO。

## 0. 诊断是否成立

✅ **成立**：
- gate 唯一失败是 `ppo:eos>0.05`，`actual=last_eos_rate=0.0`；`last_eos_rate` 来自最后一步 **4 条 rollout**（PPO G=4/batch_prompts=1），4/4 全截断在真实 EOS≈0.5 时概率约 `0.5^4=6.25%`，是噪声敏感判据。
- 最后 5 步 `0.5,0.5,0.25,0.25,0.0`，前面多次非零；D1 PPO=0.1667/format=0.4933；不是 EOS token 配置错误（同 tokenizer 下 GRPO/DAPO 有 EOS），也不是“PPO 完全没学”。
- PPO 截断率确实偏高（最后 5 步 trunc 0.5–1.0，avg_len≈410–512），应同时报告，不能只说“判据噪声”。

⚠️ **一个证据缺口**：诊断只给最后 5 步；**尚未给出 40 步总 `eos_count_total/samples_total` 的实际值**。在改 `check_gate` 前必须从 `train_log.jsonl` 算出实际聚合 EOS；否则无法证明改成 `eos_mean>0.05` 后会 PASS。这是 P1（不是 P0）。

## 1. 修订方向是否合规

| 建议 | 判断 |
|---|---|
| `train_ppo` 记录 `eos_count_total/samples_total/eos_rate_mean/last5` | ✅ 应做；建议同时记录 `trunc_count_total/trunc_mean`。 |
| `check_gate` 用 `eos_mean>0.05`，last-step 仅诊断 | ✅ 有条件可接受；阈值不降，样本从 4 条变为全 40 步约 160 条，显著降低假失败。 |
| 不降阈值、不只重跑 PPO | ✅ 正确；必须一次完整四方法 gate。 |
| PPO 仍 FAIL 时不阻塞 DAPO 主实验 | ⚠️ **需预注册**：这是 gate 语义变更（从 all-four PASS 变为 PPO diagnostic），必须在重跑前由团队明确；不能等结果后再决定。 |

合规条件：
1. **先冻结**：把 EOS 聚合修订作为 v2.3.7.x amendment，写清“看到 v2.3.7 FAIL 后修订、但只改度量粒度、不降阈值”；提交/打 tag 后再重跑；
2. 保留 v2.3.7 原始 FAIL 证据（decision/summary/records/log）；
3. 只重跑**一次完整四方法** gate；禁止只重跑 PPO/拼接旧结果；
4. 报告同时列“原始 last-step FAIL → 聚合 EOS 修订 → 新 PASS/FAIL”；PPO trunc_mean/last5 必须列诊断；
5. 若 PPO 聚合 EOS 仍≤0.05，按预注册决定 gate 失败或“PPO diagnostic-only”放行；不得事后改。

## 2. P0/P1

**P0（流程，重跑前必须）**
- EOS 聚合修订必须 commit/tag/freeze **在重跑前**，且保留原始 FAIL；否则属于“看到结果后放宽判据”。
- 预注册“PPO 仍 FAIL 时是否阻塞 full”的决策（all-four gate vs PPO diagnostic）；当前诊断文档的“不因 PPO 阻塞 DAPO”若未冻结，不能执行。

**P1**
- 从 PPO train_log 复算 `eos_count_total/samples_total`，确认聚合值；报告给出。
- `check_gate` 保留 `last_eos_rate`/`last_trunc_rate` 为诊断；新增 `eos_mean` 硬判据时保持 0.05，不降。
- PPO D1 0.1667<SFT 0.1733：gate 可只证明链路，报告需写“PPO 弱 baseline/截断偏高”，不得写成优于 SFT。
- 若仍失败，full 计划需回退/标记 PPO 不稳定，不能静默跳过。

## 3. 结论

**有条件通过**：诊断成立，聚合 EOS 修订方向合理且不降阈值；但必须冻结修订、补齐实际聚合值、保留 FAIL、只重跑一次完整四方法 gate，并预注册 PPO 仍失败时的 gate/full 决策。当前**不重跑**、**不启动 full**；task-75 保持 in_progress。
