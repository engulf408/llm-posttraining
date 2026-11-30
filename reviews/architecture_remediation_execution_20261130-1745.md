# 架构整改执行记录（阶段 0+1+2）

- 执行人：项目架构师 / architect（task-24）
- 执行时间：2026-11-30 17:35–18:0x（**当前 A100 已停止，本地执行，未跑 GPU**）
- 依据：`reviews/architecture_audit_20261130-1503_three_projects.md`（问题清单）+ `reviews/architecture_remediation_plan_20261130.md`（方案）+ 用户/Lead 确认的决策
- 范围：**阶段 0（安全/卫生）+ 阶段 1（文档/索引）+ 阶段 2（B-lite 项目分项）**
- 约束遵守：**未 commit**（由 Lead 复核后提交）；未改 `docs/design/current/`、未改项目 1 代码/数据、未改 archive、未改历史审计报告正文、未跑 GPU。

## 0. 用户/Lead 已确认的决策（本记录据此执行）

1. 仓库将**公开**；**历史 commit 不改写**，只处理当前文件（脱敏/忽略）。
2. 服务器原始 **preds/大 JSON 不全量回传 git**；只提交 aggregated metrics + 关键 JSON（A100 GRPO train record / GSM8K / MATH-500 eval、FINAL_ALL_RESULTS、P1_P5_summary）+ server manifest；原始件继续 gitignore。
3. **项目 1 / 项目 2 成项分开**；根目录只放共享内容（README/TEAM/docs/reviews）。
4. 项目级审计从根 `reviews/` 移到各项目 `reports/audits/`（`git mv`，不改正文）；根 `reviews/` 只留跨项目。
5. `.gitignore` 增加 .idea/.run/artifacts server 原始/results local/凭据。
6. 更新入口文档/INDEX/requirements/configs README/data README/fixtures；不跑 GPU，改后跑本地 pytest + link checker；**不 commit**。

## 1. 阶段 0：安全/卫生

| # | 动作 | 证据/结果 |
|---|---|---|
| 0.1 | 根 `.gitignore` 重写：IDE（`.idea/`、`.vscode/`、`.pytest_cache/`）、凭据（`.env*`、`*.pem`、`*.key`、`id_rsa*`、`credentials*.json`、`.ssh/`）、大件（`projects/*/outputs/`、`artifacts/server/`、`data/raw|processed/`、`*.safetensors` 等）、`.run/`、`projects/*/results/local/`、`_start_*.py` | `.gitignore`（已修改） |
| 0.2 | project2 `.gitignore` 同步：`.run/`、`artifacts/server/`、`results/local/`、`outputs/`、`artifacts` 大件 | `projects/project2-posttrain/.gitignore`（已修改） |
| 0.3 | 取消跟踪机器相关 PyCharm run 配置（文件保留本地） | `git rm --cached projects/project2-posttrain/.run/Local_Debug_SFT.run.xml`（已 staged `D`，worktree 文件仍在，现被 ignore） |
| 0.4 | 服务器 IP 脱敏（只改当前文件，不改历史 commit）：`BUGS_AND_LESSONS.md:197`、`architecture_audit_...md` 3 处 | 现值为 `117.50.x.x`；`grep` 确认当前 tracked 文件无剩余公网 IP |
| 0.5 | 凭据扫描：`.env/私钥/token/password` 模式 | 无凭据内容；命中仅为 `credentials.json` **路径引用**与 SDK 字段名（`public_key/private_key` 从用户目录读取，未入库） |
| 0.6 | 根目录临时脚本 `_start_d1_a100.py` | 已由 Lead 在整改前移出仓库（当前根目录无该文件）；`.gitignore` 增加 `_start_*.py` 兜底 |

## 2. 阶段 1：文档/索引/复现

