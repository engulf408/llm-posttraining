# Final sign-off：v2.3.8 full 前设计/统计（2026-12-04）

- 签核人：`auditor2`（只读；未跑 GPU）
- 对象：v2.3.8 gate PASS（46/0）、tag `rl-v23.8` / gate commit `7bfe04f`、`reports/gate/`、`VERSIONS_MANIFEST`、`runs_index`、budget freeze、full configs/PREREG
- 结论：**通过（final sign-off 设计/统计层）；可进入 full。gate 只是初步信号，不能写 DAPO 显著。**

## 核验

- **Gate**：v2.3.8 PASS 46/0；gate 工件 `reports/gate/` 已入库（decision/summary/versions/4 records/log/B_band manifest）；versions `git_commit=7bfe04f`、`git_tag=rl-v23.8`、`git_dirty=0`；tag `rl-v23.8` 指向 `7bfe04f`。
- **Provenance**：VERSIONS/runs_index 已提交，工作树 clean；full runner 有 `check_gate_contract`（decision PASS + tag/commit + DPO band pairs sha `0866…` + B_band sha `04c8…` + dirty 检查）。
- **D1 gate**：SFT .1733 / DPO .16 / GRPO .20 / PPO .18 / DAPO .22；**DAPO .22 vs GRPO .20 只是 gate 40–50 步/单 seed 的初步信号，不能写“DAPO 显著”**；full 2 seed + MDE/CI 才是主结论。
- **Full 设计**：DPO full 用 B_band 503 pairs；PPO/GRPO/DAPO 同 B_band；同 A2/verifier/E；BC/controls/LOO/abstention 已在 runner；主方法 2 seed、控制 1 seed；E 只评一次；pass@8/PPL 已按最新范围 defer/记录。
- **统计**：primary pass@1（benchmark-macro）、K12 coverage 业务；MDE 1.5pp/2.0pp；paired 10k；2 seed 只报 per-seed/mean/min/max 与方向，不做“2 seed 显著”；negative result 保留。
- **预算**：不含 gate 61–79h、含 gate 65–85h，cap100；已 freeze 一张表。
- **Full 未启动**；无 vLLM/pass@8 口径。

## 剩余 P1（不阻塞 full，但需记录）

1. gate artifact 在 gate commit 之后的文档 commit 中入库；full 启动时记录 HEAD/tag 两者，报告写清 gate commit 7bfe04f 与 full HEAD。
2. gate DAPO 22% vs GRPO 20% 只作 gate 诊断；full 报告不得用 gate 数字替代 primary。
3. PPO .18 > SFT .1733、DPO .16 < SFT；gate 只判链路，full 如实报 baseline，不写“PPO 有效”。
4. full 预算按实际 step time 更新，超 100h 按冻结砍序；主方法 2 seed 不砍。

## 结论

**通过 final sign-off（设计/统计层）。** 允许进入 full；full 结果出来前，不得写“DAPO 显著/优于 GRPO”，gate 22% vs 20% 仅初步信号。
