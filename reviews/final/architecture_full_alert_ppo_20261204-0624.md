# Full 告警核验：PPO seed42 退化与后续 arm 影响评估

- 审核人：项目架构师 / architect（task-77 持续工件职责；**只读**、未跑 GPU、未操作 full）
- 时间：2026-12-04 06:24（Asia/Shanghai）
- 关联报告：`reviews/final/full_alert_ppo_20261204_0622.md`（Lead 告警）；审计对象：该告警 + 当前 full/VERSIONS/runs_index/工件状态
- 快照：`HEAD=81488e9`（`docs(full): alert PPO seed42 degeneration`；worktree 仅 1 个 untracked 同行会签）；`launch tag rl-v23.9=52badc0` **未移动**；full PID 1060586 仍在运行，未停止/未重启；full 输出本地不存在（服务器侧）。

## 结论

**PPO seed42 本次 arm 作废（implementation unstable / degenerate baseline），但不影响后续独立 arm；同意“不停止、不重启 full”。** 后续 GRPO/DAPO s42、seed43 主方法、DAPO/GRPO primary 与 E-once 均不因 PPO s42 退化而失效。**PPO 不得进入方法结论；PPO seed43 的跑/不跑必须在启动前决定并记录，不能看到 s42 结果后挑 seed。**

## 1. 现象/工件核验

- 告警记录：PPO s42 step≈435/500，`reward≈0`、`eos=0`、`trunc=1`、`kl≈0.64–1.15`、clipfrac≈0、value_loss 低、EV 多为负；与 gate PPO（last20 EOS 0.5375、D1 0.18）显著不同。
- 已记录：`VERSIONS_MANIFEST.full.alert` 已写入告警摘要（status 仍 running）；`FULL_LAUNCH_20261204.md` 启动记录仍一致（launch tag/commit/PID/log/out 未变）。
- 本地未同步 PPO s42 的 `train_record.json`/`train_log.jsonl`/run log（服务器侧）；当前告警以 Lead 提供的 log 为准。`runs_index` 仍只有 gate + full_launch 条目，尚无 per-arm 完成/失败记录。
- 全流程顺序（`run_rl_full.sh`）：`for seed in 42 43; for method bc→dpo→ppo→grpo→grpo_kl0→grpo_ds_control→dapo`；PPO s42 完成后才是 GRPO/DAPO s42 与 seed43。各 arm 为独立 `python` 进程、独立输出目录；没有共享 adapter/数据写回。

## 2. 是否影响后续 arm

**不影响（在 full runner 正常继续的前提下）：**

1. **无共享训练状态**：每个 arm 从同一 A2 adapter/配置重新启动，PPO 退化只写自己的 `ppo_06b_full_s42/`；GRPO/DAPO/seed43 使用各自独立进程与 `save_dir`，不会被 PPO 参数/缓存污染。
2. **主指标独立**：PREREG primary = DAPO vs GRPO（pass@1）/K12 coverage；PPO 是 secondary baseline，PPO s42 退化不改变 primary 的数据/评测/判据。
3. **E 只评一次**：后续 E 仍按计划一次；PPO 的结果只进入 appendix，不因 PPO 单独重评 E、不挑 checkpoint。
4. **风险仅在执行层**：`run_rl_full.sh` 是 `set -euo pipefail`；若 `train_ppo` 以非 0 退出，full runner 会停止后续 arm。当前 Lead 报告“full 未停止”，说明进程仍在继续；**需继续监控 PPO 训练是否正常退出及下一 arm 是否启动**。若看到 runner 退出/后续 arm 未启动，才是执行级 P0。
5. **PPO s43 风险**：同一配置下 s43 可能复现退化。必须在 s43 启动前决定：跳过并记录“PPO 仅 s42 且 invalid”，或明确标 diagnostic 后跑；不得事后挑 seed/多次重跑。

## 3. 工件/记录 P0（full 报告前必须）

| # | P0 | 要求 |
|---|---|---|
| P0-1 | PPO s42 工件与状态必须落盘 | full 结束后从服务器取回 `ppo_06b_full_s42/train_record.json`、`train_log.jsonl`、对应 run log；在 `results/runs/runs_index.json` 追加该 arm（status=degraded/invalid），VERSIONS/full 报告注明；不得用 gate PPO 指标替代 full PPO。 |
| P0-2 | PPO 排除出方法结论 | PPO 只写“implementation unstable/degenerate baseline”（gate 40 步通过、full 500 步退化），不写“PPO 方法失败/有效”，不与 DAPO/GRPO 主比较混用；E 的 PPO 结果只作 appendix。 |
| P0-3 | PPO seed43 决策前置 | 若继续跑 s43：启动前在 `FULL_LAUNCH`/VERSIONS 记录“diagnostic/completeness，不替换 s42、不挑 seed”；若跳过：记录跳过理由/预算影响，主方法 2 seed 不砍。不得看到 s42 退化后临时挑选。 |
| P0-4 | full runner 连续性监控 | 确认 PPO s42 正常退出（return code 0）且后续 GRPO/DAPO s42 已启动；若 PPO 以非 0 退出导致 runner 停止，立即报告并记录已完成的 arm，不能静默重启/拼接。 |

## 4. P1（full 报告/预算）

1. PPO diagnostic（full 后）：定位 KL 爆/长度顶满/EOS=0/value 负 EV 是超参、KL、value head 还是 500 步不稳定；不重跑 full 500。
2. 预算：PPO s42 已消耗约 435/500 步；若跳过 s43，记录省下时间与 17-run 规则调整；DAPO/GRPO 主方法 2 seed 不砍。
3. 报告列 gate PPO（40 步）vs full PPO（500 步）差异，作为 gate 外推限制，不改 gate 判据/不回溯改 gate。
4. `runs_index` 目前没有 per-arm 记录（只有 launch）；full 完成后统一追加 arm 完成/失败状态（含 PPO s42 degraded），避免“只有 launch 无 arm”不可审计。
5. 告警报告/会签文件当前有 untracked 同行版本（`full_alert_ppo_countersign_20261204_0622.md`）；full 结束后统一提交/归档。

## 5. 结论与建议

- **不停止/不重启 full**：PPO s42 是 secondary arm 的实现退化，继续跑独立 primary/控制/seed43 是对的；停止会浪费已完成 DPO/PPO 算力且不会使 primary 更干净。
- **PPO s42 = invalid/degenerate**；后续 arm 不受共享状态影响；唯一执行级风险是 runner 是否因 PPO 退出码停止——持续看 log/PID/下一 arm。
- **PPO seed43 决策须前置并记录**；full 结束后补 PPO arm 工件 + runs_index + PPO 只作 appendix；E 一次、primary/gate 判据不变。
- 本报告未操作 full、未跑 GPU；task-77 保持 in_progress。
