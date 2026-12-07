# Full 事故/Resume 连续性核验（PPO s43 hung → resume，2026-12-04 23:15）

- 审核人：项目架构师 / architect（task-77 持续工件职责；**只读**、未跑 GPU、未操作 full）
- 时间：2026-12-04 23:15（Asia/Shanghai）
- 快照：`HEAD=3881179`（`fix(full): stop hung PPO s43 and resume missing s43 arms`）；worktree 仅 untracked 评审文件；`launch tag rl-v23.9=52badc0` 未移动；原 full PID 1060586 已 kill；resume PID 1334678（VERSIONS/runs_index 记录）；full 状态 running_resume。
- 关联：`FULL_LAUNCH_20261204.md` §“23:12 PPO s43 挂死 + resume”、`reviews/full_monitoring/20261204_2312_hang/`、`run_rl_full_resume.sh`。

## 0. 结论

**事故证据与 resume 脚本主体成立；runner 连续性可核到“原 full 在 PPO s43 挂死 → 保存 partial log → resume 跳过 PPO、从 GRPO s43 继续”；但 resume 进程/三 arm 的实际进度、最终 ledger/E 还未落到本地证据，且 runs_index/PPO s43 状态仍按“运行中”记录，存在 P0 记录/工件缺口。**

## 1. 事故证据核验

| 项 | 结果 |
|---|---|
| 挂死点 | `ppo_s43_train_log_partial.jsonl` **312 行，step1→312**，最后 step312 eos=0/trunc=1/KL=.636；与 Lead “step312 后无进展”一致 ✅ |
| 原 full log | `reviews/full_monitoring/20261204_2312_hang/run_rl_full_v239.log` 730 行；transition 链到 `dpo s43 ->`，随后 PPO s43 step 行到 step310；**无 `ppo s43 ->`**，说明 PPO s43 未退出；full 日志可证明挂死前链路 ✅ |
| kill/resume 记录 | `FULL_LAUNCH`/VERSIONS：原 PID 1060586 kill、resume PID 1334678、skip PPO、GRPO/KL0/DAPO s43、band503 ledger、E once；均记录 ✅ |
| 证据入库 | PPO s43 partial log 已 tracked；**hang full log `20261204_2312_hang/run_rl_full_v239.log` 未被 git 跟踪**（`.log` ignore；`git ls-files` 只有 partial log）→ 需 force-add（P1） |

## 2. Resume 脚本/连续性核验

`run_rl_full_resume.sh`（新脚本）核验：

- 先跑 `check_gate_contract.py`（tag rl-v23.8 / commit 7bfe04f / pairs 0866 / B_band 04c8）→ provenance 不因 resume 漂移 ✅；
- 只跑 **GRPO s43 / GRPO KL0 s43 / DAPO s43**；不重跑 s42/DPO s43/PPO；save_dir 分别为 `*_06b_full_s43`，与已完成 arm 不冲突 ✅；
- ledger 显式用 `dpo_pairs_06b_band.jsonl`（503），输出 `equal_token_ledger_band503.json` ✅；
- E 调用 `METHODS="sft bc dpo grpo grpo_kl0 grpo_ds_control dapo"`（**PPO 排除**），且 `run_rl_eval.sh` 有 `E_EVAL_DONE` marker guard（已有则拒绝重复 E）✅；
- resume 不重跑已完成 arm，避免覆盖；但脚本**没有“arm 已存在则跳过”的 idempotency**（首次 resume 没问题；若 resume 再重跑会重训，P1）。

**连续性结论**：原 full transition 链（dpo s42→ppo s42→grpo s42→grpo_kl0 s42→grpo_ds_control s42→dapo s42→dpo s43）完整；PPO s43 挂死后 resume 重新从缺失 s43 arm 开始，launch tag/out 不变，属于“同一次 full 的分段执行”。**resume PID/日志已记录，但本地尚无 resume 完成/arm 结果，实际 GRPO/KL0/DAPO s43 是否跑完、ledger/E 是否成功需下一次同步。**

## 3. P0（记录/工件，下一次同步前修正）

1. **`runs_index` 的 full_launch 仍写 `status=running` + PID 1060586**（已 kill）；应改为 `hung_killed / superseded_by_resume`，保留 PID/log/out，并补 `resume_pid=1334678`。否则“原 full 仍在运行”与事实矛盾。
2. **PPO s43 arm 仍写 `status="running (degraded/invalid snapshot)"` + snapshot_steps=167**；实际已 kill（partial 312 行）。应改为 `incomplete/hung/invalid`，补 partial 312 行、最后 step312 指标、`partial_log` 路径、`record=pending/invalid`；不得写成正常 running。
3. **hang full log 未入库**：`20261204_2312_hang/run_rl_full_v239.log` 需 `git add -f`（或与 partial log 一起提交），否则事故前链路只在本地。
4. **resume 结果未同步**：需要 resume 日志/三条 s43 arm 的 train_record/runs_index 更新、ledger 输出、E marker/eval 结果；确认 E 只评一次、PPO 未进 eval。
5. **VERSIONS/runs_index 应记录两段 PID**：原 1060586（kill）+ resume 1334678（running）与 incident 描述；VERSIONS 已有 `resume_pid/incident`，runs_index 需一致。

## 4. P1

1. `run_rl_full_resume.sh` 无 arm 存在性检查/idempotency；若 resume 中断后重跑，会重训 GRPO/KL0/DAPO s43 并可能覆盖；建议加“已完成则 skip”或显式 `RESUME_ONLY`。
2. E-once 已由 `run_rl_eval.sh` 的 `E_EVAL_DONE` guard 保护；但 resume 在 ledger 后才跑 E，若 ledger 失败会阻止 E（可接受，需记录）。
3. `runs_index` resume 条目可补 `launch_tag/commit`、`start_time`、`skipped=ppo_s43`。
4. PPO s43 partial 312 行应作为 invalid appendix 证据；full 最终报告需写明“PPO s42/s43 均 invalid，PPO 只 appendix”。
5. 预算/时长：原段 1060586 vs resume 段 1334678 的 GPU h 需分别记录，避免 100h cap 误算。
6. full 结束后 band503 ledger 覆盖旧 ledger；旧 ledger/partial 不得与新 ledger 混用。

## 5. 结论

- **事故处理与 resume 脚本方向正确**：kill hung full、保存 partial log、跳过 PPO、从 GRPO s43 继续、band503 ledger、E once；launch tag/out 未变，已完成 arm 不被重跑。
- **当前有 P0 记录/工件缺口**（full_launch 状态、PPO s43 状态仍 running、hang full log 未入库、resume 结果未同步），在 full 最终报告前必须修正。
- **resume 实际连续性/完成度待下一次同步**：GRPO s43、KL0 s43、DAPO s43 + ledger + E。本轮未跑 GPU、未操作 full；task-77 保持 in_progress。
