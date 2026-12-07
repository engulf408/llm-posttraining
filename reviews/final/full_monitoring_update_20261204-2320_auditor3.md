# Full 监控更新：KL0 s43 unplanned diagnostic 记录核验（auditor3 / task-78，2026-12-04 23:20）

- 只读、未跑 GPU、未操作 full；HEAD `ba5fec5`（`docs(full): record unplanned KL0 s43 diagnostic`）；launch tag `rl-v23.9=52badc0` / gate source `rl-v23.8=7bfe04f`；原 full 已 kill，resume PID 1334678 运行中；E 未评。
- 对象：commit ba5fec5（及 3882c22/05e523f/3881179）、FULL_LAUNCH/VERSIONS/runs_index、`run_rl_full_resume.sh`。

## 1. KL0 s43 处理核验（P0 已按条件记录）

- `run_rl_full_resume.sh` 的 for-loop 包含 `grpo 43`、`grpo_kl0 43`、`dapo 43`；因 for-loop 已解析，无法单跳过 KL0 s43。
- Lead 已在 commit ba5fec5 记录：
  - `FULL_LAUNCH`：KL0 s43 = 计划外 arm；不进 E/primary/secondary/控制臂统计；仅 diagnostic；计入 actual GPU h；不停止 resume、不重跑/替换；
  - `VERSIONS.full.unplanned_arms`：`grpo_kl0 s43 (diagnostic only; not evaluated by E; record extra protocol deviation)`；
  - `runs_index`：`grpo_kl0_06b_full_s43_52badc0`，status `unplanned_diagnostic`，`included_in_analysis=false`。
- 与冻结计划一致（控制臂仅 seed42；`run_rl_eval.sh:48-49` 跳过 control seed≠42，E 不会评测 KL0 s43）。
- 结论：**该 P0 已按条件关闭（记录+排除+预算计入）**；剩余为执行/预算成本，不是科学性错误。若后续报告误用 KL0 s43 数据，则升级为 P0。

## 2. 事故/resume 状态（已核/待核）

- 已核：PPO s43 partial 312 行，last step312，eos0/trunc1/KL .636，elapsed9890s，无 NaN；原 full/PPO killed；runs_index 原 full status=`hung_killed/superseded_by_resume`，PPO s43 status=`incomplete/hung/invalid`；resume PID 1334678、resume script commit 3881179；VERSIONS incident/resume metadata 齐。
- 待核（下一次同步）：Lead 报 resume 已启动 GRPO s43 step1/250，但本地尚无 resume log/GRPO s43 record；需同步：
  1. `/workspace/logs/rl_full/run_rl_full_resume_v239.log` tail（GRPO s43 step/记录）；
  2. GRPO s43 `train_record`/log；
  3. E_EVAL_DONE 状态（当前未评）；
  4. actual GPU h（含 3h33m hang + KL0 s43）。
- `reviews/full_monitoring/20261204_2312_hang/run_rl_full_v239.log` 仍被 `*.log` ignore；resume log 也未入库；请 force-add 或同步 tail（P1）。

## 3. 后续风险/P1

1. **GRPO s43 进度/记录**：确认 step 推进、无 NaN/hang；完成后 GRPO s43 record/log 入库；DAPO s43 随后。
2. **KL0 s43**：仍会消耗 ~250 步（计入预算），但必须保持 included_in_analysis=false；最终报告不得用其训练/E 数据（E 也不评）。
3. **E once**：resume 末尾调用 run_rl_eval，E 只评一次；PPO 不在 METHODS；E 尚未评；PPO E 不存在（skip）。
4. **LOO/abstention**：不在 resume 脚本；需后续单独运行，别遗漏。
5. **BC/ledger**：resume ledger 用 band 503；`--bc-data` 与 BC 构建仍为旧 2655 口径，需说明。
6. **DPO dev/eval**：DPO s42/s43 best_dev .2133/.2533 vs D1 eval 口径；final report 需统一解释。
7. **PPO 根因**：s42 退化 + s43 挂死均 invalid；hang 原因未知，full 后诊断；不重跑500、不改 gate/primary。
8. **Provenance**：final 报告写 launch tag 52badc0 / resume commit 3881179 / resume PID 1334678 / gate source 7bfe04f。
9. **预算**：hang 3h33m + KL0 s43 ~250 步；actual GPU h 更新，cap100h 监控；主方法2seed不砍。

## 4. 判定

- **KL0 s43 unplanned diagnostic 记录：通过（条件关闭）。**
- **PPO s43 hang/skip：通过。**
- **resume GRPO s43 启动**：Lead 报已启动，待本地 resume log/record 同步核验；目前无新 P0。
- full 未停；E 未评；本角色未跑 GPU、未操作 full；task-78 保持 in_progress。
