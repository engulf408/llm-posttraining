# Resume 监控：KL0 s43 计划外 diagnostic（2026-12-04 23:22）

- 审核人：项目架构师 / architect（task-77 持续工件职责；**只读**、未跑 GPU、未操作 full）
- 时间：2026-12-04 23:22（Asia/Shanghai）
- 快照：`HEAD=ba5fec5`（`docs(full): record unplanned KL0 s43 diagnostic`）；worktree 仅 untracked 评审；launch tag `rl-v23.9=52badc0` 未移动；resume PID 1334678 记录；full 未停。
- 关联：`run_rl_full_resume.sh`、`FULL_LAUNCH_20261204.md` KL0 s43 段、`VERSIONS.full.unplanned_arms`、`runs_index`。

## 0. 结论

**KL0 s43 = 计划外 diagnostic 的记录已到位**：FULL_LAUNCH/VERSIONS/runs_index 均标记 unplanned、included_in_analysis=false；`run_rl_eval.sh` 的 controls 规则会跳过 control seed≠42，因此 E/primary/secondary/control 统计不含 KL0 s43。**但 equal-token ledger 会扫描全部 run 目录，默认包含 KL0 s43**；若 ledger 用于 equal-token 比较，需要过滤/单独标注（P0）。resume 的实际 GRPO/KL0/DAPO s43 完成度和 ledger/E 结果仍未同步。

## 1. 已核通过

| 项 | 证据 |
|---|---|
| KL0 s43 计划外记录 | `FULL_LAUNCH` 新增“KL0 s43 计划外记录”：不进 E/primary/secondary/控制臂统计，仅 diagnostic，预算计入 actual GPU h；不停止 resume、不重跑/替换 ✅ |
| VERSIONS | `full.unplanned_arms="grpo_kl0 s43 (diagnostic only; not evaluated by E; record extra protocol deviation)"`；`resume_status=running`、`resume_pid=1334678`、`resume_script_commit=3881179` ✅ |
| runs_index | `grpo_kl0_06b_full_s43_52badc0`：kind=arm、status=unplanned_diagnostic、`included_in_analysis=false`、note 说明 control 仅 seed42 ✅ |
| E 排除 | `run_rl_eval.sh:34/48` `CONTROLS="grpo_kl0 grpo_ds_control"`，seed≠42 时 `continue`；resume 的 E 调用虽包含 grpo_kl0 method，但 s43 会被跳过 → KL0 s43 不进 E ✅ |
| E once | `run_rl_eval.sh` 有 `E_EVAL_DONE` marker guard；resume 只调用一次 ✅ |
| 事故/PPO 账目 | full_launch 已改 `hung_killed/superseded_by_resume`；PPO s43 改 `incomplete/hung/invalid`（partial 312），hang full log 已 tracked ✅ |

## 2. 当前 P0/P1

### P0（统计/工件一致性）

1. **equal-token ledger 会包含 KL0 s43**：`equal_token_ledger.py` 用 `runs.iterdir()` 扫描所有带 `train_record.json` 的目录；KL0 s43 完成后会进入 ledger（目前脚本无 exclusion）。若 ledger 是“equal-token 方法比较”数据，必须排除/单独标记 unplanned KL0 s43；若用于“actual GPU/token 审计”，保留但需明确“不计入方法比较”。请在 full 报告/ledger 输出中定口径。
2. **resume 结果尚未同步**：GRPO s43 已启动（Lead），但本地无 resume 日志、GRPO/KL0/DAPO s43 records、ledger、E marker/结果；需下一次同步核：三 arm 完成、band503 ledger、E once、PPO 未进 eval。

### P1

1. `runs_index` KL0 s43 条目缺 record/log/steps（完成后补）；建议给 `grpo_06b_full_s43` 等 resume arm 也补 record/log。
2. resume 脚本硬编码 `"grpo_kl0 43"`，与冻结设计“control 仅 seed42”冲突；虽然已记录 unplanned，但脚本无 skip/idempotency，后续重跑会重复/覆盖；建议加 skip 或从 loop 移除（本次不重跑）。
3. budget 需分两段：原 PID 1060586 至 hang + resume PID 1334678；KL0 s43 额外算力计入 actual，不进入方法比较。
4. KL0 s43 的 E 文件不存在属预期；`aggregate_v23.py` 只读 eval 目录，因此不会混入（已核 eval controls 规则）。
5. full 报告需明确 PPO s42/s43 invalid、KL0 s43 unplanned diagnostic，均不进方法结论。

## 3. 结论

- **KL0 s43 的“计划外、仅 diagnostic、不进 E/统计”记录已通过**；E 的 controls skip 规则保证 KL0 s43 不进 E；runs_index 标 `included_in_analysis=false`。
- **待办 P0**：确认 equal-token ledger 对 KL0 s43 的口径（排除/标注）；resume 三 arm + ledger/E 结果待同步。
- full 未停；launch tag/PID 未变；resume 连续性待下一次证据；task-77 保持 in_progress。本轮未跑 GPU、未操作 full。
