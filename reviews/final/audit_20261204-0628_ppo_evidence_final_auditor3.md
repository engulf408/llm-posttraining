# PPO alert raw evidence 独立复核（auditor3 / task-78，2026-12-04 06:28）

- 复核人：**auditor3（持续角色 task-78）**；只读、未跑 GPU、未启动/重启 full。
- 快照：HEAD `ad71b23`（`docs(full): sync PPO alert and ledger notes`）；full launch tag `rl-v23.9=52badc0`、gate source `rl-v23.8=7bfe04f` 不变；full PID 1060586，**未停/未重启**；E 未评；worktree 仅同行 review untracked。
- 证据：`reviews/full_monitoring/20261204_0625/ppo_s42_train_log.jsonl`（439 行，step1–439，178KB）、`dpo_s42_train_record.json`（636B）、`run_rl_full_v239.log`（150 行，已由 34b6a28 force-add）；相关 commit：4db3081/6ac84b1/a74821d/93d3c99/366690e/34b6a28/ad71b23。
- 结论：**通过（raw evidence 支持告警；deviation/PPO s43/ledger/证据处理基本合规）。** full 可继续，不重启；PPO 仅 diagnostic，不作方法结论。剩余为 P1 文案/后续监控项，无必须中止 full 的新 P0。

---

## 1. 独立复算（从 raw PPO log）

PPO s42 train_log 439 行（step 1–439；快照时未到 500）：

| 指标 | 独立复算值 |
|---|---|
| reward=0 连续≥10 | 首个满足区间：159–168（第 10 步=**168**） |
| EOS=0 连续≥10 | 首个满足区间：161–170（第 10 步=**170**） |
| KL>0.2 连续≥10 | 首个满足区间：178–187（第 10 步=**187**） |
| last 150 steps（290–439） | EOS mean **0.0017**、trunc mean **0.9983**、reward mean **0.093**、KL min/max/mean **0.547 / 1.504 / 0.851** |
| 最后 20 步（420–439） | EOS mean 0.0125、trunc mean 0.9875、KL mean 1.008 |
| step 435 | reward .50、EOS 0、trunc 1、avg_len 512、KL 1.079、entropy 7.11、value_loss .0156、EV -9.12 |
| step 439 | reward .75、EOS 0、trunc 1、avg_len 512、KL 1.092、entropy 7.29、value_loss .0305 |
| NaN | 无 |
| elapsed | 33.1 → 13747.9s 单调递增（单次运行，无重启迹象） |

**核实结论：**
- 告警方向成立：PPO 在 ~step168–187 起已满足 PREREG §7 停止条件（reward0/EOS0 连续≥10、KL>0.2 连续≥10），远早于告警文字暗示的 step435；到快照 step439 仍 eos=0/trunc=1/KL≈1，属 **degenerate/collapse**，不是弱 baseline。
- 告警原写的“KL 0.64–1.15”略窄：raw last150 KL max=1.504、mean=.851；final report 应按 raw 数据写区间。
- FULL_LAUNCH 修正后的起始步 **168/170/187** 与 raw 复算一致（注意：这些是“首次满足连续 10 步”的时点；连续区间实际起点为 159/161/178；若写“首步”建议注明“首次满足”）。
- 修正记录仍写“继续到500；超出约250–270步”。按触发时点168/170/187 到计划终点500，实际超出 **313–332 步**；到当前快照439为252–271步。**final report 需在 PPO 跑完后统一按 500 终点评算（313–332），或写明“截至439快照超出252–271”**。

## 2. 证据/工件核验

