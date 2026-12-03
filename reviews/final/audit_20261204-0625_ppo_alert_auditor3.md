# PPO seed42 full 退化告警：auditor3 独立核验（2026-12-04 06:25）

- 核验人：**auditor3（task-78 持续角色）**；只读、未跑 GPU、未启动/重启 full。
- 快照：HEAD `81488e9`（`docs(full): alert PPO seed42 degeneration`）；tag `rl-v23.9=52badc0`（launch）、`rl-v23.8=7bfe04f`（gate source）；full 运行中（Lead 报 PID 1060586，log `/workspace/logs/rl_full/run_rl_full_v239.log`）；**本地无 full raw log/train_record**；E 未评；worktree 仅同行评审 untracked。
- 对象：`reviews/final/full_alert_ppo_20261204_0622.md`、auditor 0630、auditor2 0622 countersign、PREREG §7、PPO full config、run_rl_full 顺序。

> ## 结论：**有条件通过（告警方向成立；full 继续 primary 可接受，但必须补 3 个 P0 处理）**
> PPO seed42 在 full 500 步中出现严重退化，**不是“PPO 弱 baseline”可覆盖的现象**；若告警数值属实，已触发 PREREG §7 停止条件。**建议 full 继续用于 primary DAPO/GRPO 可以接受，但必须：① 记录“停止规则偏离”；② PPO 结果整体标注 implementation-unstable/degenerate、排除出方法结论；③ PPO seed43 不得作为正常 500 步臂再跑（跳过/首次触发即停，或仅 diagnostic），否则偏离扩大。**
> 另：告警数值目前只有文本、无 server raw log/record，**本地无法独立复算**；final report 前必须回传 PPO train_log/record 与 full log tail（P0 证据）。

---

## 1. 告警内容与可核性

- 告警称 PPO seed42 step≈435/500，近 150 步：reward≈0（偶发 .25/.50）、eos=0、trunc=1、KL≈0.64–1.15、clipfrac≈0、value_loss 0.01–0.03、EV 多为负。
- 若属实：PPO 策略几乎全部生成到 512 token 上限、无 EOS、reward 接近 0、KL 远高于 gate 40 步水平 → **degenerate/collapse**，不是 normal weak baseline。
- **证据缺口（P0 for final report）**：本地仓库只有告警 md 文本，没有 PPO seed42 `train_log.jsonl`/`train_record.json`，也没有 full raw log；上述数值无法独立复算。需要 Lead/执行侧同步训练 log tail、PPO train_record、step→EOS/trunc/KL/reward/长度趋势，并保留 evidence hash/路径，才能把 alert 作为 final report 的正式证据。

## 2. 协议层：告警已触发 PREREG §7 停止规则

PREREG §7（`reports/PREREGISTRATION_RL_20261202.md:100-106`）：

```text
- reward 恒 0 或 EOS=0 连续 ≥10 步；
- KL>0.2 或 NaN/Inf；
...
```

告警的 last ~150 步 eos=0/reward≈0/KL 0.64–1.15 已**远超**这两条。若继续把 PPO seed42 跑到 500 步，属于**预注册停止规则的偏离**（不是“正常 full 流程”）。

- 继续 full 的合理理由：PPO 是 secondary baseline；primary=DAPO vs GRPO；DPO 已完成、PPO 接近结束；停整个 full 会浪费已完成算力，且不会让 primary 更干净。
- 但必须把它作为 **documented protocol deviation** 记录在 `FULL_LAUNCH`/VERSIONS `full.alert`/最终报告（Lead 决策、时间、原因、影响范围）；**不能静默继续**，也不能因此改 PREREG/停止规则。
- 最佳实践仍是**只停/跳过 PPO arm**（seed42 若尚未结束、seed43），保留 DPO/GRPO/DAPO；若当前 shell 仍只能整进程停，则继续 full，但按上述 deviation 记录，并把 PPO 全部标 invalid。

## 3. P0 处理条件（缺一不可）

