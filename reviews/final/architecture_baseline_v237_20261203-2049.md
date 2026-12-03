# v2.3.7 工件/版本链基线（持续角色 task-77）

- 审计人：项目架构师 / architect（持续任务；**只读**、未跑 GPU、未启动 full）
- 时间：2026-12-03 20:49（Asia/Shanghai）
- 快照：`HEAD = 89b1fbe`（`docs(rl): archive stale v2.3.6 gate PASS`，**未打 tag**）；最新 tag `rl-v23.7` → `9d1bec6`；`git status`：仅 2 个 untracked 评审基线文件（`reviews/final/audit_20261203-2050_v237_baseline.md`、`reviews/final/final_crosscheck_20261203-2052_v237_baseline_auditor3.md`）；`check_links.py` PASS；full 未启动（本地无 `outputs/rl_full`）。

## 0. 当前基线

```text
方案：v2.3.7（tag rl-v23.7 = 9d1bec6）
状态：v2.3.7 gate 重跑中；v2.3.7 gate PASS 工件尚未入库
canonical reports/gate/：已清空（v2.3.6 旧 PASS 已移入 reports/archive/gate_v236/ 并标“已作废”）
VERSIONS：status=gate_rerun_in_progress, git.commit=9d1bec6, git.tag=rl-v23.7
runs_index：仍是 v2.3.6 旧 gate run（run_id=gate_gate_s42_2f416f4_20261203-1652）
full guard：HEAD 已有 check_gate_contract.py + run_rl_full 版本/pairs/B_band 校验（拒绝旧 PASS）
full：未启动；C 14/14 仍在 reports/evidence/
```

## 1. 本轮已核（正向）

- `reports/gate/` 旧 v2.3.6 PASS（DPO pairs=2655）已从 canonical 路径删除，归档到 `reports/archive/gate_v236/`，README 明确“不得作为 full 放行依据” ✅（消除旧 PASS 误用风险）。
- `run_rl_full.sh` 在 HEAD 增加 `check_gate_contract.py`：校验 decision=PASS、`versions.git_tag`/`git_commit`、DPO pairs 路径与 sha 前缀、B_band sha 前缀；默认期望 `rl-v23.7`/`9d1bec6`/`086627fa`/`04c85336` ✅。
- v2.3.7 diff（9d1bec6）已把 gate DPO pairs 对齐 `dpo_pairs_06b_band.jsonl`（503/sha 0866…），并让 gate versions 可写 `GATE_COMMIT`/`GATE_TAG`/B_band sha ✅。
- 无 vLLM/pass@8 口径、E marker、C 证据、路径统一（`/workspace/outputs/rl_fix`）保持 ✅。
- tag `rl-v23.7` annotated → 9d1bec6；docs/link PASS。

## 2. 当前 P0（v2.3.7 full 放行前必须关闭）

| # | P0 | 证据/缺口 | 关闭条件 |
|---|---|---|---|
| P0-1 | **v2.3.7 gate PASS 工件尚未产生/入库** | `reports/gate/` 为空；`runs_index` 仍是旧 run；`VERSIONS status=gate_rerun_in_progress`；v2.3.7 gate 重跑在服务器进行中 | v2.3.7 全四方法 gate 重跑 PASS；collector 写入 `reports/gate/{decision,summary,versions,B_band_manifest,4 records,log}`；decision=PASS、40 checks/0 failed、DPO pairs=band 503/0866…、B_band 481/04c8…；runs_index 新增 v2.3.7 run |
| P0-2 | **版本链/tag 断裂** | 最新 tag `rl-v23.7=9d1bec6` **不含** post-tag 关键提交 `dfd8810`（gate contract guard）与 `89b1fbe`（旧 PASS 归档）；HEAD 89b1fbe 未打 tag。若 full 从 tag rl-v23.7 启动则 guard/归档不在 tag；若从 HEAD 启动则 VERSIONS 记录的 commit=9d1bec6 与实际 HEAD 不一致 | gate PASS 后创建包含 gate 工件 + contract guard + 归档的**新 clean tag**（如 `rl-v23.8`），并同步 `VERSIONS_MANIFEST.git.commit/tag`、`run_rl_full` 的 `GATE_TAG_EXPECTED/GATE_COMMIT_EXPECTED`；full 只用该 tag |
| P0-3 | **gate versions provenance 必须由重跑写入** | v2.3.7 `run_rl_gate.sh` 的 `git_commit/git_tag` 依赖 `GATE_COMMIT/GATE_TAG` 环境变量，默认 `unknown`；若操作时未 export，full contract 会失败（更安全但工件不可用）；旧 gate versions 的 `unknown`/旧 tag 不可复用 | gate 重跑命令显式 `GATE_COMMIT=<新tag commit> GATE_TAG=<新tag>`；检查 `gate/versions.json.git_commit/git_tag`、pairs_sha256=0866…、data_sha256.B_band=04c8…；与新 tag/VERSIONS 对齐 |
| P0-4 | **final sign-off / 用户启动授权缺** | preflight/status 均未记录用户授权；按用户要求当前不启动 full | 四方 final sign-off + 用户明确授权（外部流程）；未授权前 full 不执行 |
| P0-5 | **工作区未完全 clean** | 2 个 untracked 评审基线文件（非代码）；tag/HEAD 之外的文档提交需处理 | 提交/归档这 2 份评审；确认 `git status` clean、link PASS，再打新 tag |

## 3. 当前 P1（不阻断 gate 重跑，但 full 前/报告前）

1. `CURRENT_STATUS.md` 仍写 "`reports/gate/` 现存 v2.3.6 旧 PASS"，但 canonical 已清空 → 更新状态与入口。
2. `FULL_PREFLIGHT_FINAL_20261203.md` 仍为旧 preflight 状态；gate PASS 后更新为 v2.3.7 工件/VERSIONS/tag。
3. VERSIONS 的 base revision 仍是 repo 名/`sha_target` 本地 D:/ 口径；B_band/dpo band pairs 为 server-only 文件，需服务器 sha256 复核（481/503 与 04c8/0866）。
4. 预算双表（current §12 86–114/69–91 vs §18/preflight 61–79/65–85）仍未标历史；报告前统一。
5. `reports/archive/gate_v236/README.md` 文本含字面 “`n`n” 格式问题（非阻断）。
6. DAPO/DPO/PPO/GRPO 配方 P1 边界（replay/best/PPO500/dropout、DS shaped reward、batch_prompts=1 等）继续按既有报告口径在 full 报告中单列。

## 4. 后续监控清单（每版本）

1. 新 tag/commit 是否包含：gate 重跑脚本/contract guard/collector/VERSIONS/归档；
2. v2.3.7 gate PASS 工件是否替换 canonical `reports/gate/`，decision/40 checks/DPO band pairs/B_band sha/records/log 齐全；
3. `runs_index` 是否新增同一 run_id 的 gate PASS；`VERSIONS` 是否更新 status/commit/tag/pairs/B_band/adapter sha；
4. full 是否仍未启动（`outputs/rl_full` 不存在、无 GPU 动作）；
5. full 启动前：clean tag、contract guard、final sign-off/用户授权、C 证据、数据 server sha；
6. 每个版本在 `reviews/final/` 留一份 architecture 工件链审计（本文件为首版基线）。

> 本报告只写 `reviews/final`；task-77 保持 in_progress；未跑 GPU、未启动 full。
