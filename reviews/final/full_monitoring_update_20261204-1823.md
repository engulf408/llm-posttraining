# Full 监控更新（2026-12-04 18:23，commit 122232a）

- 审计人：`auditor2`（只读；未跑 GPU）
- 当前：full 未停；E 未评；DAPO s42 完成，DPO s43 完成，PPO s43 退化，GRPO/DAPO s43 未开始。
- 结论：**无新的 primary P0，继续 full；1 个 P1 记录不一致需修。**

## 1. 状态核验

| 臂 | 状态 | 证据/含义 |
|---|---|---|
| DAPO s42 | **healthy**：250 步；reward .4476；eos_last20 .975；trunc .025；KL0；DS/overlong 生效 | 单 seed，不能写显著；等 s43/E |
| DPO s43 | 完成：62 步早停；best_dev .2533 | DPO 是 secondary；best checkpoint 口径仍需与 s42 一致报告 |
| PPO s43 | 退化：step165 eos0/trunc1/KL>0.27 | extra protocol deviation；invalid/diagnostic；不进 primary/secondary |
| GRPO s42 | 已完成（此前 eos_last20 .93125） | 等 s43/E 才谈 DAPO vs GRPO |
| GRPO/DAPO s43 | 未开始 | primary 等待 |
| E | 未评 | E 只评一次；PPO E 仅 appendix invalid |

- full 未停；commit 122232a 仅 docs/VERSIONS/runs_index/evidence，无训练代码改动；不影响 running primary。
- PPO s42/s43 均 invalid；PPO 方法结论不成立；预算额外 PPO 步数记录，不砍主方法 2 seed。
- ledger 仍是 running 旧快照（旧 2655 pairs）；full 后必须用 band 503 重算，不能直接使用旧 ledger。

## 2. P1：PPO deviation 起点记录不一致

- `FULL_LAUNCH`/此前 P0 修正：reward 168、EOS 170、KL>0.2 连续 10 步 187；
- 当前 `VERSIONS.full.alert`/protocol_deviation 又写 **KL>0.2 单步首步 64**（峰值 90）与 168/170 并列；
- 若 PREREG §7 的 KL 是“单步 >0.2”则首个违规是 step64；若是“连续 ≥10 步”才是 187。
- 最终报告必须写清口径与首步（或同时列“单步首步 64 / 连续首步 187”）；不能同时用 64/168/170/187 混写。PPO invalid 不影响 primary，但 protocol deviation 记录要一致。

## 3. 继续审计清单

1. 等 GRPO s43/DAPO s43；DAPO vs GRPO 必须 2 seed + E + MDE/CI，gate 的 22/20 不当 primary。
2. E 只评一次；不因 PPO 退化重评/挑 checkpoint；PPO E 只 appendix invalid。
3. full 结束后用 `dpo_pairs_06b_band.jsonl`（503/sha 0866…）重算 equal-token ledger，覆盖旧 2655 版本；报告写 pairs 来源。
4. PPO s42/s43 标 `implementation unstable/protocol deviation`，不进统计；PPO 不写“方法失败/有效”。
5. DPO s42/s43 用 best_dev 一致口径；DPO secondary，不改 primary。
6. 预算 actual 计入 PPO 额外步数（s42 约 250–270 步；s43 再超）；主方法 2 seed 不砍。
7. 最终报告结论边界：DAPO s42 healthy 只是单 seed；DAPO vs GRPO 等 s43/E；gate 仅是放行信号。

## 4. 当前判断

**继续 full；无 primary P0。** DAPO s42 healthy 是正面信号但不能下结论；PPO 已隔离；等待 GRPO/DAPO s43 + E 后再做 primary 审计。P1：统一 PPO KL deviation 首步口径。
