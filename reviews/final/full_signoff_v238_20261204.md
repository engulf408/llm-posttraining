# Full 前最终设计/统计签核：v2.3.8 gate PASS（2026-12-04）

- 审查人：`auditor2`（只读；未跑 GPU）
- 时间：2026-12-04 01:38（Asia/Shanghai）
- 对象：v2.3.8 gate / tag `rl-v23.8` / commit `42a69dc`、`reports/gate/`、`VERSIONS_MANIFEST`、`runs_index`、full configs/PREREG
- 结论：**不通过（当前不能 final sign-off / 启动 full）**。设计/统计本身 OK；但 **gate PASS 工件未入库、worktree dirty、tag 与 gate commit 不一致**，provenance 不能成立。

---

## §0 结论

**不通过。** 不是要求改实验设计，而是 **不能带着未提交 gate 工件/错 tag 启动 full**。清 clean tag 并把 gate 工件与版本对齐后，可重新签核。

---

## §1 设计/统计核验（OK）

- Gate v2.3.8 **PASS 46/0**；D1：SFT .1733、DPO .16、GRPO .20、PPO .18、DAPO .22；full 未启动。
- **gate 只是初步信号**：DAPO .22 vs GRPO .20 的 2pp 是单 seed/gate 40–50 步，不能写“DAPO 显著”；final 需要 full 2 seed + paired CI/MDE。
- Full 设计：
  - DPO full 用 `dpo_pairs_06b_band`（503，sha 0866…）；PPO/GRPO/DAPO 用同一 B_band（481，sha 04c8…）；BC/DPO/PPO/GRPO/DAPO 同 A2、同 verifier、同 E；
  - E 只评一次；pass@8/PPL 已按最新规范 defer/不混报；
  - 预算 61–79/65–85 需在 full 前最后 freeze 一张表；主方法 2 seed、控制 1 seed。
- 统计：primary pass@1（benchmark-macro）、K12 coverage 业务；MDE/2seed/CI；E 不参与选择；negative result 保留——OK。

---

## §2 P0（full 前必须关闭）

### P0-1 gate PASS 工件未入库、worktree dirty

当前 `git status`：

```text
 M projects/project2-posttrain/reports/VERSIONS_MANIFEST.json
 M projects/project2-posttrain/results/runs/runs_index.json
?? _gate_decision_tmp.json
?? projects/project2-posttrain/reports/gate/
```

- `reports/gate/`（含 `gate_decision.json`、`gate_summary.json`、`versions.json`、4 train_record、B_band_manifest）**全部 untracked**；
- `VERSIONS_MANIFEST`/`runs_index` 修改未提交；
- `_gate_decision_tmp.json` 是临时文件。
- 后果：gate PASS 不在任何 commit/tag 中；full 若启动，无法证明用哪份 gate 证据；`git_dirty` 与 provenance 不成立。

### P0-2 tag 与 gate commit 不一致

- tag `rl-v23.8` 的 commit 是 `42a69dc`；
- gate `versions.json` 的 `git_commit` 是 `7bfe04f`；`runs_index` gate run_id 也是 `7bfe04f`；
- `versions.json` 虽写 `git_tag: rl-v23.8`，但 tag 不指向 7bfe04f。
- 后果：tag 中的代码不是产生 gate PASS 的代码；provenance 不一致，不能作为 full 放行依据。

### P0-3 full runner 只检查 PASS 文本，未校验 tag/commit

- `run_rl_full.sh`/`run_rl_eval.sh`/`run_rl_loo.sh` 只 grep `"gate_decision": "PASS"`；
- 未校验 `versions.json.git_commit == HEAD/tag`、未校验 `git_dirty=0`、未校验 pairs/B_band sha；
- 在 dirty worktree/错 tag 下仍可启动 full。
- 修：full 前断言 gate commit/tag=当前 clean tag、versions pairs=band 503/sha0866、B_band sha、git_dirty=0；不满足直接退出。

---

## §3 P1（不阻塞 clean tag，但影响最终报告）

1. **DAPO 不能写显著**：gate D1 .22 vs GRPO .20；full 2 seed 后按 PREREG 的 MDE/CI 判。
2. **PPO .18 > SFT .1733，DPO .16 < SFT**：gate 是链路信号；full 主表如实报告，不写 PPO 有效。
3. **Budget**：full 前 freeze 61–79/65–85 一张表，写明 100h cap 与砍序；两套旧表只留历史。
4. **E 只评一次**：full eval runner 的 E marker 必须防重复；C 已 14/14。
5. **VERSIONS**：把 gate 工件、runs_index、VERSIONS 一起 commit，tag 指向含 gate 工件的 clean commit；不要只 tag 代码。
6. **`_gate_decision_tmp.json`** 删除/归档，不能留在工作区。

---

## §4 结论

**不通过（当前 full 前 P0 未关闭）。**

最小放行条件：
1. 删除 `_gate_decision_tmp.json`；提交 `reports/gate/` + `VERSIONS_MANIFEST` + `runs_index`；
2. 打 clean tag，使 **tag/HEAD == gate `versions.json.git_commit`（7bfe04f 或重新在该 tag 上跑 gate）**；`git_dirty=0`；
3. full runner 增加 gate commit/tag、pairs/B_band sha、git_dirty 断言；
4. budget freeze 一张表；
5. 重新提交 final sign-off。

完成 1–4 后可 final sign-off / 启动 full；**当前不启动**。gate PASS 只是初步信号，DAPO 显著与否由 full 2 seed 决定。
