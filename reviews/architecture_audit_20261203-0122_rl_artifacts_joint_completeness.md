# 联合评审：RL 方案工件 / 可复现完整性（v2.2）

- 评审人：项目架构师 / architect（task-55；**只读**：只写本文件，未改代码/配置/数据、未跑 GPU）
- 时间：2026-12-03 01:22（Asia/Shanghai）
- 快照：`HEAD = tag rl-v22-gate = 89dbd88`（`docs(rl): record gate-entry approval`；8cc331a 的 gate-entry 修正 + 审批记录均在该 tag 历史中）；工作区 **5 个 untracked**；`check_links.py` **PASS**；`pytest tests -q` **212 passed**。
- 对象：`data/manifests`、`run_rl_gate.sh`/`check_gate.py`/`make_gate_summary.py`、versions、`DAPO_FULL_SMOKE.md`、PREREG/FROZEN v2.2、当前 git/tag、`configs/server/tuning/rl_fix`、`reports/figures`、`results/aggregated`。

## 0. 结论：**有条件通过**（gate 阶段可继续；**full 实验前必须关闭 P0-1..P0-4**；final sign-off 前补 P1）

- **数据版本：通过**（10 个 split 本地 sha256 全部与 `data/manifests` 逐项一致；交集/full sha/server_block 齐全）。
- **adapter / tokenizer / base-model 版本：不通过**（仅路径，无任何入库 hash/manifest；local server-A2 adapter 可算得 `380ffcb5…` 但无参考值绑定）。
- **gate 输出闭环：不通过（未落地）**（gate 已批准但未跑/未回传；`reports/gate/`、`results/runs/runs_index.json` 不存在；无 collector/run_id；versions 字段不全）。
- **full/LOO/abstention runner 映射：不通过（未实现）**（只有 gate runner；full 2-seed 配置、LOO runner、abstention runner、equal-token/aggregate/pass@8 接入均缺）。
- **图表可重算：不通过**（`make_figures.py` 数字硬编码，不读 JSON；无 `reports/figures/INDEX.md`；`aggregate_results.py` 写死 `/workspace`，本地不可重跑）——**不阻塞 gate，但阻塞 full 报告/final sign-off**。
- **额外 P0（安全）**：仓库根有 untracked `_venv_check.py`，内含服务器 host/port/root 凭据（密码仅 base64 编码、非加密），且未被 `.gitignore` 覆盖；公开仓库若 `git add -A` 会泄露。**必须删除文件、轮换凭据、加 ignore**。

## 1. 数据版本可审计性（通过）

- `data/manifests/` 已入库：`RL_SPLIT_MANIFEST.json`（10 files：rows/path/full sha256/generator/seed/pair_intersections/server_block）、`D1_D2_manifest.json`、`K12_manifest.json`、`E_business_manifest.json`、`B_band_manifest.json`、`README.md`。
- 本审查重算：10/10 split 的本地文件 **sha256 与 rows 全匹配**；`B_band_local.jsonl`（32 行、smoke）与 `B_band_manifest.json` 的 sha/rows 一致 ✅。
- `server_block` 记录 D1/D2/K12/E_gsm8k/E_business 的 server sha256 + `uploaded_at`；此前已核 server sha 与本地行 `json.dumps(ensure_ascii=False)` 规范化重算一致（语义同数据）✅。
- 小缺口（P1）：
  1. `reports/RL_DATA_SPLIT_MANIFEST.md` 仍是旧 8 组/[:16] 摘要，未含 E_gsm8k/E_business、未指向 `data/manifests`（建议改为"指向 JSON 的人读摘要"）。
  2. `build_manifests.py` **不生成 server_block**；已入库的 server_block 是手工回填，重跑脚本会得到不同 manifest（建议加 `--server-block`/`--check` 或 canonical_sha256 字段）。
  3. 方案 §11 写 `data/manifests/splits_manifest_v2.json`，实际文件名为 `RL_SPLIT_MANIFEST.json`（命名对齐或改方案）。
  4. `B_band_manifest.json` 当前仍是本地 smoke（32 行/limit 120），gate 会由 `run_rl_gate.sh` 重写；需 gate 后回传/入库（gate 会写 repo 工作区，见 P0-2）。

## 2. adapter / tokenizer / base model 版本（P0-4，未闭环）

