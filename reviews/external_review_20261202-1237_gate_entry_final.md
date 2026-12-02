# 最终 gate-entry 批准（task-48，commit 0efdb71 / tag rl-v22-gate）

- 审批人：`auditor2`（只读；只写本报告）
- 时间：2026-12-02 12:37（Asia/Shanghai）
- 对象：commit `0efdb71`、tag `rl-v22-gate`、DAPO B_band smoke、FROZEN/PREREG、`check_gate.py`、`run_rl_gate.sh`、B_band manifest、changelog
- 问题：是否批准 SFT P5 结束后跑 0.6B gate（DPO/PPO/GRPO/DAPO）？这是 gate-entry，不是 final sign-off。

---

## §0 结论

**不批准（当前只差 1 个 P0：DPO acc 判据与 FROZEN/PREREG 不一致）；修完即可批准。**

DAPO clipfrac 诊断化、B_band manifest、nan 字段、changelog、tag 都已落地；DAPO smoke 也闭环。剩余不是设计/数据问题，是 gate 判据口径没对齐。

---

## §1 已确认修复/可用的部分

- **commit/tag**：`0efdb71`、`rl-v22-gate` 存在；FROZEN/PREREG/final plan/changelog 已更新。
- **DAPO clipfrac**：`check_gate.py` 已改为 `dapo:clipfrac_diagnostic`（pass 恒 true，不硬失败）；PREREG/final plan 写 `clipfrac∈[0,0.5] 仅诊断`；与 smoke `clipfrac=0.000586` 一致，不再错误 FAIL。
- **DAPO smoke**：`dapo_a2_band/train_record.json` 20 步：reward 0.360、zero_var 0.000、batch_filled 1.000、EOS 0.750、KL 0、overlong 118（带 EOS 71）、token_level true；其余 gate 项均可达标。
- **B_band manifest**：`make_band_manifest.py` 已加入 `run_rl_gate.sh`，gate 重建 B_band 时写 `B_band_manifest.json`（rows/sha/limit/seed/model/adapter/commit），可审计。
- **nan 字段**：`train_grpo.py` 已输出 `nan_detected`；`check_gate` DAPO 有 `dapo:no_nan`。
- **gate 接线**：`run_rl_gate.sh` 已含 DAPO `[6/6]` + `dapo_D` + `check_gate`；`make_gate_summary` 已含 DAPO record/eval。

---

## §2 唯一 P0：DPO acc 判据口径不一致

| 位置 | 当前写法 |
|---|---|
| `FROZEN.md` changelog | **DPO 判据改为 margin/acc 非退化（`acc_last20>0`）** |
| `PREREGISTRATION_RL_20261202.md` DPO 行 | margin/acc **非退化** |
| `check_gate.py:55` | **`acc_last20 >= 0.5`** |

- “非退化”被写成了两个不同阈值：`>0` vs `>=0.5`。
- 后果：一个 DPO gate 若 `acc_last20=0.3`、但 dev 不退化、margin>0，按 FROZEN/PREREG 应通过，按 `check_gate` 会 FAIL；gate 判据与冻结协议不一致，不能作为最终 gate-entry 依据。
- **必须二选一并在 gate 前冻结（不可看 gate 结果后改）**：
  - 若采用“非退化 = `acc_last20>0`”：把 `check_gate.py:55` 改为 `>0`；
  - 若坚持 `>=0.5`：把 FROZEN/PREREG/final plan 的 DPO 行改成 `acc_last20>=0.5`，并说明这是 gate 前修订。
- 同步记录到 changelog，标注“未查看 gate 结果”。

---

## §3 其他 P1（不阻塞 gate-entry，但建议）

1. **DAPO smoke 的 `nan_detected`**：smoke train_record 不是最新字段（gate 训练会输出）；gate 记录需带 `nan_detected`，gate_summary 检查。
2. **DAPO gate 40–50 步**：smoke 20 步 clipfrac 诊断化后无碍，但 gate 仍需记录 `last_clipfrac` 供诊断。
3. **B_band manifest**：确认 server `B_band≥300` 与 manifest 行数/limit/seed/model/adapter 一致；gate preflight 读取并校验。
4. **DPO best_dev_acc 语义**：确认 `best_dev_acc` 确实是 D1 dev pass@1（与 PREREG 的“D1 dev pass@1≥SFT−2.0”一致）；若只是训练 acc，需改字段/报告。
5. **gate_decision**：最终 gate 跑完必须保存 `gate_summary.json` + `gate_decision.json`；本审批只到 gate-entry，不做 final sign-off。

---

## §4 批准条件

**在 §2 的 DPO acc 判据对齐并冻结后：批准 SFT P5 结束后按预注册跑 0.6B gate（DPO/PPO/GRPO/DAPO）。**

- gate 不是 final sign-off；gate PASS 后才进 full，再做 final sign-off。
- 若 gate 失败，按预注册不进入 full，记录原因；不用 full 反推 gate。
- 不要为过 gate 改 P0 之外的硬判据；只修 DPO acc 这一处口径不一致。

---

**一句话**：DAPO clipfrac 诊断化 + smoke + B_band manifest + nan/changelog 都通过了；**只差 DPO acc 阈值在 FROZEN/PREREG 与 `check_gate.py` 之间对齐**。改完这一处，即批准 gate-entry。
