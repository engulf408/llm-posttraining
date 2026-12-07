# PPO deviation 语义修正独立复核（auditor3 / task-78，2026-12-04 06:35）

- 复核人：**auditor3（持续角色 task-78）**；只读、未跑 GPU、未启动/重启 full。
- 快照：HEAD `87ac066`（`docs(full): correct PPO PREREG stop-rule trigger semantics`）；launch tag `rl-v23.9=52badc0` / gate source `rl-v23.8=7bfe04f` 不变；worktree 仅同行 review untracked；**PPO s42 由 Lead 报 step450/500，仍未在同步 log 中体现（同步快照 step439）**；full 未停/未重启；E 未评。
- 对象：commit `87ac066`、`f48984c`、`34b6a28`；`FULL_LAUNCH_20261204.md` 协议偏离段、`VERSIONS.full.alert/protocol_deviation`、raw `ppo_s42_train_log.jsonl`（439 行）。
- 结论：**通过（语义修正独立复核）；PPO invalid，full 可继续；剩余为 P1/下一同步确认项，无新 P0。**

## 1. 语义修正是否与 raw log 一致

从 `reviews/full_monitoring/20261204_0625/ppo_s42_train_log.jsonl` 独立复算：

```text
KL>0.2 单步首触发：step64 = 0.22944（其后峰值 step90 = 3.1387）
reward=0 连续≥10：窗口 159→168（起始159，首次满足10步在168）
EOS=0 连续≥10：窗口 161→170（起始161，首次满足10步在170）
PPO 计划 500 步；快照 step439；无 NaN；elapsed 33.1→13747.9s 单调
```

- commit `87ac066` 的 `FULL_LAUNCH`/`VERSIONS` 已将 KL 改为**单步条件 step64**，reward/EOS 改为窗口 159→168、161→170；与 raw log 一致。
- 偏差时长表述也已修正为“按最终500：最早 KL 触发 step64 后约436步；reward/EOS 触发后约330–332步；截至439快照约271–279步”，与复算一致。
- 结论：**修正准确**；此前“KL 连续≥10 首步187”的表述不再使用。

## 2. 当前处理是否正确

- PPO s42/s43 仍标 **implementation unstable/degenerate**；不进 primary/secondary、不算 CI/排名、不写方法失败/有效；E 若评 PPO 仅 appendix invalid；E 只评一次。
- PPO s43 已预注册 diagnostic-only、不替换 seed、不 cherry-pick；因 runner 无法只跳 arm，若随 full 跑满 500 记录额外 deviation。
- full 未停/未重启；primary DAPO/GRPO 不受 PPO 影响。
- raw evidence（PPO log/DPO record/full log）已入库；PPO seed42 仍在跑（Lead 报 step450，同步 log 止于439）。

## 3. 剩余 P1 / 下一同步 P0-next

1. **PPO s42 完成/runner 连续性（下一同步 P0-next）**：需要 `ppo_s42_train_log` 更新到500/`train_record.json`、full log 出现 `ppo s42 ->` 与 GRPO s42 启动行；若 PPO 非零退出导致 runner `set -e` 阻断 → 立即报执行异常。当前 step450 尚不能证明正常退出。
2. **PPO 完成 record/版本**：登记 PPO s42 invalid/degraded、PPO s43 diagnostic（若运行）；runs_index per-arm 状态；预算 actual 更新。
3. **BC data/ledger**：full log 显示 BC 数据仍由旧 2655 pairs 构建；full 后重算 ledger 用 band 503，并确认 `--bc-data` 来源/口径；不得直接使用旧 ledger 做 fairness。
4. **DPO dev/eval**：DPO s42 record best_dev .2133（step25）vs 对外 D1 eval .16；full 报告解释/统一。
5. **PPO 根因**：暂 provisional（implementation vs 超参/长跑不稳未定）；full 后诊断，不重跑500、不改 gate/primary；gate 22/20 不作 primary。
6. **E-once**：E 未评；PPO E appendix invalid；不重评 E；full 完成后统一报告。

## 4. 判定

- **语义修正通过**；PPO invalid、full 继续/不重启的处理仍然成立。
- 等待下一次同步（PPO 500 完成/record/full log 连续性 + GRPO s42 启动），再确认 runner 未因 PPO 退化被阻断。
- 本角色未跑 GPU、未启动/重启 full；task-78 保持 in_progress。