- 现状：配置与脚本只记录**路径**（`/workspace/models/Qwen3-0.6B-Base-ms`、`/workspace/outputs/a2_lora_r64`）；`versions.json` 只在 **gate 运行时**由服务器计算 `adapter_sha256`/`pairs_sha256`，**仓库内没有任何已入库的 adapter/tokenizer/base-model 版本清单**。
- 本地存在 `outputs/a2_lora_r64_server/adapter_model.safetensors`（161,533,160B），本审查算得 sha256=`380ffcb5917671afd4ce596e9626e0b810537f5a7f412f7d85271b73aecbbd94`，但无任何 committed 参考值可绑定；tokenizer 文件/版本未记录；base model 的 HF repo/revision 未记录。
- 影响：gate/full 的结果无法严格绑定到某个 SFT adapter/tokenizer 版本；full 2-seed 若复用不同服务器副本无法判断是否同一起点。
- 最小补齐：新增 `reports/VERSIONS_MANIFEST.json`（或 `data/manifests/adapter_manifest.json`）：
  `{base_model:{repo_id,revision,local_path}, tokenizer:{files_sha256,tokenizer_version}, sft_adapter:{path,sha256,adapter_config}, sft_run:{config,git_commit,tag}, dpo_pairs:{path,sha256}}`；`run_rl_gate.sh`/full 脚本把该 manifest 路径写入 versions；gate 后入库。

## 3. gate 版本 / 输出闭环（P0-2）

- 代码版本：gate 代码在 tag `rl-v22-gate` 内（8cc331a 修正 + 89dbd88 审批记录）✅；`check_gate.py` 的 DPO `acc>0`、DAPO clipfrac 诊断、B_band manifest 生成均已核 ✅；mock PASS 路径本地存在（`outputs/rl_smoke/mock_gate_decision_pass.json`，36 checks 全 pass）但 **outputs/ 被 gitignore，mock 证据未入库**。
- 实际 gate：**未跑/未回传**——无 `outputs/rl_fix`、无 `artifacts/server/rl_fix`、无 `reports/gate/`、无 `results/runs/runs_index.json`；`B_band_manifest` 仍 smoke；`reports/gate/gate_summary.json`（方案 §11）不存在。
- 输出闭环缺口：
  1. `run_rl_gate.sh` 只把 `versions/gate_summary/gate_decision/band_stats` 放服务器 `$OUT`，**无 collector/回传入库步骤**；`B_band_manifest.json` 写回 repo 路径但没有"gate 后提交"约定。
  2. `versions.json` 缺：**run_id**、git tag/commit（服务器无 `.git` 时 `git rev-parse` 会得到 `unknown`）、tokenizer hash/version、B/B_band/E data sha、`band_stats_sha256`；`data_sha256` 仅 D1/D2。
  3. `gate_summary.json`/`gate_decision.json` 不引用 versions/manifests 路径与 hash；无"结果 ← 数据/配置/代码版本"的串联。
  4. 无 `run_id` 命名：`$OUT=/workspace/outputs/rl_fix` 固定，2 seed/重跑会覆盖；eval 文件名仍 `a2_sft_D.json/…/*_D.json`（实际评 D1）。
- 最小补齐：`run_id=<method>_<stage>_s<seed>_<git7>_<ts>` + `results/runs/runs_index.json`（入库轻量索引）；`scripts/collect_rl_artifacts.py` 在 gate 末尾把 `versions/gate_summary/gate_decision/band_stats/B_band_manifest` 拷到 `reports/gate/`（并写出 gate 结果摘要），随 gate PR 提交；versions 补齐字段。

## 4. full / LOO / abstention 的 runner/config/命名映射（P0-3）

