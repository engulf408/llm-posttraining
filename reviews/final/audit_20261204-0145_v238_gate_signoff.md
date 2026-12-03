# v2.3.8 gate 工件最终核验与 final sign-off（task-75，2026-12-04 01:45）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：tag `rl-v23.8`、`reports/gate/`、`reports/VERSIONS_MANIFEST.json`、`results/runs/runs_index.json`、`scripts/check_gate_contract.py`
- 结论：**gate 结果与 top-level contract 通过；但 canonical `reports/gate/versions.json` 的嵌套 provenance 仍为旧值，final sign-off 暂缓（P0）**。full 未启动，需用户明确授权。

## 0. 已核通过

- **Gate decision**：`reports/gate/gate_decision.json` = **PASS**，46 checks / 0 failed。
- **D1 数值**：`gate_summary.json` 的 evals 与报告一致（SFT 0.1733、DPO 0.16、GRPO 0.20、PPO 0.18、DAPO 0.22；以 summary 原文为准）。
- **Top-level versions**：
  - `git_tag=rl-v23.8`、`git_commit=7bfe04ff98cb41e9ece507ff5e58e61488f612a8`；
  - `pairs=…/dpo_pairs_06b_band.jsonl`、`pairs_sha256=086627fa…`；
  - `data_sha256.B_band=04c85336…`；D1/D2 sha 已写。
- **Contract**：用完整 commit `7bfe04ff…`、tag `rl-v23.8`、pairs sha `086627fa`、B_band sha `04c85336` 运行 `check_gate_contract.py` → **GATE_CONTRACT_PASS (exit 0)**。
- **Runs index**：已追加 `gate_gate_s42_7bfe04f_20261204-0112`，gate PASS/46 checks/0 failed，tag/commit 记录。
- **Full**：`outputs/rl_full` 为空；full 未启动。
- **VERSIONS**：`status=gate_pass`；top-level dpo_pairs/B_band 正确；gate 段记录 PASS/46/0/tag/commit/release_commit。

## 1. P0：gate versions.json 嵌套 provenance 仍是旧值

`reports/gate/versions.json` 的 top-level 字段正确，但 `provenance` 块：

```json
"dpo_pairs": {
  "path": "/workspace/project2-posttrain/data/processed/dpo_pairs_06b.jsonl",
  "sha256": null
},
"git": {
  "commit": "",
  "tag": "rl-v23.4",
  "note": "password confirmation waived..."
}
```

- 这与同一文件的 top-level `pairs=…dpo_pairs_06b_band.jsonl`/sha `086627fa`、`git_tag=rl-v23.8`/commit `7bfe04f`、以及 `reports/VERSIONS_MANIFEST.json` 自相矛盾。
- 原因：`fill_gate_versions.py` 在 gate 时复制了旧 `VERSIONS_MANIFEST` 的 provenance；gate 后 VERSIONS 更新，但 gate `versions.json` 没回填。
- 影响：canonical gate artifact 的 provenance 不可审计；虽然 `check_gate_contract` 只读 top-level 所以 PASS，但不能拿这份 artifact 做 final sign-off/审计追溯。
- 期望：gate versions 的 `provenance.dpo_pairs` 改为 band pairs rows=503/sha0866…；`provenance.git.commit=7bfe04ff…`、`tag=rl-v23.8`（或 release_commit 42a69dc 并注明）；重跑/修复后重新归档，再 final sign-off。

## 2. P1

1. **raw gate log 未回传**：`reports/gate/run_rl_gate.log` 缺失（`Test-Path=False`）；gate decision/summary/records 可复核，但原始日志应补，便于审计。
2. **tag target 与 gate commit 不同**：tag `rl-v23.8` target `42a69dc`，gate source commit `7bfe04f`；VERSIONS 已写 `release_commit`，报告需明确“gate 在 7bfe04f 跑、release tag 42a69dc”，full 从 tag 启动时记录两者。
3. `sft_commit=null`；建议补 `2b05593` 或当前 SFT commit。
4. gate summary/versions 的 D1 值以 `reports/gate/gate_summary.json` 为准；`reports/gate` 无 raw log 时不要对外称“完整原始证据”。

## 3. Final sign-off 结论

- **Gate 结果：PASS/contract PASS；但 final sign-off 暂缓**，唯一 P0 是 canonical gate `versions.json` 的 provenance 嵌套块仍指向 `dpo_pairs_06b.jsonl`/sha null/tag rl-v23.4。修这一块（并补 raw log，P1）后可给 final sign-off。
- **Full 未启动**；即使修完 provenance，full 启动仍需用户明确授权，且 full guard 会再次检查 tag/commit/pairs/B_band。
- task-75 保持 in_progress；未跑 GPU。
