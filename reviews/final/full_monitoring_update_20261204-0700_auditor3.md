# Full 监控更新：PPO s42 正常退出 / GRPO 启动（auditor3 / task-78，2026-12-04 07:00）

- 只读、未跑 GPU、未启动/重启 full；HEAD `a6b732e`（`docs(full): confirm PPO exit and GRPO start`）；launch tag `rl-v23.9=52badc0` / gate source `rl-v23.8=7bfe04f` 不变；full 未停/未重启；worktree 仅同行 review untracked。
- 证据：`ppo_s42_train_log_final.jsonl`（500 行）、`ppo_s42_train_record.json`、`run_rl_full_v239_after_ppo.log`（本地 16KB，**untracked/ignored**）；commit a6b732e 已提交 PPO final log/record、FULL_LAUNCH、VERSIONS、runs_index 的 PPO 状态。

## 1. PPO s42 正常退出（已核）

- `ppo_s42_train_log_final.jsonl`：**500 行，step 1–500**；elapsed 单调；无 NaN。
- PPO record：
  - steps=500；`eos_rate_last20=0.0`；`trunc_rate_last20=1.0`；
  - `eos_rate_mean=.092`、`trunc_rate_mean=.908`、`reward_mean=.122`；
  - `last_kl=.72963`、`last_clipfrac=.000244`、`value_loss_reduction=.9933`、`generated_tokens_total=985704`、`seconds=15684.6`、`peak_gpu_gb=4.5`、nan=false。
- full log（after PPO 快照）出现 `ppo s42 -> /workspace/outputs/rl_full/ppo_06b_full_s42`，随后加载新模型 → **PPO s42 正常退出**。
- `runs_index` 已追加 `ppo_06b_full_s42_52badc0`：status=`degraded/invalid`，eos_last20=0、trunc=1、last_kl=.7296；VERSIONS `ppo_s42_status=completed degraded/invalid`、`grpo_s42_status=started`。
- 结论：**PPO s42 确实正常退出 500 步，但质量 degenerate/invalid**；不进入任何方法比较/CI/排名，不写方法失败/有效。

## 2. GRPO s42 启动/runner 连续性（部分确认）

- after-PPO log 在 `ppo s42 ->` 之后出现新的 `Loading weights`（新模型初始化），与 GRPO s42 启动一致；Lead 报 GRPO s42 已启动、runner 连续。
- 但当前同步快照中**尚无明确的 GRPO step 行/GRPO train_record**；`run_rl_full_v239_after_ppo.log` 仅到 loading 阶段（本地未入库）。
- 判定：**PPO→下一 arm 的 transition 已发生**；GRPO s42 的“已开始训练”需下一次同步用首条 GRPO step/record 确认（不是新的 P0，但下一同步必核）。

## 3. 当前状态与后续

- full 未停/未重启（launch tag/PID/VERSIONS/FULL_LAUNCH 未变；无第二 launch 记录）。
- E 未评；PPO E 若评仅 appendix invalid；E 只评一次。
- PPO s43 若随 full 跑满，记额外 protocol deviation，仅 diagnostic、不替换 s42、不进统计。
- PPO 根因仍 provisional（implementation vs 超参/长跑不稳未定）；full 后诊断，不重跑500、不改 gate/primary。

## 4. P1（不阻断，full 报告/下一次同步）

1. **`run_rl_full_v239_after_ppo.log` 被 `*.log` ignore、untracked**；请 force-add 或同步已提交 tail（PPO transition + 首条 GRPO step）；否则 runner 连续性在 git 中不完整。
2. 下一次同步需 GRPO s42 首条 step / `grpo s42 ->`/train_record，确认确实在训练而非仅模型加载。
3. BC data 仍用旧 2655 pairs 构建；full 后 ledger 用 band 503 重算并确认 `--bc-data` 口径。
4. DPO s42 best_dev .2133（step25）vs D1 eval .16；full 报告需解释。
5. PPO s43 diagnostic/额外 deviation；PPO 完成 record/per-arm runs_index/budget actual；E-once；gate 22/20 不作 primary；DAPO/GRPO 主结论待 full。

## 5. 判定

- **PPO s42 正常退出：确认；PPO invalid：确认；full 继续/不重启：正确。**
- **GRPO 启动：transition 已确认，首条 GRPO step 待下一同步确认。**
- 本次未跑 GPU、未操作 full；task-78 保持 in_progress。
