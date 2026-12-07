# PPO raw evidence 复核 / stop-rule & 隔离审计（task-75，2026-12-04 06:45）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：`reviews/full_monitoring/20261204_0625/`（PPO s42 log、DPO s42 record、full log）、commit 4db3081/6ac84b1、`FULL_LAUNCH_20261204.md`、`VERSIONS_MANIFEST.full.alert`
- 结论：**raw evidence 支持 PPO 退化；但发现 2 个新 P0：deviation 起始步记录不准确、full 的 equal-token ledger 仍用旧 2655 DPO pairs**。PPO 隔离文档已记录，但执行侧仍需保持。

## 0. 独立复算 PPO 退化

从 `ppo_s42_train_log.jsonl`（439 行，step 1–439）独立复算：

```text
EOS=0 连续≥10 首次：step 170
reward=0 连续≥10 首次：step 168
KL>0.2 连续≥10 首次：step 187
最后一条：step439, reward .75, eos 0, trunc 1, KL 1.09
```

结论：PPO 在 **step≈168–187** 已触发 PREREG §7（reward0/EOS0≥10、KL>0.2），不是告警文字写的“step≈350–435 后”。PPO 退化成立，PPO 结果不能作方法结论。

## 1. P0-1：协议偏离记录起始步不准确

- `FULL_LAUNCH_20261204.md` 协议偏离段写 `step≈350–435 后出现 ...`；`VERSIONS.full.alert` 也只写 step≈435。
- 实际首次停止条件在 **step 168（reward0）/170（EOS0）/187（KL>0.2）**；PPO 继续到 step439，超出约 250–270 步。
- 期望：修正 deviation 记录为“约 step168/170/187 首次触发，PPO 继续至 500”，保留原始 log；不要缩小 deviation 范围。 
- 影响：最终报告若照抄“350–435”会低估协议偏离；必须按 raw log 修正。

## 2. P0-2：equal-token ledger 仍用旧 DPO pairs（2655）

- `run_rl_full.sh:83` 运行 `equal_token_ledger.py --pairs "$DATA/dpo_pairs_06b.jsonl"`；这是旧 B 全量 2655 对。
- 但 DPO full 配置 `dpo_06b_full.yaml:4` 和 DPO s42 record 显示 `pairs=503`（band pairs）。
- 结果：ledger 的 DPO offline generated tokens 将按 2655 对统计，**与 DPO 实际训练用 503 不一致**；equal generated-token 主口径失真（DPO 成本被高估约 5x）。
- 期望：full 结束后用 `dpo_pairs_06b_band.jsonl`（503/0866）重算 ledger；把 runner 改为 band pairs；报告注明 DPO 数据生成与训练同源（band）。不重启 full，只修 ledger/元数据。
- 影响：full 主表 equal-token 比较若直接用旧 ledger，会高估 DPO 成本，影响 fairness/结论；必须修。

## 3. PPO 隔离/seed43 状态

- `FULL_LAUNCH` 已记录：PPO s42/s43 均 `implementation unstable/degenerate`；不参与 primary/secondary 方法结论、不算 PPO CI/排名、不写 PPO 方法失败/有效；E 若评 PPO 仅 appendix invalid。
- `VERSIONS.full.alert`/`protocol_deviation`/`ppo_s43_decision` 已记录；runs/index 有 full_launch。
- **seed43 diagnostic-only 决策已记录**，但 `run_rl_full.sh` 仍会把 seed43 跑满 500 步；这会重复 stop-rule 偏离且浪费 primary/LOO 预算。若无法只跳过 PPO arm，需：
  - 在记录中明确 seed43 也是 protocol deviation；
  - 或优先在 seed43 首次 10 步触发时终止/跳过（需编排支持）； 
  - 若继续跑，只可作 diagnostic，不能参与 PPO 统计/不能替换 s42。
- PPO s42 当前 step439，仍未完成；E 未评；DPO s42 已完成（pairs=503）；GRPO/DAPO 未开始；primary 未受影响。

## 4. 其他 P1

- full log snapshot 只到 step439；需继续收 PPO s42 结束/record 和 seed43 状态；raw evidence 已回传，后续监控可复算。
- 协议偏离应同时在 `VERSIONS.full`/`FULL_LAUNCH`/最终报告三处一致；当前 `VERSIONS` alert 只写 step≈435，需按 P0-1 修正。
- DPO s42 record `steps=62`、pairs=503、best_dev_acc=.2133；可作为 DPO full seed42 证据；与 gate DPO 不同（full band pairs）。
- PPO s42/s43 不能用于 E 主分析；E 只评一次不变。

## 5. 结论

- **PPO 退化告警成立；PPO 隔离文档已记录，但执行侧 seed43 仍需处理**。
- **P0-1**：deviation 首次触发步应改为 step168/170/187，不是350–435。
- **P0-2**：equal-token ledger 仍用旧 2655 pairs，必须改用 band 503 重算；否则 full 的 equal-token 公平性失真。
- 建议：full 继续 primary；PPO s42 收尾后若无法跳过 s43，记录额外 deviation；不要用 PPO 做方法结论；full 完成后修 ledger 再汇总。
- task-75 保持 in_progress；未跑 GPU。

**处理意见：可继续 full（不重启），但必须先记录 P0-1/P0-2 并修正 ledger；PPO s43 尽量跳过，不能跳过则标注额外的 stop-rule deviation。**
