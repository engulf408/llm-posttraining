# 会签：gate 判据修订 v2.3.5（gate FAIL 后，重跑前）

- 评审人：项目架构师 / architect（**只读**：只写本文件；未跑 GPU）
- 时间：2026-12-03 11:45（Asia/Shanghai）
- 快照：`HEAD = 1bb8d90`，tag `rl-v23.4`；**v2.3.5 尚未提交/打 tag**；工作区有未提交修改（`EXPERIMENT_DESIGN_PRINCIPLES.md`、`run_rl_full.sh`）与新增未跟踪文件（`reports/GATE_CRITERIA_AMENDMENT_20261203.md`、`reviews/gate_fail_diagnosis_20261203.md`、`SFT_3SEED_RESULTS.md`、`eval_c_after_gate.sh`、`start_full_after_c.sh`、`projects/reports/` 等）。
- Gate 实跑证据来自 `reviews/gate_fail_diagnosis_20261203.md`：decision=**FAIL**（DPO dev 0.0867；GRPO KL 0.000819/clipfrac 0.00179；PPO clipfrac 0.00172；D1: SFT 0.1733、DPO 0.2133、GRPO 0.2200、PPO 0.1200、DAPO 0.1933）；本地无 `outputs/rl_fix`/gate artifacts（服务器侧）。

## 结论：**有条件通过**

**理由（1 条）**：修订方向成立——DPO dev 256→512 是口径 bug 修复、KL/clipfrac 下限在 40 步/lr5e-6 下不能判“未学习”、PPO gate 只判可训练性而非优于 SFT、C batch4/7200 足够；但**必须先把 amendment 代码化并提交/tag v2.3.5、把 `eval_c_after_gate.sh` 改成 batch4/timeout7200、归档旧 FAIL 证据并一次重跑全四方法**，否则不能确认重跑。

## 逐项核验

| 项 | 判断 | 依据/条件 |
|---|---|---|
| DPO dev 256→512 | ✅ 合理（bug 修复） | 同一 best adapter 256 下 0.0867、512 下 D1 0.2133；dev EOS 仅 0.0867 证明截断。**但当前 `dpo_06b_gate.yaml:22` 仍是 256**，须改 512、重选 best、gate 用同一 512 口径与 SFT baseline（`a2_sft_D` 512）比较。 |
| KL/clipfrac 下界转诊断 | ✅ 基本合理，须加条件 | 40 步/lr5e-6 下 KL 0.0008、clipfrac 0.0018 属“更新小”，GRPO D1 0.22>SFT 0.173 证明不是没学。**保留硬上界**（kl≤0.1、clipfrac≤0.5）、reward>0.1、EOS>0.05、zero-var、no NaN；下界值写入 gate_decision 诊断字段，full 报告标注；PREREG/FROZEN/v2.3 gate 表同步，防“没学 run 被放过”。 |
| PPO gate 不要求超 SFT | ✅ 合理 | gate 只判链路可学习，不判方法优劣；PPO D1<SFT 只作诊断记录，full 再比；不得把 PPO 标“gate 通过=优于 SFT”。 |
| C batch4 / timeout7200 | ⚠️ 计划合理，脚本未改 | 诊断：batch1 300 题约 7500s（实测 2469s 到 99/300，3600 超时）；batch4（OOM 回退 2）应显著低于 7200s，7200 足够。**但当前 untracked `scripts/eval_c_after_gate.sh` 仍是 `--batch-size 1` + `timeout 3600`**，照当前脚本重跑 C 仍会超时、`run_rl_full.sh` 的 C guard 会挡 full；须按 amendment 改。 |
| 重跑顺序/不挑结果 | ✅ 方案可接受，须执行纪律 | amendment §3：清旧 gate 输出→全四方法一次重跑→PASS 后补 C→C 成功才 full；禁止只重跑 DPO、禁止多次挑最好、禁止 full 里改判据。**须先把旧 FAIL 证据归档到 `reviews/gate_fail_20261203/` 并提交**（当前目录不存在），并确认重跑用的 v2.3.5 commit/tag 含全部修订。 |

## P0（确认重跑前必须关闭）

1. **v2.3.5 修订未代码化/未提交**：`dpo_06b_gate.yaml` 仍 256；`check_gate.py` 仍把 KL/clipfrac 下界作硬失败；PREREG/FROZEN/v2.3 current 未同步；amendment 仍是 untracked 文件。须实现 + 更新文档 + 提交 + `rl-v23.5` tag 后再重跑。
2. **C 补测脚本与修订不一致**：`scripts/eval_c_after_gate.sh` 现为 batch1/timeout3600（旧诊断版）；须改 batch4（OOM fallback 2）+ timeout7200 + `--verify-timeout 10`，否则 C 再次失败、full 被 guard 挡。
3. **旧 FAIL 证据与重跑环境**：需把旧 gate 的 `gate_decision/gate_summary/versions/records` 归档到仓库 `reviews/gate_fail_20261203/`（当前缺失）；重跑前清理服务器旧 `$OUT`；在 clean v2.3.5 commit/tag 上**全四方法一次重跑**，不得只重跑 DPO 或用旧结果拼接；重跑后不得再改判据（除实现 bug 且留痕）。
4. **诊断字段落地**：`check_gate/gate_decision` 增加 KL/clipfrac/PPO-D1 诊断（不参与 PASS/FAIL），`gate_summary` 保留；full 报告复述“低 KL/clipfrac 是更新小，不是优势”。

## P1

- 工作区仍有未跟踪的 `SFT_3SEED_RESULTS.md`/figures/`projects/reports/` 等（2 seed 非 3 seed，需提交或 ignore）；v2.3.5 提交前恢复 clean。
- 重跑 gate 的 wall-clock/token 预算应按 DPO dev 512 重估（dev 评测翻倍），仍应 <1–2h 量级；C 在 gate 后补，避免抢 GPU。
- 修订需在 PREREG/FROZEN 留 changelog（时间、原因、未看 gate 结果/或面对既有 FAIL 结果的原因），并明确“重跑一次”的版本号。

## 直接回答

- **通过/有条件/不通过：有条件通过。**
- **是否允许按修订重跑 gate：P0-1..P0-4 关闭后允许（且只重跑一次、全四方法）；当前不确认。**
- **是否允许重跑 C：允许（C 不阻塞 gate 结论），但须先把 `eval_c_after_gate.sh` 改为 batch4/fallback2 + timeout7200，并在 gate PASS 后执行；C 成功后 full guard 才放行。**
- 确认前不重跑 gate 的约定已收到；本会签不触发任何执行。