1. **记录停止规则偏离**：`FULL_LAUNCH`/`VERSIONS.full`/最终 full 报告写明：PPO seed42 在 step≈435（或更早）触发 §7（reward 0/EOS 0 ≥10 步、KL>0.2），Lead 决定继续 full 以保 primary；PPO 数据仅 diagnostic。保留原始 log、不删、不改预注册。
2. **PPO seed43 不得作为正常 500 步臂再跑**：优先跳过/不启动；若无法精细跳过、只能随 full 继续，须在首次触发 §7 时终止/跳过并记录缺失（不能等跑满 500）；若跑，只能算 completeness/diagnostic，**不得替代 seed42、不得混入方法统计**。若跳过，更新 run 数/预算说明（主方法 2 seed 不砍）。
3. **PPO 全部结果排除出方法结论**：PPO D1/E/EOS/trunc/KL 只作 **implementation-unstable/degenerate diagnostic**；不计算 PPO 方法 CI/排名，不写“PPO 方法失败”或“PPO 有效/优于 SFT”；若 E 仍评 PPO，结果放 appendix 并标 invalid，不做 checkpoint 挑选、不单独重评 E。
4. **E 只评一次不变**：不得因 PPO 退化重跑 E/重选 PPO；E 主分析仍只 SFT/BC/DPO/GRPO+controls/DAPO（PPO 仅附录）。
5. **不改 gate/PREREG/主指标，不中途改代码/超参、不重跑 PPO 500**；根因诊断（KL/ref、value head、长度、entropy、梯度、40 vs 500 步差异）放到 full 结束后，最多做单独小 diagnostic，另行 sign-off。
6. **记录 40-step gate 局限**：gate PPO eos_last20=.5375/46 checks PASS 不能预测 500 步长跑稳定；这是 gate 局限，不是改判据的理由，也不是“PPO 方法失败”的证据。

## 4. 与同行意见的差异

- **auditor 0630**：正确指出 §7 停止规则违反、PPO 需降级、seed43 不应跑 500；我同意其 P0-1/P0-2/P0-3。若只能整进程停，其“继续 full 但记录 deviation”是可接受兜底。
- **auditor2 countersign**：同意“full 继续 + PPO 降级、排除方法结论”，但其未把“§7 停止规则偏离”和“seed43 不应正常跑 500”写成 P0；这两点需补，否则 full 结果会被质疑“protocol violation 未记录”。
- 我的独立结论：**有条件通过**——告警方向正确、full 继续 primary 可接受；条件是上述 P0 记录/seed43/PPO 排除/证据回传。若 Lead 不打算记录 deviation、仍让 PPO seed43 跑满 500 并混入统计，则**不通过**。

## 5. 其他 P1（full 报告前）

- **PPO 根因**：full 后检查 step→KL/EOS/trunc/reward/value/entropy/grad；区分 PPO 超参、KL/ref/value head、500 步长跑不稳定、实现 bug；不重跑 full 500，必要时单独 small diagnostic。
- **gate vs full 差异** 写进 gate 局限：40 步 eos_last20 .5375/D1 .18 vs full 退化；gate 不是 500 步稳定性保证。
- **预算/run 数**：若跳过 PPO seed43，更新 run 计数/预算说明（主方法 2 seed、LOO/abstention 不砍）；PPO seed42 已耗 GPU 记录在 actual。
- **equal-token ledger**：run_rl_full 仍用旧 `dpo_pairs_06b.jsonl`（2655）而非 band 503，full 后需按 band pairs 重算/说明（与 PPO 告警独立）。
- **provenance**：VERSIONS 已补 launch tag/commit 等字段；final full 报告保持 `launch rl-v23.9=52badc0 / gate source rl-v23.8=7bfe04f / artifacts 22cead7` 映射。
- E 未评、pass@8/vLLM 未跑，不得写完成；DAPO 显著与否仍待 full primary 2 seed + paired CI/MDE；gate .22 vs .20 不作 primary。

## 6. 最终判定

- **告警成立（方向）**；**full 继续 primary 可接受**；**PPO 必须降级为 provisional implementation-unstable/degenerate 并排除方法结论**。
- **需要 conditional pass 的 P0**：记录 §7 deviation；PPO seed43 不跑正常 500；PPO 结果只 diagnostic；回传 raw log/record；E 一次；不改 gate/主指标。
- 本角色未跑 GPU、未启动/重启 full；task-78 保持 in_progress，继续监控 PPO 收尾、seed43 决策、后续 GRPO/DAPO 与 E-once。
