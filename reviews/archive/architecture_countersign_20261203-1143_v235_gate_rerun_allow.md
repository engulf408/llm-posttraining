# 会签：v2.3.5 gate 重跑许可（task-68）

- 会签人：项目架构师 / architect（**只读**：只写本文件；未跑 GPU）
- 时间：2026-12-03 11:43（Asia/Shanghai）
- 快照：`HEAD = rl-v23.5 = 2f416f4`（annotated tag → commit 2f416f4）；`git status` **clean**；`check_links.py` **PASS**；`pytest tests -q` **212 passed**；`reviews/gate_fail_20261203/` 归档完整；gate/C 尚未重跑（本地无 `outputs/rl_fix`、`reports/gate`）。

## 结论：**通过**

**允许按 v2.3.5 修订只重跑一次全四方法 gate；允许在 gate PASS 后补跑 C。** 禁止只重跑 DPO、禁止用旧结果拼接、禁止按结果挑重跑；重跑后不再改判据（除实现 bug 且留痕，需另行会签）。

## P0 逐项核验（全部关闭）

| # | P0 | 核验结果 |
|---|---|---|
| 1 | v2.3.5 代码化 + 提交/tag | `dpo_06b_gate.yaml`/`dpo_06b_full.yaml` `dev_max_new_tokens=512`；PREREG §10.5、current v2.3 §16、FROZEN 2026-12-03 变更记录均入库；tag `rl-v23.5`（annotated）指向 2f416f4 ✅ |
| 2 | KL/clipfrac 下限转真诊断 | `check_gate.py` GRPO/PPO 硬检查只剩 `kl<=0.1`、`clipfrac<=0.5`（上界），下限以 `pass=True` 的 `*_lower_diagnostic` 记录；reward/EOS/zero-var/NaN 硬检查保留；PPO 无“超 SFT”硬条件 ✅ |
| 3 | DPO best 重选口径 | dev 评测 512（训练内 dev 与 D1 正式 eval 同 max_new_tokens）；`dev_every=25` 保留；gate 的 DPO dev 检查使用重选后 best_dev_acc ✅ |
| 4 | C batch4/fallback2/7200 | `eval_c_after_gate.sh`：先等 `run_rl_gate.sh` 退出 + 30s，`timeout 7200` + `--batch-size 4`（失败回退 2）+ `--verify-timeout 10`；C 不参与 gate 判据 ✅ |
| 5 | 原始 FAIL 证据归档 | `reviews/gate_fail_20261203/` 含 `gate_decision/gate_summary/versions/run_rl_gate.log` + DPO/PPO/GRPO/DAPO 四份 train_record（8 文件齐全）✅ |
| 6 | 重跑顺序/full guard | amendment §3：清旧 gate 输出 → 全四方法一次重跑 → PASS 后 C → C 文件非空才 full；`run_rl_full.sh` 有 C guard，`start_full_after_c.sh` 同时检查 C 与 gate_decision=PASS，不会绕过流程 ✅ |
| 7 | clean/可复现 | worktree clean；tag=HEAD；link PASS；212 tests；v2.3.5 改动全部在 2f416f4 树内 ✅ |

## 重跑纪律（执行时遵守）

1. 服务器先用 `rl-v23.5` clean checkout；清旧 `/workspace/outputs/rl_fix`（旧 FAIL 证据已入库，不再依赖服务器旧件）。
2. **全四方法（DPO/PPO/GRPO/DAPO）一次重跑**；DPO 因 dev 口径变化需重训并重选 best；不得只重跑 DPO 或把旧 DPO 结果拼入。
3. 重跑后 `gate_decision` 若 FAIL：停止，不 full；不得在无新会签情况下再次改判据/再次重跑。
4. gate PASS 后再启动 C（`eval_c_after_gate.sh` 等待 gate 进程结束，batch4→2/timeout7200）；C 成功且文件非空后才允许 full；C 失败则 full 保持阻断并单独诊断。
5. 报告中同时列原始 FAIL（`reviews/gate_fail_20261203/`）与修订后结果；KL/clipfrac 下限、PPO D1 只作 diagnostic 陈述，不写成优势。

## P1/P2（不阻塞本次会签）

- `eval_c_after_gate.sh` 顶部注释仍写"batch=1 降低再次卡住概率"，实际已是 batch4/回退2（建议顺手改注释）。
- 若 1.7B batch4 在 4090/12G OOM，脚本会自动回退 2；若 batch2 仍超 7200，需要单独评估（C 不参与 gate，但会阻塞 full guard）。
- gate 重跑后 `reports/gate/`、`results/runs/runs_index.json` 由 collector 生成；建议把最终 `gate_decision/gate_summary/versions` 一并入库。

## 直接回答

- **通过 / 有条件 / 不通过：通过。**
- **是否允许按修订只重跑一次全四方法 gate：允许。**
- **是否允许 gate PASS 后补 C：允许（C 不参与 gate 判据；失败则 full 保持阻断）。**
- 本次未跑 GPU、未执行 gate/C。
