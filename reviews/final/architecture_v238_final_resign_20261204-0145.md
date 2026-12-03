# v2.3.8 gate PASS 最终 re-sign（2026-12-04）

- 签核人：项目架构师 / architect（task-77 持续工件职责；**只读**、未跑 GPU、未启动 full）
- 时间：2026-12-04 01:45（Asia/Shanghai）
- 快照：`HEAD = 288426a`（`docs(rl): record full launch tag/commit in versions`，**未打 tag**）；`rl-v23.8 → 7bfe04f`（gate source tag）；`rl-v23.9 → 22cead7`（含 gate 工件/raw log 的 tag，但**不含** HEAD 的 VERSIONS full-tag 更新）；worktree 仅 2 个 untracked 评审文件；full 未启动（无 `outputs/rl_full`）。
- 上一轮：`reviews/final/architecture_v238_final_signoff_20261204-0140.md`（不通过，要求 commit 工件/修正 tag/provenance/raw log）。

## 结论：**有条件通过（final 工件内容已达标；tag/版本链还需最后 1 次对齐）**

上一轮 P0 已基本整改：gate canonical 8 文件+raw log、VERSIONS、runs_index 已入库并进 tag `rl-v23.9`；gate tag 对齐到 gate source commit；provenance 已改为 band pairs/0866 + gate source 7bfe04f/rl-v23.8；tmp 删除；contract 手工复跑 `GATE_CONTRACT_PASS`。**唯一剩余 P0 是 release tag 与 HEAD/VERSIONS full-tag 映射未对齐**：HEAD 288426a 未 tag，`rl-v23.9` 仍指 22cead7，导致 full 从 `rl-v23.9` 启动时 tag 内 VERSIONS 不含 `release_tag=rl-v23.9/release_commit=22cead7` 的 full-launch 映射。

## 1. 已核通过（对比上一轮 P0）

| 上一轮 P0 | 现状 |
|---|---|
| gate 工件未入库 | ✅ `reports/gate/` 9 文件（decision/summary/versions/B_band_manifest/4 train_record/run_rl_gate_v238.log）均在 commit 22cead7 与 tag `rl-v23.9` 树中；decision=PASS/46 checks/0 failed |
| tag 与 gate source commit 不一致 | ✅ `rl-v23.8→7bfe04f`（gate source）；`rl-v23.9→22cead7` 含工件；gate versions top-level `git_commit=7bfe04f`、`git_tag=rl-v23.8`；VERSIONS gate 块 `release_tag=rl-v23.9`、`release_commit=22cead7` |
| raw log 缺失 | ✅ `reports/gate/run_rl_gate_v238.log` tracked（22cead7）；log 内含 preflight/versions/final listing（首行 BOM 报错仅 shell 警告，gate 仍 PASS；P2 可清理） |
| provenance 自相矛盾 | ✅ gate `versions.json.provenance.git` = `{commit:7bfe04f, tag:rl-v23.8}`；`provenance.dpo_pairs` 为 band path/sha0866/rows503；top-level `data_sha256.B_band=04c8…` |
| tmp/脏工作区 | ✅ `_gate_decision_tmp.json` 已删除；代码/工件 worktree clean（仅 2 份 untracked 同行评审） |
| VERSIONS/runs_index | ✅ VERSIONS status=`gate_pass`；runs_index 含 `gate_gate_s42_7bfe04f_20261204-0112`（PASS/46/0/tag/commit） |
| contract | ✅ 手工复跑 `scripts/check_gate_contract.py --decision … --versions … --tag rl-v23.8 --commit 7bfe04f --pairs-sha-prefix 086627fa --bband-sha-prefix 04c85336` → **GATE_CONTRACT_PASS** |
| C/full | ✅ C evidence n=300/pass@1=0.1333/timeouts=0；full 未启动 |

## 2. 剩余 P0（final re-sign 前最后一步）

| # | P0 | 证据/影响 | 关闭条件 |
|---|---|---|---|
| P0-1 | **release tag/HEAD/VERSIONS full-tag 未对齐** | HEAD `288426a` 在 `rl-v23.9` 之后，新增 VERSIONS `git.release_tag=rl-v23.9`/`release_commit=22cead7`；`rl-v23.9` 的树仍只有旧 VERSIONS（release 字段缺）。full 若从 `rl-v23.9` 启动，tag 内 VERSIONS 无 full-launch 映射；若从 HEAD 启动则未经 tag | 将 `rl-v23.9` 移到 288426a（或新建 tag，如 `rl-v23.10`），使 **tag 树包含 gate 工件 + VERSIONS full-tag 映射**；或在 tag 内补该 VERSIONS 变更；full 只用该 tag |
| P0-2 | **VERSIONS `git.note` 仍写旧 release target** | `git.note="gate source commit; release tag target 42a69dc"`，而实际 gate source=7bfe04f、release tag=rl-v23.9→22cead7/HEAD 288426a；与 `release_tag/release_commit` 字段矛盾 | 更新 note（或改为“gate source commit + release tag rl-v23.9 target 22cead7/HEAD 288426a”），并与 P0-1 一起提交/tag |
| P0-3 | **full 启动前 final sign-off/用户授权** | full 未启动；无用户明确授权记录 | 用户明确授权后才启动；本报告为技术/工件侧条件通过，不代签用户授权 |

## 3. P1（不阻断 re-sign，full 启动/报告前建议）

1. `CURRENT_STATUS.md` 旧正文仍写“v2.3.8 gate 重跑中 / canonical reports/gate 为空”，虽末尾追加了 2026-12-04 gate PASS 段；需以追加段为准并清理旧句。
2. `FULL_PREFLIGHT_FINAL` 旧 §9 仍写 `VERSIONS: PARTIAL / clean tag: PENDING`，与追加状态段矛盾；建议整体改 v2.3.8 PASS 版。
3. VERSIONS `git.tag=rl-v23.8`（gate tag）与 `release_tag=rl-v23.9`（full tag）并存，建议在文档中明确“gate source tag vs release/full tag”，避免报告引用混淆。
4. raw log 首行 `#!/usr/bin/env: No such file or directory`（BOM 问题）虽非致命，建议后续 runner 保存前 strip BOM。
5. 两份 untracked 同行评审（`audit_20261204-0148_v238_full_launch_signoff.md`、`full_signoff_v238_final_20261204.md`）需提交/归档；保持 clean。
6. gate checks=46；旧文档若仍写 40 checks，需按版本更新。

## 4. 最终答复

- **通过/有条件/不通过：有条件通过。**
- 技术/工件侧：gate PASS 工件、raw log、provenance、contract、VERSIONS gate_pass、runs_index、C 证据均已核通过；**只差 P0-1/P0-2 的 release tag/VERSIONS full-tag 对齐**。
- **完成后可 final sign-off；full 启动仍需用户明确授权。** full 未启动；本轮未跑 GPU、未启动 full。

> 本报告写 `reviews/final`；task-77 持续工件审计保持 in_progress。
