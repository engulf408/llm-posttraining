# 复审 v2.3.6 preflight（task-72，零 GPU）

- 评审人：`auditor2`（只读；未跑 GPU）
- 时间：2026-12-03 18:43（Asia/Shanghai）
- 对象：tag `rl-v23.6` / commit `cb91386`、`reports/gate/`、`reports/evidence/`、`reports/VERSIONS_MANIFEST.json`、`results/runs/runs_index.json`、DPO full 配置
- 结论：**不通过（当前不能 final sign-off / 启动 full）**。核心不是 DPO 数据改错了，而是 **gate PASS 证据不是 v2.3.6 当前 DPO B_band 配置跑出来的**，provenance 也没对齐。

---

## §0 结论

**不通过。** 仍需一次干净的四方法 gate 重跑；重跑前不能把现有 `gate_decision=PASS` 当成 v2.3.6 full 的放行证据。

---

## §1 已确认修好的部分

- DPO full 已改用 `data/processed/dpo_pairs_06b_band.jsonl`（503 对，sha256 `0866…`）；PPO/GRPO/DAPO full 都是 `B_band.jsonl`（481 行）；同分布目标正确。
- C 证据：`reports/evidence/C_AFTER_GATE_DONE.txt`、C JSON（n=300、pass@1=0.1333）、`C_after_gate.log` 在；SFT 报告写 C 14/14。
- gate 工件目录 `reports/gate/` 有 decision/summary/versions/B_band_manifest/4 records/log；`gate_decision=PASS`。
- `GATE_DECISION` 路径统一 `/workspace/outputs/rl_fix/gate_decision.json`；full/eval/LOO 入口一致。
- 未启动 full；无 vLLM/pass@8 口径（已 defer）。

---

## §2 剩余 P0

### P0-1 gate PASS 不是当前 DPO B_band 配置跑出来的（最严重）

- `gate_summary.json` 中 DPO gate：`pairs: 2655`，`versions.json` 的 `pairs` 指向 **`dpo_pairs_06b.jsonl`**、sha `542b…`；
- DPO full 当前用 **`dpo_pairs_06b_band.jsonl` 503 对、sha `0866…`**；
- `dpo_06b_gate.yaml` 仍指向旧 `dpo_pairs_06b.jsonl`，`run_rl_gate.sh` 的 `PAIRS` 默认也是旧文件。
- 结论：**gate PASS 只验证了旧 2,655 对 DPO；没有验证 v2.3.6 的 503 对 B_band DPO**。不能拿它放行 full，也不能只重跑 DPO 后拼结果。
- 修：gate DPO 配置/PAIRS 改为 `dpo_pairs_06b_band.jsonl`，在 clean tag 上**重跑一次全四方法 gate**（DPO/PPO/GRPO/DAPO 同一 run），gate_summary 记录 503/sha `0866…`；不得复用旧 PASS。

### P0-2 provenance 未对齐

- `reports/gate/versions.json`：`git_commit = "unknown"`，`git_dirty=0`；`pairs` 仍是旧 DPO pairs；
- `reports/VERSIONS_MANIFEST.json`：`git.commit = ec555b8`，`tag = rl-v23.6`；但 tag `rl-v23.6` 实际指向 **`cb91386`**（tag/commit 不一致）；
- `results/runs/runs_index.json` gate run_id：`gate_gate_s42_2f416f4_…`（仍是 v2.3.5 提交），与 v2.3.6/tag 不一致。
- 后果：无法证明“当前 tag 的代码/配置/数据”就是产生 gate PASS 的那份；full 启动后无法追溯。
- 修：gate 重跑时由 `fill_gate_versions` 写入 actual commit/tag、correct pairs/sha；`runs_index` 用同一 commit 的 run_id；`VERSIONS_MANIFEST` 的 commit/tag 对齐 `cb91386`/`rl-v23.6`（或重新打 tag 指向实际 gate commit）；不得留 `unknown`。

### P0-3 budget/口径需在重跑后复核

- 任务称预算 61–79/65–85 统一；文档中仍有多套预算/旧 PPO 500/8 E arm 表（v2.3 §5/§12 等），需在 gate 重跑后按实测 step time 固定一张表，写明 ≤100h 与砍序；full 前不得留两套。
- 不是本次唯一 blocker，但与 P0-2 provenance 一起必须冻结。

---

## §3 P1

1. C 14/14 证据在；C JSON 的 `avg_len/eos_rate` 为 null，报告可补或注明不适用。
2. `reports/gate/` 的 gate log/versions 与 `reports/evidence` 时间线要写入 INDEX；旧 FAIL 归档保持。
3. `gate_summary` DPO pairs 应为 band 503（重跑后）；旧 2655 只作为 v2.3.5 历史证据。
4. full 预算/砍序、run_id schema、runs_index 在 gate PASS 后再更新。
5. 启动 full 必须由用户授权；本次不启动。

---

## §4 结论

**不通过（当前 preflight 未关闭）。**

最小放行条件：
1. `dpo_06b_gate.yaml`/`run_rl_gate.sh` 的 DPO pairs 改为 `dpo_pairs_06b_band.jsonl`（503，sha 0866…）；
2. 在 clean tag `rl-v23.6`/`cb91386` 上**一次**重跑全四方法 gate；
3. gate PASS 且 `gate_summary`/`versions.json` 记录同一 commit/tag、band pairs 503/sha 0866、真实 `git_commit`（非 unknown）；
4. `runs_index`/`VERSIONS_MANIFEST` 对齐该 gate commit/tag；
5. 预算/砍序 freeze 一张表，≤100h。

完成 1–4 后，可重新提交 final sign-off；当前不允许启动 full。