| # | 产出/修改 | 说明 |
|---|---|---|
| 1.1 | 根 `README.md` 重写 | 真实状态（4090+A100 全部完成）、关键结果表、成项分开的目录树、边界、公开仓库纪律、下一步 |
| 1.2 | `TEAM.md` 重写 | 角色不变；新增「审计报告放置规则」（根=跨项目、项目级=reports/audits）+「公开仓库纪律」+ 2026-11-30 状态快照 |
| 1.3 | `docs/00_index.md` 重写 | 5 分钟入口指向新结构（项目 1/项目 2/审计/面试/架构）；项目 2 结果入口（FINAL_RESULTS / aggregated / audits） |
| 1.4 | `projects/project2-posttrain/README.md` 重写 | 项目定位/关键结果表/目录职责/复现/数据命名/限制；原先"骨架/P0 未启动/不跑 GPU"等过期表述全部移除 |
| 1.5 | `reviews/INDEX.md` 重写 | **56 文件**（42 md + 14 辅助）总索引；§2 根跨项目 5 份、§3 项目 1（13 文件）、§4 项目 2（37 文件）；含 P0 4 份与本轮架构审计；迁移说明；维护规则 |
| 1.6 | `projects/project2-posttrain/reports/INDEX.md` 新建 | P0/P1/P3/P4/P5/最终结果/A100/审计/运维/证据目录的映射（含"阶段名 P0/P1_P5 为历史编号"说明） |
| 1.7 | `projects/project2-posttrain/requirements.txt` 新建 | 本地 CPU / GPU 训练 / vLLM / 数据下载 / 服务器运维 分组与环境基线（版本来源：BUGS 环境行 / setup 脚本 / global_frozen） |
| 1.8 | `projects/project2-posttrain/configs/README.md` 新建 | `local/` vs `phase_a|p3|p4`（`/workspace`）路径约定、env 覆盖、命名规则 |
| 1.9 | `projects/project2-posttrain/data/README.md` 新建 | 目录/入库规则、canonical `MATH-*/TUNE-*` ↔ 短名 `A–H` **硬链接别名**说明、A6/A6′、重建命令、fixtures |
| 1.10 | `projects/project2-posttrain/results/raw/README.md` 新建 | 服务器原始 preds/大 JSON 为何不入库、原始件位置、如何复核报告数字 |
| 1.11 | `projects/project2-posttrain/artifacts/MANIFEST.md` 新建 | server manifest：原始件清单/大小、入库等价证据（逐字节对应）、local 小结果、复现路径 |
| 1.12 | `docs/design/FROZEN.md` **仅路径/放置措辞更新**（未改冻结内容/日期/规则） | 4 份权威设计的设计审计链接指向 `projects/project2-posttrain/reports/audits/`；补充"项目级审计写各项目 reports/audits" |
| 1.13 | 同步脚本/报告中的移动路径 | `reports/FINAL_RESULTS_20261130.md` 数据来源改 `results/aggregated/` + `artifacts/server/a100/`；`scripts/aggregate_results.py` 增加本地映射注释；`scripts/make_tuning_configs.py` 输出改 `results/aggregated/tuning_plan.json`；`scripts/smoke_*.py` 默认数据改 `data/fixtures/` |
| 1.14 | 测试 fixtures 化（P1-3） | 新增 `data/fixtures/gsm8k_dev_sample.jsonl`（40 条，来自项目 1 dev 的只读样本）与 `math500_dev_sample.jsonl`（40 条）；`tests/test_verifiers.py` 改读 fixtures（不再依赖项目 1 gitignored 数据）；`tests/test_splits.py` 增加 processed 缺失时整体 skip |

## 3. 阶段 2（B-lite）：项目分项/目录重排

| # | 动作 | 结果 |
|---|---|---|
| 2.1 | `server_artifacts/` → `artifacts/server/`（物理移动，保留内容） | 完成（50.5MB，仍被 ignore；`a1/`、`a100/`、`d1/`(空)、`final/` 原样） |
| 2.2 | 服务器关键 JSON 入库（决策：只保留 key JSON） | `results/aggregated/a100/`：`a100_grpo_17b_train_record.json`、`_gsm8k.json`（1.39MB）、`_math500.json`（0.61MB）；与 `artifacts/server/a100/` 原件对应（MANIFEST） |
| 2.3 | `results/` 分层 | `aggregated/`：`FINAL_ALL_RESULTS.json`、`final_summary.json`、`P1_P5_summary.md`（从 reports/ 移入）、`tuning_plan.json`、`a100/`；`raw/README.md`（原始件说明，不入库）；`local/`（`local_metrics.jsonl` 移入，gitignored）；`smoke/` 保持（历史证据） |
| 2.4 | 项目级审计迁移（`git mv`，**正文零改动**） | 50 文件：项目 1 → `projects/sft-peft-lab/reports/audits/`（13 = 3 报告 + 10 辅助）；项目 2 → `projects/project2-posttrain/reports/audits/`（37 = 33 报告 + 4 辅助）；根 `reviews/` 只剩跨项目 5 份 + INDEX |
| 2.5 | 根 `reviews/` 结构 | 5 份：架构审计、整改方案、本执行记录、面试联合评估 2 份；`INDEX.md` 重写指向新位置 |
| 2.6 | 删除多余占位 `.gitkeep`（目录已填充） | 项目 2 的 configs/data/reports/results/scripts/src 共 6 个 |
| 2.7 | artifacts/local 小结果 | `artifacts/local/local_debug_a1_train_record.json`（本地 1-step 调试记录，来自被忽略的 outputs/） |

## 4. 验证结果（本地，无 GPU）

