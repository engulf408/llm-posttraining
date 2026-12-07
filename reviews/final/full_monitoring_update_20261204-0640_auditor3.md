# Full 监控更新（auditor3 / task-78，2026-12-04 06:40）

- 只读、未跑 GPU、未启动/重启 full；HEAD `59da609`（`docs(full): unify PPO deviation block`）；launch tag `rl-v23.9=52badc0` / gate source `rl-v23.8=7bfe04f` 不变；full 未停/未重启；worktree 仅同行 review untracked。
- 本更新对象：commit `59da609`（FULL_LAUNCH 底部旧块统一）、PPO s42 step460 状态（Lead 报，尚无 transition）。

## 1. 59da609 独立核验

- FULL_LAUNCH 顶部协议偏离段与底部“P0 修正”块现已统一：
  - KL>0.2：单步条件，首次 step64=0.2294，step90 峰值 3.1387；
  - reward=0 连续≥10：窗口 159→168（start159/trigger168）；
  - EOS=0 连续≥10：窗口 161→170（start161/trigger170）；
  - 最终 500 步口径：KL 触发后约436步、reward/EOS 后约330–332步。
- 全文搜索无残留 `187`（旧 KL 连续首步）、`350–435`（旧起点）、`250–270`（旧超出步数）等旧表述；VERSIONS.full 的 alert/protocol_deviation 同一口径。
- 结论：**59da609 修正正确，偏差语义/时长记录已一致。**

## 2. PPO 状态与下一步

- Lead 报 PPO s42 step460/500；本地同步 evidence 仍为 step439（06:25 快照），无法独立核实 460；尚无 `ppo s42 ->`/GRPO 行。
- 下一同步 P0-next（不重复旧 P0）：
  1. PPO s42 到 500 的 train_log/train_record；
  2. full log 出现 `ppo s42 ->` 与 GRPO s42 启动行；
  3. 若 PPO 非零退出导致 runner `set -e` 阻断 → 报执行异常（不是 PPO 方法结论）。
- PPO invalid、full 继续、E 只评一次、PPO s43 diagnostic/extra deviation、primary 不受影响的处理不变。

## 3. P1（full 后/报告前，无新增）

- BC 数据仍由旧 2655 pairs 构建；full 后重算 ledger 用 band 503 并确认 `--bc-data` 口径。
- DPO s42 best_dev .2133 vs D1 eval .16 的协议差异需解释。
- PPO 根因 provisional（implementation vs 超参/长跑不稳未定），full 后诊断、不重跑500、不改 gate/primary。
- PPO 完成 record/per-arm runs_index/budget actual；E 未评、PPO E appendix invalid。
- gate 22/20 不作 primary；DAPO/GRPO 主结论待 full。

task-78 保持 in_progress。
