# Full 监控：DAPO s42 / DPO s43 / PPO s43 退化（2026-12-04 18:25）

- 审核人：项目架构师 / architect（task-77 持续工件职责；**只读**、未跑 GPU、未操作 full）
- 时间：2026-12-04 18:25（Asia/Shanghai）
- 快照：`HEAD=122232a`（`docs(full): record DAPO s42/DPO s43 and PPO s43 deviation`）；worktree 有未跟踪新证据 `reviews/full_monitoring/20261204_1022/grpo_kl0_s42*`；launch tag `rl-v23.9=52badc0`、PID 1060586、单 launch 记录未变；full 仍在运行。

## 0. 结论

- **runner 连续性：已确认到 PPO s43 启动**。`reviews/full_monitoring/20261204_1822/run_rl_full_v239.log` 有完整 transition 链：dpo s42 → ppo s42 → grpo s42 → grpo_kl0 s42 → grpo_ds_control s42 → dapo s42 → dpo s43；随后 PPO s43 step 行开始，**无 `ppo s43 ->`** → PPO s43 尚在运行（step165/500），其正常退出/进入 GRPO s43 待下一次同步。
- **DAPO s42、DPO s43 已完成且有 record**；**PPO s43 退化复现，但当前只有 167 行 snapshot，尚未完成**；`runs_index` 却已标 `degraded/invalid` 且缺 metrics/record/log，属**过早/不完整记录（P0）**，应标 running/provisional，完成后再补最终 record。

## 1. runner 连续性核验

run log transitions（20261204_1822）：

```text
47  dpo s42 -> ...
191 ppo s42 -> ...
300 grpo s42 -> ...
399 grpo_kl0 s42 -> ...
509 grpo_ds_control s42 -> ...
605 dapo s42 -> ...
652 dpo s43 -> ...
（之后 PPO s43 step 1/500 ... step 165/500）
```

- 无 Traceback/ERROR/Killed/OOM；DAPO s42/DPO s43 均正常完成；PPO s43 已启动并运行。
- **PPO s43 尚未 exit**：run log 最后 step165；snapshot 到 step167；无 `ppo s43 ->`、无 GRPO s43 行 → 不能确认 PPO s43 正常退出/后续 arm 连续；需下一次同步。
- full 未停/未重启：launch tag/PID/单 launch 记录均未变。

## 2. 已完成 arm 记录

| arm | record | 状态 |
|---|---|---|
| DAPO s42 | `reviews/full_monitoring/20261204_1822/dapo_s42_train_record.json`：steps=250、reward_mean=.4476、eos_last20=.975、trunc_last20=.025、last_kl=0、nan=false | runs_index `dapo_06b_full_s42_52badc0` completed ✅ |
| DPO s43 | `reviews/full_monitoring/20261204_1822/dpo_s43_train_record.json`：steps=62、best_dev=.2533、best_step=50、nan=false | runs_index `dpo_06b_full_s43_52badc0` completed ✅ |
| PPO s43 | 仅 `ppo_s43_train_log_snapshot.jsonl`（167 行，step1→167）；无 final train_record | **仍在运行**；runs_index 当前 `degraded/invalid` 但无步骤/指标/record/log（见 §3） |
| GRPO s42 | `20261204_1022/grpo_s42_train_record.json`（steps250、eos_last20=.93125、reward=.455） | runs_index completed ✅ |
| GRPO KL0 s42 | `20261204_1022/grpo_kl0_s42*` **untracked**（未提交） | 待入库 |

## 3. PPO s43 记录/退化（当前 snapshot）

按 167 行独立复算：

```text
snapshot step 1→167（run log 已到 step165）
last20：eos≈0.025 / trunc≈0.975；avg_len 后段 512
first KL>0.2：step118（0.3804）
EOS=0 连续≥10：窗口 84→93（start84/trigger93）
reward=0 连续≥10：截至167尚未触发
value_loss≈0.02–0.06，EV 多为负
```

- 结论：**PPO s43 复现退化，invalid/diagnostic 成立**；但 `runs_index` 的 `ppo_06b_full_s43_52badc0` 当前只有 `status=degraded/invalid`，**缺 steps/eos/trunc/last_kl、record/log 路径，且未说明“in progress”**；VERSIONS 已在 0744d25 补 s43 触发点（`EOS step93 / KL step118`，与本次复算一致），FULL_LAUNCH 也已有 s43 退化记录。
- 该 arm 尚未完成，**不能把 snapshot 当最终 record**；也不能据此写 PPO 方法结论。

## 4. P0/P1

### P0（记录准确性，下一次同步前修正）

1. **PPO s43 status/字段**：runs_index 改为 `status=running (degraded/invalid snapshot)`，补 snapshot 的 `steps/eos_rate_last20/trunc_rate_last20/last_kl` 与 `record/log` 路径；完成后再写 final status/metrics/record。
2. **PPO s43 extra deviation 明细**：VERSIONS 已补 `EOS step93 / KL step118`（0744d25），与本次复算一致 ✅；若继续跑满 500，再补“extra deviation 幅度/最后指标”到 FULL_LAUNCH/VERSIONS。
3. **PPO s43 未退出**：等 `ppo s43 ->` 与 GRPO s43 行；若500后仍无 transition/PID停止，按 runner 阻断告警。

### P1（工件入库）

1. ~~`reviews/full_monitoring/20261204_1822/run_rl_full_v239.log` 未被 git 跟踪~~ **已由 36a2f0f force-add 入库（commit 6 files: run log + GRPO/KL0/DS evidence）✅**。
2. ~~`reviews/full_monitoring/20261204_1022/grpo_kl0_s42*` 未跟踪~~ **已由 36a2f0f 入库 ✅**。
3. runs_index 的 DAPO s42/DPO s43/PPO s42 条目建议补 `log` 路径；PPO s43 完成后补 record/log。
4. PPO s43 的 snapshot 是 167 行；完成时补 500 行 final train_log + train_record（与 s42 同样全套）。
5. full 结束后：band503 ledger 重算覆盖；per-arm runs_index/E-once；PPO s42/s43 均只 appendix invalid。

## 5. 结论

- **DAPO s42/DPO s43 完成且记录可核；runner 连续性到 PPO s43 启动已确认；PPO s43 退化复现但仍在运行（step~167），其 final record/退出/后续 arm 尚未确认。**
- 不影响 full primary（GRPO/DAPO 独立）；PPO s43 仅 diagnostic/invalid。
- 当前记录 P0：runs_index 把未完成的 PPO s43 写成 degraded/invalid 且缺指标/record；需先标 running/provisional 并补 snapshot 指标，完成后补 final。
- 本轮未跑 GPU、未操作 full；task-77 保持 in_progress。