- 现有 configs（`configs/server/tuning/rl_fix/`）：DPO/GRPO/PPO **只有 gate** 配置；DAPO 有 `gate/full` + 4 个 LOO 配置；**没有 DPO/PPO/GRPO 的 full（2 seed）配置**。
- Runner：仓库只有 `run_rl_gate.sh`；**没有 `run_rl_full.sh`、`run_rl_loo.sh`、`run_rl_abstention.sh`**。方案 §9 的 6/7/8 步（full 2 seed → LOO → abstention）没有可执行入口。
- Abstention：`scripts/eval_risk_coverage.py` 参数/输出已具备（K12_calib 选 τ、E/E_business 评 coverage/CI/MDE/target-risk），但**没有任何 runner 调用它**；无输出目录/命名/CI 表约定。
- 附带核算链路未接入：`equal_token_ledger.py`、`aggregate_stats.py`（paired bootstrap 10k/MDE）、pass@8（`eval_vllm.py` 支持但无 v2.2 runner）、`aggregate_results.py`（写死 `/workspace`，本地不可重跑）。
- 影响：full 实验开始后无法保证"同数据/同 token/2 seed/同 eval/可回算"；full/LOO/abstention 的结果无法从仓库复现。
- 最小补齐：
  1. `configs/server/tuning/rl_fix/full_{dpo,grpo,ppo}.yaml`（2 seed：seed 42/43；max_steps 与预算表一致）+ 现有 `dapo_06b_full.yaml`；
  2. `scripts/run_rl_full.sh`（method×seed 循环、versions/run_id、D1/D2/E 评测、equal-token ledger、pass@8）、`run_rl_loo.sh`（4 LOO 配置 × eval）、`run_rl_abstention.sh`（SFT/GRPO/DAPO × K12 τ → E_business）；
  3. `configs/server/tuning/rl_fix/README.md` 扩成完整映射表：`policy → config → run_id/output → eval JSON → 报告表/图`；
  4. 结果命名 schema：`results/runs/<run_id>/{train_record,versions,train_log}.json` + `results/aggregated/<stage>/*.json`，图表从该 schema 重算。

## 5. 图表/表格可重算（P1，full 报告/final sign-off 前必须）

- `scripts/make_figures.py` 仍是"硬编码最终数字"：`vals = [...]`（:81、:193 等），**不读取任何 JSON**；`reports/figures/README.md` 声称"由 make_figures 根据最终有效结果生成"与实际不符；无 `reports/figures/INDEX.md`（方案 §11 要求）。
- `scripts/aggregate_results.py` 写死 `ROOT=/workspace`（:6/:14），本地不能重跑；无 v2.2 的 `make_tables.py`；当前只有旧版 fig1–fig5（P1–P5），无 gate/full/LOO/risk–coverage 图。
- 最小补齐：`make_figures.py --source results/aggregated`（或新建 `make_figures_v22.py`）从 `FINAL_ALL_RESULTS.json`/新 `results/aggregated/` 读数并断言；`reports/figures/INDEX.md` 记录"图 ← 源 JSON/字段 ← 生成脚本 commit"；`make_tables.py` 从同一源生成报告表；v2.2 新图（gate 判据、full vs SFT、LOO、risk–coverage）同规则。

## 6. git / tag / 清洁与安全（P0-1）

- `HEAD = tag rl-v22-gate = 89dbd88`（lightweight tag）；8cc331a 的 gate 修正包含在 tag 历史内，gate 审批记录也已入 tag；`git status` 有 **5 个 untracked**。
- **`_venv_check.py`（仓库根，untracked）含真实服务器 host/port/root 账号与密码（base64 编码，非加密）**；`.gitignore` 只覆盖 `.env/*.key/*credentials*`，不覆盖该文件。当前未入库（历史未 commit），但一次 `git add -A` 即会泄露到公开仓库，且文件已在工作区明文存在。**P0：删除该文件、轮换/作废该服务器密码、补 `.gitignore` 规则（如 `_venv_check.py`、`*_check.local.py`）；确认 `git log --all -- _venv_check.py` 为空后再提交。**
- 另 4 个 untracked：`reports/RL_FORMULAS_OBSIDIAN.md`、`reports/RL_METHOD_COMPARISON_OBSIDIAN.md`（应决定入库或 ignore）；2 份其他评审报告（应由 Lead 统一提交）。full/gate 前应恢复 clean tree。
- 另：`reports/INDEX.md` 最后更新 2026-11-30（未列 v2.2/PREREG/gate/manifests/smoke）；root README/PROJECT_STRUCTURE/data README/DATA_CARD 未登记 D1/D2/K12/E_business；FROZEN:4 仍写"gate-entry 审批正在落定"（89dbd88 已记录批准）；`reviews/INDEX.md:3` 仍 54 文件口径（实际 root reviews 28 文件 + 归档，12-02/12-03 报告未索引）；`artifacts/MANIFEST.md` 仍是 2026-11-30 版本，未登记 RL gate/rl_fix 产物。均为 P1（但 full 前建议一并更新）。

