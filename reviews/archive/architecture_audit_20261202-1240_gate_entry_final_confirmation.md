# Gate-entry 最终确认：clean tag → 0.6B gate

- 审批人：项目架构师 / architect（task-52；只读，只写本文件）
- 时间：2026-12-02 12:40（Asia/Shanghai）
- 对象：`commit 8cc331a`、`tag rl-v22-gate = 8cc331a`

## 结论：**允许 clean tag → gate-entry**

`rl-v22-gate`（8cc331a）可作为 gate-entry 的 tag；允许在 SFT P5 结束（ALL_SEEDS3_DONE）、GPU 空闲、server B_band≥300 时，按 v2.2 在该 tag 上跑 DPO/PPO/GRPO/DAPO 0.6B gate。**不是 final sign-off**：gate 由 `check_gate.py` 判 PASS 后才进入 full/1.7B 与 final sign-off。

## 核验（全部通过）

| 项 | 状态 |
|---|---|
| HEAD / tag 一致 | `git rev-parse HEAD == git rev-parse rl-v22-gate == 8cc331a` ✅ |
| 工作区 | `git status --short` 为空（clean）✅ |
| DPO acc 判据 | `check_gate.py:55` 已提交为 `dpo:acc>0 (non-degenerate)`，与 PREREG:51/FROZEN:58 一致 ✅ |
| mock PASS 路径 | `outputs/rl_smoke/mock_gate_decision_pass.json`：`gate_decision=PASS`，36 checks 全 pass；`mock_gate_summary_pass.json` 的 evals 非空（a2_sft_D/dpo_best_D/grpo_D/ppo_D/dapo_D）✅ |
| 前 4 个 P0 仍有效 | GRPO/DAPO `nan_detected` 写入 final record（`train_grpo.py:317`，loss 为 float 可检出）；DAPO clipfrac 为 `pass=True` 诊断；`make_band_manifest.py` + `run_rl_gate.sh:104-111` gate 生成 B_band manifest；FROZEN:58 + PREREG:51 有 gate 前修订 changelog ✅ |
| 步标签 | `run_rl_gate.sh` 已改 `[1/6]`，与 6 步一致 ✅ |
| 测试 / 链接 | `pytest tests -q` = **212 passed**；`check_links.py` = **PASS** ✅ |
| 数据工件 | manifests 10/10 本地 sha 一致；server_block 与本地 canonical 序列化 5/5 命中 ✅ |

## 允许条件 / 说明（不是额外 P0）

- 只在 server SFT P5 结束、GPU 空闲、`B_band kept≥300` 时跑 gate；gate 失败按 PREREG 不进入 full，不用 full 反推 gate。
- gate 结束后需回传并入库：`data/manifests/B_band_manifest.json`、`versions.json`、`gate_summary.json`、`gate_decision.json`、`band_stats.json`（gate 会写 repo，需提交/回收，保证证据在仓库内）。
- P1（不阻塞 gate，gate 后/sign-off 前）：DAPO overlong-EOS 生效证据（v2.2 §6 建议补 diagnostic/断言）；versions 补 B/B_band/E sha、band_stats、run_id；`reports/gate/`、`results/runs/runs_index.json`、`figures/INDEX.md`；eval 文件名 `*_D`→D1；docs 索引/DATA_CARD；equal-token/aggregate/pass@8/full+LOO runner 接入。
- final sign-off 不在本次；gate PASS 后按流程另行审批。