| 项 | 核验 |
|---|---|
| PPO log | 439 行、step1–439、178KB；已入库（4db3081）；无 NaN；单次 elapsed 单调 |
| DPO s42 record | steps=62、pairs=503、best_dev_acc=.2133、best_step=25、seconds=2876、nan=false；full log 有 `dpo s42 ->`，**DPO s42 正常完成** |
| full log snapshot | 已由 34b6a28 force-add 入库；开头 **GATE_CONTRACT_PASS**；含 BC reuse、DPO s42、PPO 训练；末尾 step435；**尚无 `ppo s42 ->`/GRPO 行**（快照时 PPO 未退出的正常现象） |
| full 未停/未重启 | launch tag/PID/VERSIONS/FULL_LAUNCH 不变；仅一条 full_launch 记录；无第二 launch 条目 |
| deviation 记录 | FULL_LAUNCH 06:30 + P0 修正 06:45；VERSIONS.full.protocol_deviation 已写 168/170/187；PPO s42/s43 标 implementation unstable/degenerate，不进方法结论、不算 CI/排名、不写方法失败/有效；E 若评 PPO 仅 appendix invalid |
| PPO s43 | VERSIONS/FULL_LAUNCH 已预注册 diagnostic-only、不替换 seed、不 cherry-pick；因 runner 无法只跳 arm，若随 full 跑满 500 记录额外 deviation |
| ledger | run_rl_full.sh 本地已改为 `dpo_pairs_06b_band.jsonl`（503）；VERSIONS 记 ledger_note：full 结束后用 band pairs 重算/覆盖旧 ledger |
| E | 未评；run_rl_eval 有 E_EVAL_DONE 防重复；本次仍只评一次 |

## 3. 剩余 P1/P0（不改变“full 继续”结论）

1. **deviation 超出步数文案（P1，最终报告前修）**：见 §1；按最终 500 应为 313–332 步（或明确快照口径 252–271）。
2. **PPO s42 正常退出/runner 连续性（监控 P0-next）**：当前快照止于 step439，尚无 `ppo s42 ->`/GRPO s42 行；**下一次同步必须确认 PPO 正常退出且 GRPO 已开始**。若 PPO 到 500 后 `ppo s42 ->` 缺失、或 GRPO 未启动，则 runner 可能因 `set -euo pipefail` 被 PPO 非零退出阻断，立即报执行级异常（不是 PPO 方法结论）。
3. **BC data 路径（P1）**：full log 显示 `build_bc_data.py --pairs dpo_pairs_06b.jsonl`（2655）生成了 `bc_06b.jsonl`；虽然 BC 复用 adapter、不重训，但 full 后重算 ledger 时 `--bc-data` 仍可能引用旧 bc 数据。重算 ledger 时应确认 BC 数据来源，或说明 BC 复用不参与生成 token 计数。
4. **DPO dev/eval 不一致（P1）**：full DPO s42 record best_dev .2133（step25），而 gate/full 对外 D1 eval 为 .16；full 报告需解释/统一，不能把 .2133 当 D1。
5. **PPO 根因（P1，full 后）**：仅凭 raw 数据不能判定 implementation bug vs 超参/长跑不稳定；先标 provisional implementation-unstable/degenerate，full 后做 KL/ref、value head、entropy、length、500 步稳定性诊断；不重跑 PPO 500、不改 gate/PRIMARY。PPO s43 若跑满 500 记录额外 deviation，不进统计。
6. **E-once / profile**：E 仍未评；PPO E 只作 appendix invalid；不得为 PPO 单独重评 E；E 主分析不含 PPO。
7. **其他**：runs_index 目前无 per-arm 条目，full 完成后追加（含 PPO invalid）；DAPO/GRPO primary、LOO/abstention 仍按计划；预算按 PPO 额外步数/s43 决策更新，但主方法 2 seed 不砍。

## 4. 结论

- **告警成立；raw evidence 已可复核；deviation 起始步已按 raw log 修正为 168/170/187；PPO s43 diagnostic-only 已预注册；ledger/raw log 工件已修。**
- **full 继续/不重启**：合理；PPO 结果整体 exclusion 不影响 primary DAPO/GRPO。
- **本次核验结论：通过（证据/处理）；附 P1 文案与下一次同步必须确认 PPO 正常退出/GRPO 启动。**
- 本角色未跑 GPU、未启动/重启 full；task-78 保持 in_progress。
