# v2.3.8 gate / full-launch final sign-off（task-75，2026-12-04 01:48）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：tag `rl-v23.9`（target `22cead7`）、`reports/gate/`、`reports/VERSIONS_MANIFEST.json`、`results/runs/runs_index.json`、`scripts/run_rl_full.sh`
- 结论：**通过（gate / full-launch sign-off）**；P0 已清。full 仍未启动，需用户明确授权；项目最终结果 sign-off 需 full 完成后另做。

## 0. 已核通过

1. **provenance P0 已修**
   - gate `versions.json` top-level 与 `provenance` 一致：
     `pairs=…dpo_pairs_06b_band.jsonl`、`sha256=086627fa…`、`rows=503`；
     `provenance.git.commit=7bfe04ff…`、`tag=rl-v23.8`；
   - `check_gate_contract.py`（tag rl-v23.8 / commit 7bfe04ff… / pairs-sha 086627fa / B_band 04c85336）→ **GATE_CONTRACT_PASS (exit 0)**。
2. **Gate PASS 工件 + raw log**
   - `reports/gate/gate_decision.json` PASS，46 checks/0 failed；
   - `gate_summary/versions/B_band_manifest/四方法 records` 齐全；
   - raw gate log 已入库：`reports/gate/run_rl_gate_v238.log`（35782 bytes）。
3. **VERSIONS/runs_index**
   - `VERSIONS_MANIFEST` status=gate_pass；gate 段 PASS/46/0/tag/commit/decision/summary/versions/run_id 齐全；预算 61–79/65–85/cap100；
   - `runs_index` 已追加 `gate_gate_s42_7bfe04f_20261204-0112`（PASS/46/0）。
4. **tag/full**
   - `rl-v23.9` 指向 `22cead7`（annotated tag target），作为 full launch tag；
   - `outputs/rl_full` 为空；full 未启动、无 GPU 训练。
5. **temp 清理**
   - `_gate_decision_tmp.json` 不存在；worktree clean（除本地 audit 文件）。

## 1. 剩余 P1（不阻塞 gate/full-launch sign-off，但 full 报告前）

1. **VERSIONS 仍只记录 gate source tag `rl-v23.8`/commit `7bfe04f`**；full launch tag `rl-v23.9`/`22cead7` 未写入 release/tag 字段。期望 full 启动前把 `release_commit=22cead7`/`release_tag=rl-v23.9` 与 gate source 分开记录。
2. raw log 文件名是 `run_rl_gate_v238.log`，不是通用 `run_rl_gate.log`；审计/报告引用要写清。
3. `sft_commit=null`；建议补 SFT 起点 commit。
4. Full guard 仍默认期望 gate tag `rl-v23.8`/commit `7bfe04f`；full 从 `rl-v23.9` tag 启动时，报告需明确“gate 在 v2.3.8 source 跑、full 从 v2.3.9 release tag 启动”，避免混淆。
5. D1 以 `gate_summary` 原文为准（SFT .1733/DPO .16/GRPO .20/PPO .18/DAPO .22）；PPO 弱 baseline/截断偏高，full 报告如实写。

## 2. Final sign-off 结论

- **P0：无。** provenance 修正、gate PASS、contract PASS、raw log 入库、tmp 清理、full 未启动均核过。
- **通过 gate / full-launch sign-off**：可进入 full 启动阶段；但 full 启动仍需**用户明确授权**，并建议先把 `release_tag=rl-v23.9/release_commit=22cead7` 写入 VERSIONS/full run metadata。
- 这不是项目最终结果 sign-off；full 完成后按预注册主表/CI 另做最终 sign-off。
- task-75 保持 in_progress；未跑 GPU。
