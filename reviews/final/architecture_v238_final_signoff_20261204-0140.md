# v2.3.8 gate PASS 最终工件/版本链签核（2026-12-04）

- 签核人：项目架构师 / architect（task-77 持续工件职责；**只读**、未跑 GPU、未启动 full）
- 时间：2026-12-04 01:40（Asia/Shanghai）
- 快照：`HEAD = d137924`；tag `rl-v23.8` → `42a69dc`；gate `versions.json.git_commit = 7bfe04f`（gate source commit，7bfe04f 是 tag 的祖先）；工作区 **dirty**：`M VERSIONS_MANIFEST.json`、`M runs_index.json`、`?? reports/gate/`（8 文件全 untracked）、`?? _gate_decision_tmp.json`、`?? reviews/final/full_signoff_v238_20261204.md`（auditor2）；full 未启动。
- 对象：`reports/gate/`、`reports/VERSIONS_MANIFEST.json`、`results/runs/runs_index.json`、`run_rl_full` contract、`check_gate_contract.py`、PREREG/FROZEN/current、C 证据。

## 结论：**不通过（当前不能 final sign-off / 不得启动 full）**

**gate PASS 内容本身已核通过**（46 checks、0 failed；EOS 统一 last20；C 14/14；full 未启动），但**final sign-off 的工件/版本链不成立**：gate PASS 工件、VERSIONS、runs_index 均未提交；tag 与 gate source commit 不一致；raw gate log 仍缺；worktree dirty。修复并重签前不得 final sign-off、不得启动 full。

## 1. 已核通过的技术/内容项

- `gate_decision.json`：**PASS，46 checks，0 failed**；EOS：GRPO last20=0.7125、PPO=0.5375、DAPO=0.7125（last-step diagnostic 0.75/0.50/0.375）；reward/KL/clipfrac/NaN/DPO/PPO value 等硬判据均 PASS。
- `gate/versions.json`：top-level `git_commit=7bfe04f`、`git_tag=rl-v23.8`、pairs=`dpo_pairs_06b_band.jsonl`（sha 0866…）、`data_sha256.B_band=04c8…`、`config_sha256` 记录。
- `B_band_manifest.json`：rows=481、sha 04c8…；`runs_index` 新增 run_id=`gate_gate_s42_7bfe04f_20261204-0112`（PASS/46/0/tag/commit）。
- C 证据仍在 `reports/evidence/`（n=300、pass@1=0.1333、timeouts=0）；`outputs/rl_full` 不存在（full 未启动）。
- 文档已同步三方法口径：PREREG §10.9、FROZEN:62、current §20 均写 GRPO/PPO/DAPO 统一 last20、阈值不变、失败拒绝 full；v2.3.7 FAIL 归档仍在。
- `run_rl_full.sh` contract 期望 `rl-v23.8`/`7bfe04f`；`check_gate_contract.py` 会校验 decision/tag/commit/pairs/B_band；旧 PASS 会被拒绝。

## 2. P0（final sign-off 前必须关闭）

| # | P0 | 证据/问题 | 关闭条件 |
|---|---|---|---|
| P0-1 | **gate PASS 工件未入库** | `reports/gate/` 8 个文件全 `??` untracked；`VERSIONS_MANIFEST.json`/`runs_index.json` 为 `M` 未提交；tag `rl-v23.8` 的树中没有 `reports/gate/`（`git ls-tree` 为空）；`_gate_decision_tmp.json` untracked | 提交 `reports/gate/`（decision/summary/versions/B_band_manifest/4 records/log）+ VERSIONS + runs_index；删除临时文件；worktree clean |
| P0-2 | **tag 与 gate source commit 不一致** | tag `rl-v23.8`→`42a69dc`；gate versions/runs_index 的 commit=`7bfe04f`；tag 树不含 gate 工件；`42a69dc` 只是 docs/runner BOM 删除等后续提交 | 二选一：① 在含 gate 工件的新 commit 上打 tag（并把 `7bfe04f` 记作 gate source commit / release tag 指向新 commit，写清三段 commit 关系）；② 在最终 tag 上重跑一次 gate 使 tag==gate source；同时更新 VERSIONS/contract expected |
| P0-3 | **raw gate log 缺失** | `reports/gate/` 只有 decision/summary/versions/B_band/4 records，无 `run_rl_gate.log`；raw log 待补；`.gitignore *.log` 需 force-add | 补 `run_rl_gate_v238.log`（及必要的 PPO/GRPO/DAPO log）到 `reports/gate/` 或 `reviews/final/gate_v238_pass/`，`git add -f` 入库；与 decision 的 46 checks 对应 |
| P0-4 | **gate `provenance.git` 块仍为旧值** | top-level 已是 7bfe04f/rl-v23.8，但 `versions.json.provenance.git={commit:"", tag:"rl-v23.4"}`；内部 provenance 与 top-level 自相矛盾 | 回填 `provenance.git={commit:7bfe04f,tag:rl-v23.8}` 或明确“provenance base/tokenizer 副本 vs gate source commit”口径；gate 重跑/重签后一致 |
| P0-5 | **状态文档过期** | `CURRENT_STATUS.md` 仍写“v2.3.8 gate 重跑中/PASS 工件待回传”；`FULL_PREFLIGHT_FINAL` 仍是 v2.3.6 快照 | 改为“v2.3.8 gate PASS 46/0、工件入库、full 未启动/待 final sign-off”；同步 INDEX/preflight 状态 |
| P0-6 | **final sign-off/用户 full 启动授权** | 当前无用户授权记录；full 未启动 | 团队 final sign-off（本报告为“不通过，整改后重签”）+ 用户明确授权后才启动 full |

## 3. P1（不阻断 P0 整改，full 前建议）

1. `_gate_decision_tmp.json` 来自 1:24 临时产物，应与 canonical 核对后删除；避免遗留旧 decision。
2. `VERSIONS_MANIFEST.git` 字段写 gate source commit=7bfe04f、release_commit=42a69dc；建议在 `gate` 块额外记录 `release_tag_target` 与 `gate_source_commit`，避免 full 报告引用歧义。
3. `eos_count_total` 仍用 `round(rate*samples)` 反推（P1 舍入偏差）；后续可改整数计数，但不影响本 gate 结论。
4. gate checks 从 40→46；文档/preflight 中出现的“40 checks”需按版本更新（当前 CURRENT_STATUS 已写预期 46）。
5. DAPO gate D1=.22 vs GRPO .20 只是单 seed/40 步信号，full 2 seed 前不得写“DAPO 显著”；PPO .18>SFT .1733 也只作 gate 链路证据。
6. raw log 之外，建议把 v2.3.8 PASS 的 `run_id/tag/commit` 写入 `results/runs/runs_index.json` 后一并提交（当前新条目已在未提交 diff 中）。

## 4. 最终签核

- **通过/有条件/不通过：不通过（当前）。**
- **原因**：gate PASS 内容已核，但 final 工件/版本链尚未冻结——工件未提交、tag≠gate source commit、raw log 缺失、provenance 自相矛盾、worktree dirty；在此状态下签 final sign-off 或启动 full 会破坏可复现性。
- **整改后可签**：完成 P0-1..P0-5 后重新提交本签核；full 启动仍需 P0-6 的用户授权。本报告未启动 full、未跑 GPU。

> 本报告写 `reviews/final`；task-77 持续工件审计保持 in_progress。