## 7. P0 清单（full 前必须关闭）

| # | P0 | 最小补齐 |
|---|---|---|
| P0-1 | 凭据泄露风险 + 工作区不 clean | 删除/ignore `_venv_check.py`、轮换服务器密码；决定 2 个 Obsidian 文档入库/ignore；提交 2 份评审报告；恢复 clean tree（tag/HEAD 记录） |
| P0-2 | gate 输出闭环未落地 | `run_id` + `results/runs/runs_index.json`；`scripts/collect_rl_artifacts.py` 把 `versions/gate_summary/gate_decision/band_stats/B_band_manifest` 回传 `reports/gate/` 并提交；versions 补 git tag/commit、tokenizer hash、B/B_band/E sha、band_stats sha；gate_summary/decision 引用 versions/manifest |
| P0-3 | full/LOO/abstention runner 映射缺失 | 新增 full（DPO/GRPO/PPO 2 seed）配置与 `run_rl_full.sh`/`run_rl_loo.sh`/`run_rl_abstention.sh`；README 完整 mapping；接入 equal-token ledger/aggregate_stats/pass@8；结果命名 schema |
| P0-4 | adapter/tokenizer/base-model 版本未入库 | `reports/VERSIONS_MANIFEST.json`（base repo/revision、tokenizer files sha、adapter sha256、SFT config/commit/tag、pairs sha）；gate/full 引用并在 gate 后提交 |

## 8. P1 清单（gate 后 / final sign-off 前）

1. 图表/表格重算（§5）：make_figures 读 JSON、figures/INDEX、make_tables、v2.2 图；`aggregate_results.py` 本地化。
2. data 文档：`RL_DATA_SPLIT_MANIFEST.md` 补 E_gsm8k/E_business + 指向 `data/manifests`；`build_manifests.py` 支持 server_block/canonical/--check；`splits_manifest_v2` 命名对齐。
3. gate summary/decision 与 versions/manifest 串联；mock PASS 小证据入库（否则审批证据只在 gitignored outputs）；B_band manifest smoke→gate 版本回传。
4. eval 输出命名 `*_D`→`*_D1`（gate/full 同步）；results 目录 schema + `results/raw`/`artifacts/server` 回传登记。
5. `reports/INDEX.md`、root README/PROJECT_STRUCTURE、`reviews/INDEX.md`、`data/README.md`/`DATA_CARD.md`、`artifacts/MANIFEST.md` 更新到 v2.2/gate/full。
6. FROZEN:4 状态改"gate-entry 已批准，gate 进行中/待跑"；方案 §12 状态与真实 gate 状态同步（当前写"未开跑/P5 运行"）。
7. SFT P5 完成 marker/记录（`ALL_SEEDS3_DONE`、P5 最终记录）入库或在 gate 前明确服务器状态；本轮仓库内无 P5 完成证据。
8. 2 seed/预算/LOO 砍序记录：full 2 seed 只有 1 df 的统计边界需在报告注明（PREREG 已有规则，README/报告未落）。

## 9. 最小工件补齐顺序（建议）

1. P0-1 安全清理（当天）→ 2. P0-2 gate 产物收集（gate 跑前后各一次）→ 3. gate 跑（P5 结束后，按 FROZEN/预注册）→ 4. P0-4 adapter/version manifest + P0-3 full/LOO/abstention runner（gate PASS 后、full 前）→ 5. P1 图表/索引/文档（full 报告前）。

## 10. 直接回答

- **当前工件是否完整：否（有条件通过）**。数据层已可审计；adapter/gate/full/图表层仍有 P0。
- **gate 阶段：可继续**（tag `rl-v22-gate`=89dbd88 已含 gate 修复；P5 结束后按预注册跑；但 gate 产物必须按 P0-2 回传入库才算闭环）。
- **full 阶段：当前不允许启动**，需先关闭 P0-1..P0-4（安全清理、gate 输出闭环、full/LOO/abstention runner 映射、adapter/tokenizer 版本清单）。
- **final sign-off：待 gate PASS + P1 图表/报告重算完成后另审**。
