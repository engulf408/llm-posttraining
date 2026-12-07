# Full 事故/resume 审计（2026-12-04 23:13，commit 3881179）

- 审计人：`auditor2`（只读；未跑 GPU）
- 事故：PPO s43 在 step312/500 后挂死约 3h33m；原 full PID 1060586 停止；resume PID 1334678。
- Resume：skip PPO，补 GRPO s43 / GRPO+KL0 s43 / DAPO s43，然后 band-503 ledger + E once。
- 结论：**无 primary P0，resume 可继续；PPO 全部 invalid，不参与方法结论。**

## 1. 状态

| 臂 | 状态 | 说明 |
|---|---|---|
| DAPO s42 | 完成 healthy：250 步；reward .4476；eos_last20 .975；trunc .025；KL0 | **单 seed**，不能写显著；等 s43/E |
| DPO s42/s43 | 完成；s43 best_dev .2533 | secondary；best 口径一致报告 |
| GRPO s42 | 完成：eos_last20 .93125；reward .455；KL .0042 | 等 s43/E |
| GRPO+KL0 s42 | 完成 | 控制 1 seed；s43 不跑（符合计划） |
| PPO s42 | 完成但 degraded/invalid | 不进统计/结论 |
| PPO s43 | 挂死 step312，incomplete + invalid | partial log 保存；extra protocol deviation；diagnostic only |
| GRPO/DAPO s43 | resume 中 | primary 等待 |
| E | 未评 | E 只评一次；PPO 不评/或 appendix invalid |

## 2. 已核 resume 逻辑

- `run_rl_full_resume.sh` 只补 `grpo 43`、`grpo_kl0 43`、`dapo 43`；不重跑已完成 s42/DPO s43，不跑 PPO。
- 先 `check_gate_contract`（gate tag rl-v23.8/7bfe04f、pairs 0866、B_band 04c8、dirty guard）。
- ledger 明确用 `dpo_pairs_06b_band.jsonl`（503）→ `equal_token_ledger_band503.json`；不再用旧 2655。
- E eval 方法排除 PPO；E once；PPO 仅 appendix invalid。
- 原 full 停、resume 用新 PID；未改训练代码/未改 primary。

## 3. 剩余 P1（不阻塞 resume，但最终报告必须处理）

1. **PPO deviation 记录仍可能混用单步/窗口口径**：`FULL_LAUNCH` 有 168/170/187 与 step64/93/118 等多处；最终报告必须写清“单步首触发 vs 连续≥10 窗口首触发”，不能混写。PPO invalid 不影响 primary，但协议记录要一致。
2. **PPO s43 partial log** 与 s42 log 分开放；最终报告只作 appendix，不参与 CI/排名。
3. **PPO 挂死 3h33m** 计入 budget actual；resume 后总预算/时间记录，主方法 2 seed 不砍。
4. **E 只评一次**：resume 脚本调用 `run_rl_eval.sh` 前确认没有旧 E marker；PPO 不评。
5. **ledger band503** 必须覆盖旧 ledger；旧 2655 只保留为错误版本，不用于 fairness。
6. DAPO s42 healthy 只是单 seed；DAPO vs GRPO 必须等 s43 + E + MDE/CI，gate 22/20 不当 primary。

## 4. 当前判断

**继续 resume；无 primary P0。** PPO 全部 invalid，不写失败/有效；DAPO s42 healthy 是正面信号但不下结论；等 GRPO/DAPO s43 + E 后再做 primary 审计。E 只评一次、ledger band503、PPO appendix 三条是后续必核。