| 验证项 | 命令 | 结果 |
|---|---|---|
| 单测 | `E:\anaconda\envs\qwen\python.exe -m pytest tests -q`（project2 目录） | ✅ **200 passed**（约 5.5s，CPU；含 verifier fixtures 回放 40+40 条） |
| 链接检查 | `python docs/architecture/check_links.py` | ✅ **PASS**：扫描 103 个 md / 1058 条引用，**MUST 集合 0 失效**；残留均为按设计保留项：冻结设计 58 处、架构文档说明 70 处、历史文档 448 处 |
| fixtures 编码 | 读取 fixtures 前 3 字节 | ✅ 无 BOM（首字节 `{"`；首版 PowerShell 生成带 BOM 导致 3 个测试失败，已用 Python 重写修复） |
| 未改冻结设计 | `git status docs/design/current` / `git diff --cached docs/design/current` | ✅ 空（`FROZEN.md` 仅路径/措辞更新，未动 current 四份设计） |
| 未改项目 1 代码/数据 | `git status projects/sft-peft-lab` | 仅新增 `reports/audits/`（审计迁移，正文未改）；代码/数据/results 0 改动 |
| 未改历史审计正文 | `git diff --cached -M --stat reviews projects/*/reports/audits` | 全部为 `R100`（内容零改动的纯重命名）+ `reviews/INDEX.md` 修改 |
| 未跑 GPU | — | 全程仅本地 CPU（pytest/link checker/文件操作） |

## 5. 目录/文档改动统计（相对 HEAD，未 commit）

`git status` 合计 **91 个路径** = **54 重命名（R100）** + **7 删除（staged）** + **17 修改** + **13 新增**：

- `git mv`/重命名 54：50 个审计文件 + 4 个 results 文件（`final_summary`/`FINAL_ALL_RESULTS`/`tuning_plan`/`P1_P5_summary`）。
- 删除 7：6 个已填充目录的 `.gitkeep` + `.run` xml 的索引记录（worktree 文件保留、现被 ignore）。
- 新增 13：项目 2 `reports/INDEX.md`、`requirements.txt`、`configs/README.md`、`data/README.md`、`results/raw/README.md`、`artifacts/MANIFEST.md`、`results/aggregated/a100/`（3 JSON）、`data/fixtures/`（2 JSONL）、`artifacts/local/local_debug_a1_train_record.json`、本执行记录。
- 修改 17：根 `README.md`、`TEAM.md`、`.gitignore`、`docs/00_index.md`、`docs/design/FROZEN.md`（仅路径/措辞）、`reviews/INDEX.md`、project2 `.gitignore`/`README.md`、`reports/BUGS_AND_LESSONS.md`（IP 脱敏）、`reports/FINAL_RESULTS_20261130.md`（2 处数据来源路径）、`scripts/{aggregate_results,make_tuning_configs,smoke_0_6b,smoke_rl_toy}.py`、`tests/{test_verifiers,test_splits}.py`、`reviews/architecture_audit_...md`（IP 脱敏 3 处）。

## 6. 未做/留给 Lead 与后续阶段

1. **未 commit**（按约束）；当前 54 rename + 7 删除已在 index，17 修改 + 13 新增未 stage。Lead 复核后 `git add -A` 并提交即可。建议提交信息：`arch: remediation stage 0+1+2 (public repo, project separation)`。
2. **阶段 3（未做，需用户/Lead 决定）**：configs 路径参数化（`/workspace` → env/root 变量）、`configs/{local,server}` 物理分离、reports 阶段名改 `S0–S6`、scripts 子目录分域（data/train/eval/server）、`docs/ops/` 迁移。当前均保留历史路径 + 说明文档。
3. **历史链接债**：历史审计/报告正文中的旧 `reviews/…`/`docs/…` 路径保留（历史证据），映射见 `reviews/INDEX.md` §5 与架构审查 §5。
4. **服务器原始件**：`artifacts/server/`（本地、gitignored）为唯一原始副本；如需要入库请先确认许可/体积（当前决策：不入库）。
5. **面试文档**：`docs/interview/面试防守_联合评估_v1.md` 写于项目 2 出结果之前，下一步应基于实际结果更新 v2（本轮未改）。
6. 归档 `projects/archive/` 未动（只读）；项目 1 代码/数据未动。

## 7. 回滚说明

- 所有改动均**未 commit**；如需放弃：`git restore --staged .` + 手动恢复被移动文件（或 `git checkout -- .` 恢复已修改文件，删除新增未跟踪文件），再做一次 `git status` 核对。
- 服务器原始件移动是物理移动（`server_artifacts/`→`artifacts/server/`），回滚只需把目录名换回；内容未改。
- 历史审计报告为 `R100` 重命名，回滚用 `git mv` 反向移动即可（正文未改，无内容冲突风险）。
