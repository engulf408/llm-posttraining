# Full 进度复核（task-75，2026-12-04 18:30）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 证据：`reviews/full_monitoring/20261204_1822/`（DAPO s42、DPO s43、PPO s43 snapshot、full log）、commit 122232a
- 结论：**DAPO s42/DPO s43 记录正常；PPO s43 退化成立但“首次触发步”记录不准确（新 P0）**。full 未停/未重启，E 未评。

## 0. 已核
- **DAPO s42 完成**：250 步，`reward_mean=.44756`、`eos_rate_last20=.975`、`trunc_rate_last20=.025`、`last_kl=0`、`dapo_dynamic_sampling/overlong_shaping/token_level=true`；`overlong_penalized_total=1129`/EOS=674；无 NaN；与 Lead 数字一致。
- **DPO s43 完成**：62 步、pairs=503、`best_dev_acc=.25333`、best_step=50、margin_last20=.45625、replay=.821、无 NaN；与 Lead 一致。
- **PPO s43 退化**：snapshot 167 行（step1–167），step165 eos0/trunc1/KL .2715；与告警方向一致，PPO 仍应 implementation unstable/invalid。
- full 未停；本地 `outputs/rl_full` 为空；E 未评；GRPO/DAPO s43 未开始。

## P0：PPO s43 首次联合停止条件记录不准确

Lead 记录写“PPO s43 再次退化 step165”；但按 PREREG §7 单步/窗口条件，从 snapshot 独立复算：
```text
EOS=0 连续≥10 首次窗口：84→93（触发 step93）
KL>0.2 单步首次：step118=0.3804
reward=0 连续≥10：未出现（reward 偶发 .25/.5）
```
因此 PPO s43 的额外 deviation 首次触发应写 **step93（EOS）/step118（KL）**，不是 step165；继续到 167 已超约 49–74 步，若跑满 500 超更多。

- 影响：FULL_LAUNCH/VERSIONS 若只写 step165，会再次低估 deviation；最终报告不能引用错误起始步。
- 期望：将 PPO s43 额外 deviation 的首次触发修正为 step93/118（raw snapshot 167 行），保留 step165 作为“记录时观察点”而非首次触发；PPO s43 仍 invalid/diagnostic only，不进统计。
- 无需重启 full；仅修记录。

## P1

1. full 结束后仍须用 band 503 重算/覆盖 equal-token ledger；server 旧快照旧 2655 不可用。
2. PPO s42/s43 均排除 primary/secondary/CI；E 若评 PPO 仅 appendix invalid。
3. full 尚未完成；GRPO/DAPO s43、LOO、abstention、E 都未执行；不得写 DAPO 显著。
4. PPO s43 若继续跑满 500，需在最终 deviation 记录中补“step93/118 首触发→500”的实际长度；若编排可停，建议只停 PPO arm，不重启 full。

## 结论

**本轮无新 P0 之外，PPO s43 首触发步记录需修正（P0）**；DAPO s42/DPO s43 证据正常，full 继续、PPO 隔离不变。task-75 保持 in_progress。
