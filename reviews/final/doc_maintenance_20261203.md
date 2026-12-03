# 过程文档维护报告：清理后结构审计（2026-12-03，task-74 首次）

- 维护人：**doc-maintainer**（只维护过程文档/索引；**未跑 GPU、未启动 gate/full、未改训练代码/数据/配置**）
- 时间：2026-12-03（Asia/Shanghai）
- 范围：`docs/`、`reviews/`、`projects/project2-posttrain/reports/`、根入口（`README.md` / `TEAM.md` / `PROJECT_STRUCTURE.md`）
- 基线：HEAD = `039c964`（`docs: cleanup process docs, update indexes/readmes`）+ Lead 未提交的 `TEAM.md`（doc-maintainer 角色登记）
- 当前真实状态（以 `CURRENT_STATUS.md` 与最终审计为准）：**SFT 多 seed 完成；RL v2.3.7 gate 重跑中；full 未启动、未放行；C 14/14**

---

## 0. 结论（TL;DR）

1. **清理后结构基本健康**：S 级证据齐全，旧版已归档，`reviews/final` 与 `reviews/archive` 分层生效。
2. **本轮共修正 11 类索引/入口不一致**（含 1 处 MUST 链接 FAIL），`check_links.py` 由 **FAIL（1 MUST）→ PASS**。
3. **归档 1 份游离旧版**：`docs/design/项目2.0_v2.1_业务与DAPO_20261202.md` → `docs/archive/design/`（git mv，未删、未改正文）。
4. **未删除任何文件**；未改动任何历史审计正文；未改 `docs/design/current/` 与 `docs/design/FROZEN.md` 内容。
5. 剩余不一致集中在 **gate 工件版本口径 / VERSIONS provenance / gate 日志未入库 / FROZEN §7 入口**，均需 gate 重跑或设计流程动作，**留给 Lead/architect 下一轮**（见 §4）。

---

## 1. 当前保留清单（S 级：绝不删除）

| 类别 | 位置 | 说明/状态 |
|---|---|---|
| 设计权威声明 | `docs/design/FROZEN.md` | 唯一权威；§7 入口待更新（见 §4-L1） |
| 当前 RL 方案 | `docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md` | 当前权威 |
| 冻结区历史基线 | `docs/design/current/`：v2.2 完整方案、PlanB3c v2、调参协议 v4、PhaseC v1.6 | 按 FROZEN §1 保留，不可原地改 |
| 预注册 | `projects/project2-posttrain/reports/PREREGISTRATION_RL_20261202.md` | 保留 |
| Full Preflight（v2.3.6 快照） | `projects/project2-posttrain/reports/FULL_PREFLIGHT_FINAL_20261203.md` | 已加状态注记；正式更新待 gate 重跑 |
| gate 工件（当前 = v2.3.6 旧 PASS，已作废） | `projects/project2-posttrain/reports/gate/` | **不得作 v2.3.7 full 放行依据**；重跑后替换 |
| gate 首次 FAIL 原始件 | `reviews/gate_fail_20261203/` | S 级证据，禁止删（注：`run_rl_gate.log` 本地存在、因 `*.log` 未入库，见 §4-L4） |
| C 证据 | `projects/project2-posttrain/reports/evidence/` | C JSON（n=300、pass@1=13.33%）+ marker；`C_after_gate.log` 未入库（同 L4） |
| 数据卡 / manifests | `data/DATA_CARD.md`、`data/manifests/`（7 文件） | 禁止删 |
| 结果与图 | `reports/SFT_3SEED_RESULTS.md`、`reports/figures/sft_3seed/`、`results/aggregated/` | 当前 SFT 证据 |
| 版本/运行清单 | `reports/VERSIONS_MANIFEST.json`、`results/runs/runs_index.json` | provenance 未对齐（见 §4-L2/L3），gate 后更新 |
| 最终审计（5 份） | `reviews/final/`：DAPO 机制、DPO/PPO/GRPO 设计、v2.3.6 preflight、auditor3 交叉确认、HR 评分 | 正文不改 |
| 项目级历史审计 | `projects/project2-posttrain/archive/audits/`（33 `.md` + 4 辅助）、`projects/sft-peft-lab/archive/audits/`（3） | 只读 |
| 项目 1 全部 | `projects/sft-peft-lab/` | 已完成、只读（FROZEN 冻结） |

## 2. A 级：保留（历史/归档，不删除）

| 位置 | 规模 | 状态 |
|---|---|---|
| `docs/archive/design/` | 20 份（含本轮归档的 v2.1 草案） | 只读 |
| `docs/archive/roadmap/` | 4 份 | 只读 |
| `projects/project2-posttrain/reports/archive/` | 13 文件（旧 plan/preflight/P0/`FINAL_RESULTS_20261130`/`ALL_4090…json`） | 只读 |
| `reviews/archive/` | 49 份过程评审 + `README.md`（v2.3 secondary r1–6、gate-entry 多轮、旧架构/整改/计划审计） | 历史证据 |
| `projects/archive/dpo-pref-align/README.md` | 1 份 | 只读 |
| 旧批次图 `reports/figures/fig1–fig5` | 5 张 | 已在 `figures/README.md` 标注“旧批次 2026-11-30” |

## 3. 本轮已修正的索引/入口不一致（11 类）

| # | 文件 | 问题 | 修正 |
|---|---|---|---|
| 1 | `TEAM.md:116`（Lead 未提交新增节） | `reports/INDEX.md` 相对根路径失效 → **唯一 MUST FAIL** | 改为 `projects/project2-posttrain/reports/INDEX.md` |
| 2 | `README.md` 目录树 | 项目 2 写“已完成”；`reports/{FINAL_RESULTS...}` 已归档；`reviews/` 只写“仅跨项目” | 改为“进行中：SFT 完成、RL gate 重跑”；reports 目录改为当前结构；reviews 补 final/archive/gate_fail |
| 3 | `PROJECT_STRUCTURE.md` | 项目 2 组成缺 DAPO；reports 内容/`reviews` 分层过时 | 补 DAPO/abstention、当前 reports 结构、reviews 三层说明与归档规则 |
| 4 | `projects/project2-posttrain/README.md` | 状态未写“未放行”；§1 RQ 仍是旧口径；§3 目录树含已归档文件 | 状态补 gate 作废/未放行；RQ1–4 对齐 current v2.3；目录树更新 |
| 5 | `docs/00_index.md` | 缺 gate FAIL 证据、gate 工件状态、维护规则；v2.1 无归档说明 | 补 `reviews/gate_fail_20261203/`、gate 工件作废状态、v2.1 归档、维护规则 |
| 6 | `projects/project2-posttrain/reports/INDEX.md` | 缺 `DAPO_FULL_SMOKE.md`/`RL_DATA_SPLIT_MANIFEST.md`；gate 无作废标注；archive 未列清单 | 补 2 份当前文档；gate 标“v2.3.6 旧 PASS 已作废待替换”；列 archive 13 文件 |
| 7 | `reviews/INDEX.md` | 缺 gate FAIL 证据节；“Full Preflight 技术侧接近 READY”易误读为可放行；缺放行结论/维护记录 | 新增 §5 gate FAIL 证据；结论明确“**未放行**（auditor3）”；补维护记录与计数 |
| 8 | `reports/figures/README.md` | 指向已归档的 `reports/FINAL_RESULTS_20261130.md`；未区分旧批次/当前图 | 改为 `../archive/...` 正确相对路径；标注旧批次与 `sft_3seed/` 当前图 |
| 9 | `docs/design/项目2.0_v2.1_业务与DAPO_20261202.md` | 已被 v2.2/v2.3 取代却游离在 `docs/design/` 根（不在 current/ 也不在 archive/） | **git mv** 到 `docs/archive/design/`；`docs/archive/README.md` 增归档记录 |
| 10 | `FULL_PREFLIGHT_FINAL_20261203.md` | 自述 READY 且 §9 写 VERSIONS PARTIAL/clean tag PENDING，与后续 tag/审计结论冲突 | 顶部加**状态注记**（v2.3.6 快照、full 未放行、正式更新待 gate 重跑），不改正文数值 |
| 11 | `reviews/final/README.md` | 未列 auditor3 最终结论与维护记录；未说明 gate FAIL 原件的去向 | 更新清单与规则 |

> 另：计数口径修正——项目 2 `archive/audits/` 实为 **33 份 `.md` 审计 + 4 份辅助脚本/输出**（原 README/INDEX 写“37 份历史评审”），已在 `projects/project2-posttrain/README.md` 与 `reviews/INDEX.md` 更正。

## 4. 仍存在的重复/过期项与未决问题（下一轮处理，本轮不动证据）

### L1（中）`docs/design/FROZEN.md` §7 入口过期
- 现状：§7 写“项目 2：v2.2 方案 + `reports/archive/EXPERIMENT_PLAN_FINAL_20261202.md`”，但当前权威已是 v2.3。
- 处理：由 architect/Lead 按 FROZEN §4 变更流程更新（属设计权威文件，doc-maintainer 不改）。

### L2（高）`VERSIONS_MANIFEST.json` provenance 与 tag 不一致
- 现状：`git.commit=ec555b8`、`tag=rl-v23.6`；实际 tag `rl-v23.6` 指向 `cb91386`，发布 tag `rl-v23.7` = `9d1bec6`，HEAD = `039c964`（`rl-v23.7` 之后的 docs-only cleanup commit）。
- 影响：full 若从 clean tag 启动，需明确 `GATE_COMMIT`/启动 commit 是 `9d1bec6`（rl-v23.7）还是含 cleanup 的新 tag。
- 处理：gate 重跑 PASS 后由 Lead 回填（S 级 JSON，不虚构数值）。

### L3（高）`reports/gate/` 与 `results/runs/runs_index.json` 仍是旧口径
- 现状：`gate/versions.json` 的 `git_commit="unknown"`、`provenance.tag="rl-v23.4"`、`pairs=dpo_pairs_06b.jsonl`（2655 非 band 503）；`runs_index` 的 run_id 仍是 `2f416f4`（v2.3.5）。
- 处理：v2.3.7 gate 重跑后整体替换；**旧 v2.3.6 PASS 建议移入 `reports/archive/gate_v236/` 保留**（不删）。

### L4（中）gate/evidence 的 `run_rl_gate.log` 未入库
- 现状：`*.log` 全局忽略；`reports/gate/run_rl_gate.log`（33KB）、`reviews/gate_fail_20261203/run_rl_gate.log`（46KB）、`reports/evidence/C_after_gate.log` 均**本地存在但不在 git 中**，而多份审计写“已归档”。
- 处理：Lead 定夺是否 `git add -f`（体积小、provenance 价值高）或改为文档声明“本地证据、可按需回传”。本轮仅在索引中如实标注。

### L5（低）`docs/architecture/项目架构审查_v1.md` 是 2026-11-28 历史快照
- 现状：§3 目标树仍是 current/ 4 份旧设计、reviews 34 份平铺、project2“暂停无结果”，与现状不符。
- 处理：建议 architect 在文首加“历史快照，当前结构见 `docs/00_index.md`/`PROJECT_STRUCTURE.md`”横幅；不改正文（历史审查记录）。

### L6（低）已执行的清理计划与阶段性证据仍留在 reports/ 根
- `reports/DOC_CLEANUP_PLAN_20261203.md`（清理已执行，内容与现索引部分重复）→ 建议 full sign-off 后归档 `reports/archive/`；
- `reports/DAPO_FULL_SMOKE.md`（v2.2 阶段机制 smoke 证据，非当前 gate 依据）→ 可保留作技术证据或归档；
- 以上均 **A 级，不删**。

### L7（低）`reviews/final/` 中并存两种结论表述
- v2.3.6 preflight 审计写“技术侧通过”，auditor3 最终交叉确认写“**不放行 full**”。二者时点/对象不同，不矛盾；索引已明确以 auditor3 结论为放行口径，正文不合并。

### L8（记录，无需动作）
- 项目 1 `reports/report_template.md` 为模板文件；项目 1 冻结只读，不动。
- `projects/project2-posttrain/artifacts/server/final/P1_P5_summary.md` 与 `results/aggregated/P1_P5_summary.md` 内容重复，但前者在 gitignored 原始区，不入库，不处理。
- `docs/design/current/` 中 v2.2 与 v2.3 并存属 FROZEN §1b 明确安排（历史基线），非重复。

## 5. 建议下一轮维护动作（按触发条件）

**P0 · v2.3.7 gate PASS 后立即（同一维护批次）**
1. 替换 `reports/gate/` 工件并把旧 v2.3.6 PASS 移入 `reports/archive/gate_v236/`（不删）；
2. 更新 `VERSIONS_MANIFEST.json`、`results/runs/runs_index.json`（commit/tag/pairs/sha）；
3. 更新 `CURRENT_STATUS.md`、`README.md`、`docs/00_index.md`、项目 2 `reports/INDEX.md`、`reviews/INDEX.md`；
4. 更新 `FULL_PREFLIGHT_FINAL` 为最终版或新建 final preflight；
5. 跑 `check_links.py`，写 `doc_maintenance_<gate后日期>.md`。

**P1 · final sign-off / full 启动前**
1. FROZEN §7 入口更新（architect）；
2. `docs/architecture` 加历史快照横幅（architect）；
3. gate/evidence 日志入库决策（Lead）；
4. 归档 `DOC_CLEANUP_PLAN_20261203.md`（Lead 确认后）。

**P2 · full 完成 / 最终报告阶段**
1. 归档 `DAPO_FULL_SMOKE.md`、旧批次图（`reports/archive/figures_20261130/`，可选）；
2. `reviews/final/` 增加最终报告审计（保持 5–6 份有效审计 + 维护记录）；
3. HR 评分在 full 结果后更新（`hr_interview_score_*.md`，新文件不覆盖）；
4. 可选：把 `BUGS_AND_LESSONS` 精选成 `docs/LESSONS.md`（DOC_CLEANUP_PLAN P1 遗留）。

**R · 常规（每次版本变更）**
- 更新 5 个入口/索引 → 跑 `check_links.py` → 追加维护记录；S 级证据只增不删；旧版只归档。

## 6. 验证与未越界声明

- 链接检查：**修正前** `RESULT: FAIL`（MUST 失败 1 = `TEAM.md:116`）；**修正后** `RESULT: PASS`，`扫描 Markdown 194 / 引用 1713 / MUST 失败 0`（本报告创建后已复跑确认）。
- 本轮变更：`README.md`、`TEAM.md`（仅 1 行路径）、`PROJECT_STRUCTURE.md`、`docs/00_index.md`、`docs/archive/README.md`、`projects/project2-posttrain/README.md`、`projects/project2-posttrain/reports/{INDEX,CURRENT_STATUS,FULL_PREFLIGHT_FINAL_20261203,figures/README}.md`、`reviews/INDEX.md`、`reviews/final/README.md`、`reviews/final/doc_maintenance_20261203.md`（本文件）；**1 个 git mv**（v2.1 → archive）。
- **未做**：未跑 GPU/gate/full；未改训练代码、数据、配置、结果 JSON；未删任何文件；未改历史审计正文；未改 `docs/design/current/` 与 `FROZEN.md`；未改 gate 工件数值。
- 状态口径：一律以 `CURRENT_STATUS.md` + `reviews/final/final_crosscheck_20261203-1845_v236_v237_auditor3.md` 为准——**v2.3.7 gate 重跑中、full 未启动、未放行**。

---

*本报告由 doc-maintainer 于 2026-12-03 按 task-74 输出；后续版本变更请在文末追加“维护记录”而非改写本报告。*

---

# 维护记录（第二轮，2026-12-03 20:52 起）

触发：Lead task-74 持续维护请求（v2.3.7 gate 重跑中；full 未启动）。基线：HEAD `afef893`（`rl-v23.7` = `9d1bec6`）+ auditor3 工作区未提交更新版。

## 7.1 本轮同步（已完成）

1. **Gate canonical 对齐**：`reports/gate/` 已清空（`89b1fbe`），旧 v2.3.6 PASS 归档 `reports/archive/gate_v236/`（标注“已作废”）；`CURRENT_STATUS` / `reports/INDEX` / 根 `README` / `docs/00_index` / `PROJECT_STRUCTURE` / 项目 2 `README` 全部改为“canonical 空 + **v2.3.7 gate PASS 待回传** + 旧 PASS 在 archive”。
2. **gate PASS 回传替换流程**写入 `reports/INDEX.md §5`：回传 canonical → `check_gate_contract.py` 校验 → 更新 VERSIONS/runs_index/入口索引 → `check_links` → 维护记录；**旧 v2.3.6 归档保持不动、不覆盖**；full 未校验前不得启动。
3. **v2.3.7 基线报告收录**：`reviews/final/` 新增 4 份（architect 基线、auditor 基线、auditor gate→full contract P0、auditor3 基线接管），已在 `reviews/INDEX.md §1` 与 `reviews/final/README.md` 列明；auditor3 以**工作区 20:50 更新版**为准（`304773c` 提交旧版仅历史快照，待 Lead 提交）。
4. **预算口径标注**：`CURRENT_STATUS`（§3/§6）、`reports/INDEX` 头部、`docs/00_index` §4、`FULL_PREFLIGHT_FINAL` 注记统一为 **61–79（不含 gate）/ 65–85（含 gate）GPU h**；current v2.3 §12 旧表 **86–114→69–91 标“历史未砍上界、不引用”**（frozen 不可原地改，待新版本 v2.3.8 修订）。
5. **归档 README 修复**：`reports/archive/gate_v236/README.md` 原为单行 `n` 占位的坏格式，已改为可读 markdown（说明“作废/不得放行/保留原因”）；`FULL_PREFLIGHT_FINAL` 顶部状态注记同步更新。
6. `docs/00_index` §5 归档清单补充 `reports/archive/gate_v236/`（旧 v2.3.6 gate PASS）。

## 7.2 上轮遗留状态更新（对 §4 的补充）

- **L2（VERSIONS/tag 不一致）→ 已关闭**：`dfd8810` 已把 `VERSIONS_MANIFEST` 改为 `status=gate_rerun_in_progress`、`commit=9d1bec6`、`tag=rl-v23.7`；`afef893` 为 gate 脚本补默认 `GATE_TAG/GATE_COMMIT`。
- **L3（gate 旧口径）→ 部分关闭**：canonical 清空 + 旧 PASS 归档完成（`89b1fbe`）；新增 `scripts/check_gate_contract.py` 拒绝旧 PASS（auditor3 独立 CPU 验证：旧 v2.3.6 contract 必 FAIL、合成 v2.3.7 PASS、decision=FAIL 必 FAIL）→ **stale PASS P0 关闭**；**`runs_index` 仍为 v2.3.6 旧 run**（`gate_gate_s42_2f416f4_20261203-1652`），待 v2.3.7 gate 回传后追加。
- **L4（gate/evidence log 未入库）→ 仍开放**：v2.3.6/v2.3.7 的 `run_rl_gate.log` 与 `C_after_gate.log` 均受 `*.log` 忽略，需 Lead 决定 force-add 或文档声明“本地证据”。
- **L5（架构审查历史快照）→ 仍开放**（architect 加横幅）。
- **L6（清理计划/DAPO smoke 归档）→ 仍开放**（待 final sign-off 后）。
- **L1（FROZEN §7 入口）→ 仍开放**：仍写 v2.2 方案 + 旧 EXPERIMENT_PLAN，需 architect/Lead 走变更流程更新。
- **新增 P1**：auditor3 指出 `run_rl_eval/loo/abstention.sh` 仍只有 PASS 文本检查、无 contract 校验（仅 `run_rl_full.sh` 接入）——建议后续复用同一 contract。

## 7.3 验证与边界

- `python docs/architecture/check_links.py`：**PASS**（MUST 失败 0；本记录写入后复跑确认）。
- 本轮变更：`README.md`（状态行）、`docs/00_index.md`、`PROJECT_STRUCTURE.md`、`projects/project2-posttrain/README.md`、`reports/{CURRENT_STATUS,INDEX,FULL_PREFLIGHT_FINAL_20261203}.md`、`reports/archive/gate_v236/README.md`、`reviews/{INDEX,final/README}.md`、本文件。
- **未做**：未跑 GPU/gate/full；未改训练代码/配置/结果 JSON；未删任何文件；未改 `docs/design/current/` 与 `FROZEN.md`；未改审计正文（auditor3 工作区更新版由 Lead 提交，本角色只做索引）。
- 状态口径：以 `CURRENT_STATUS.md` + `reviews/final/final_crosscheck_20261203-2052_v237_baseline_auditor3.md`（工作区更新版）为准——**v2.3.7 gate 重跑中（PASS 待回传）、full 未启动、未放行**。

---

# 维护记录（第三轮，2026-12-03 22:40 起）

触发：Lead task-74 维护请求——v2.3.8 EOS 修订冻结、gate 重跑中；full 未启动。给定映射：**release tag `rl-v23.8` = `42a69dc`；gate source commit = `7bfe04f`**；checks 由 40 → 预期 **46**（三方法 last20 新增诊断）。

## 8.1 本轮同步（已完成）

1. **版本基线 v2.3.7 → v2.3.8**：`CURRENT_STATUS`、`reports/INDEX`、根 `README`、`docs/00_index`、`PROJECT_STRUCTURE`、项目 2 `README` 统一写 **v2.3.8**、release tag / gate source commit 映射、gate 重跑中（PASS 待回传）、full 未启动、未放行。
2. **Gate 证据分层（6 处入口）**：canonical `reports/gate/` 为空（只放 v2.3.8 回传工件）；v2.3.6 PASS → `reports/archive/gate_v236/`（作废、只读）；**v2.3.7 FAIL → `reviews/gate_v237_fail_20261203/`**（decision=FAIL/唯一失败 `ppo:eos>0.05`、四方法 record、PPO train log、`run_rl_gate_v237.log`；日志已由 `4ac9bd4` force-add 入库）。首个 FAIL（`reviews/gate_fail_20261203/`）继续保留。
3. **checks 口径**：明确 v2.3.8 预期 **46**（= v2.3.7 的 40 + GRPO/PPO/DAPO 各 2 项 `last_step`/`trunc_last20` 诊断）；`CURRENT_STATUS`/`reports/INDEX`/`reviews/INDEX`/`FULL_PREFLIGHT` 注记均写“**PASS 后以 `gate_decision.json` 实际为准**”，不手写固定值；`FULL_PREFLIGHT` 正文的 `checks=40` 标注为 v2.3.6 口径（历史快照）。
4. **`reviews/INDEX.md` 重构**：§1 拆为 1.1 v2.3.8 EOS 批次（10 份：诊断/auditor2 会签/auditor 审计/architect 会签/auditor3 复核/auditor2 v238 会签/auditor 最终会签/architect 版本链会签/auditor3 二次确认+收尾）与 1.2 之前最终审计；§2 结论摘要更新；§5 gate FAIL 证据改为两个目录。
5. **`reviews/final/README.md`** 更新 v2.3.8 批次清单与 gate 证据去向。
6. **`reports/INDEX.md`**：新增 `GATE_CRITERIA_AMENDMENT_V238.md` 入口、VERSIONS 状态（`gate_rerun_ready`/`commit=7bfe04f`/`tag=rl-v23.8`）、§5 替换流程更新为 v2.3.8（contract 期望 tag/commit、checks 以实际为准、旧 PASS/FAIL 归档不动）。
7. 预算口径不变（canonical 61–79/65–85；frozen §12 旧表继续标历史）。

## 8.2 待 v2.3.8 gate PASS 后执行（Lead 触发）

1. canonical `reports/gate/` 回传替换（decision/summary/versions/B_band_manifest/四方法 record/log）；**v2.3.6 PASS 与 v2.3.7 FAIL 归档保持不动**；
2. `VERSIONS_MANIFEST.json` 的 status/gate 字段由 Lead 按实际产物回填（本角色不虚构）；`results/runs/runs_index.json` 追加 v2.3.8 run（run_id/checks/failed 实际值）；
3. `CURRENT_STATUS`/`FULL_PREFLIGHT`/各索引的 checks 统一为实际值（预期 46）；`FULL_PREFLIGHT` 正式版或新 final preflight 由 Lead 决定；
4. 跑 `check_links.py` + `check_gate_contract.py` 校验并追加第四轮维护记录。

## 8.3 验证与边界

- `python docs/architecture/check_links.py`：**PASS**（扫描 210 md / 引用 1826 / **MUST 失败 0**）。
- 本轮变更：`README.md`、`docs/00_index.md`、`PROJECT_STRUCTURE.md`、项目 2 `README.md`、`projects/project2-posttrain/reports/{CURRENT_STATUS,INDEX,FULL_PREFLIGHT_FINAL_20261203}.md`、`reviews/{INDEX,final/README}.md`、本文件。
- **未做**：未跑 GPU/gate/full；未改训练代码/配置/结果 JSON；未删文件；未改审计正文；未改 `docs/design/current/` 与 `FROZEN.md` 正文；未改 `VERSIONS_MANIFEST.json`/`runs_index.json` 数值（gate 产物未到）。
- 状态口径：以 `CURRENT_STATUS.md` + `reviews/final` v2.3.8 EOS 批次（auditor3 `2242` 收尾：**通过，附 P1**）+ `VERSIONS_MANIFEST.json`（`status=gate_rerun_ready`）为准——**v2.3.8 gate 重跑中（PASS 待回传）、full 未启动、未放行**。

---

# 维护记录（第四轮，2026-12-04 01:45 起）

触发：Lead task-74——**v2.3.8 gate PASS 已收口**，要求更新 CURRENT_STATUS / FULL_PREFLIGHT_FINAL 旧正文，并记录 canonical 9 件、VERSIONS=gate_pass、tag 映射、runs_index 新条目、full 未启动等用户授权；保留 raw log / FAIL archive。

## 9.1 本轮同步（已完成）

1. **CURRENT_STATUS 全量重写**（去重原重复编号段）：v2.3.8 gate **PASS 46/0**；canonical `reports/gate/` **9 件**；VERSIONS=gate_pass；runs_index 2 条（新 `gate_gate_s42_7bfe04f_20261204-0112`，旧 40-check 为历史）；tag 映射见 §9.2；D1（n=150）五臂数值；gate/full-launch sign-off 收口；**full 未启动、等用户明确授权**；预算冻结 `BUDGET_FREEZE.md`。
2. **FULL_PREFLIGHT_FINAL 旧正文收口**：顶部改“v2.3.8 gate PASS 已收口”状态；§1 标为 v2.3.6 历史快照；§9 旧结论（`VERSIONS：PARTIAL`/`clean tag：PENDING`）标注为已过时历史；新增 **§10 当前状态（2026-12-04）** 记录 46/0、9 件、VERSIONS=gate_pass、runs_index、D1、sign-off、full 未启动。
3. **reports/INDEX**：改为 gate PASS 收口版（canonical 9 件/历史 PASS/FAIL/预算冻结/run index/contract guard/§5 收口记录/§7 签核入口）。
4. **reviews/INDEX**：新增 **§1.1 gate/full-launch 最终签核（7 份）**（auditor2 首轮不通过→final 通过、architect 首轮不通过→re-sign 有条件通过、auditor 0145 暂缓→0148 通过、auditor3 0150 通过）；§2 摘要更新；§5 gate FAIL 日志已入库说明（首次 FAIL log 由 `d871014` force-add）。
5. **docs/00_index / README / PROJECT_STRUCTURE / 项目 2 README**：同步 gate PASS 状态、版本映射、`BUDGET_FREEZE.md`、canonical 9 件、full 未启动等用户授权。
6. **reviews/final/README**：补 v2.3.8 gate/full-launch 签核批次（7 份）与当前 PASS 路径；`archive/gate_v236/README` 同步为“v2.3.8 PASS 已入库”。
7. 预算口径统一指向 `BUDGET_FREEZE.md`（61–79 / 65–85 / cap100）；§12 旧表继续标历史。

## 9.2 版本/证据映射（本轮写入文档）

| 项 | 值 |
|---|---|
| gate source tag | `rl-v23.8` = `7bfe04f`（gate 在 7bfe04f 跑；contract 期望 tag/commit） |
| gate artifacts commit | `22cead7`（gate 工件/raw log/status 入库 commit） |
| release/full tag | `rl-v23.9` = `52badc0`（full 启动 tag；HEAD） |
| gate 结果 | **PASS，46 checks / 0 failed** |
| canonical | `reports/gate/` 9 件（decision/summary/versions/B_band_manifest/四方法 record/`run_rl_gate_v238.log`） |
| VERSIONS | `status=gate_pass`；gate 段 PASS/46/0/run_id |
| runs_index | 新增 `gate_gate_s42_7bfe04f_20261204-0112`（PASS/46/0/tag/commit）；旧 40-check 条目保留为历史 |
| sign-off | auditor 0148 通过 / auditor2 final 通过 / auditor3 0150 通过 / architect 0155 通过（技术/工件侧 re-sign，HEAD=`rl-v23.9`）；唯一剩余=用户 full 启动授权 |
| full | **未启动**；等用户明确授权 |

## 9.3 保留与未决（P1，full 报告前）

- **保留**：raw logs（canonical `run_rl_gate_v238.log`、v2.3.7 `run_rl_gate_v237.log`、首次 FAIL `run_rl_gate.log` 均已入库）、FAIL/PASS 历史归档（`reviews/gate_v237_fail_20261203/`、`reviews/gate_fail_20261203/`、`reports/archive/gate_v236/`）均不删不覆盖。
- **P1（不虚构、待 Lead/full 报告处理）**：
  1. DPO `best_dev_acc=.2133`（step 50）与 D1 eval `.16` 口径差，full 报告需解释；
  2. `VERSIONS_MANIFEST.release_commit=22cead7` 与 tag `rl-v23.9` 目标 `52badc0` 字段语义需在 full 报告写清（本角色未改 JSON）；
  3. `sft_commit=null`；
  4. raw log 文件名为 `run_rl_gate_v238.log`（非通用名），引用需写全；
  5. full 启动时记录 launch tag/HEAD 与 gate source tag/commit 两者。

## 9.4 验证与边界

- `python docs/architecture/check_links.py`：**PASS**（MUST 失败 0；见 9.4 复跑）。
- 本轮变更：`README.md`、`docs/00_index.md`、`PROJECT_STRUCTURE.md`、项目 2 `README.md`、`projects/project2-posttrain/reports/{CURRENT_STATUS,INDEX,FULL_PREFLIGHT_FINAL_20261203}.md`、`reports/archive/gate_v236/README.md`、`reviews/{INDEX,final/README}.md`、本文件。
- **未做**：未跑 GPU/gate/full；未改训练代码/配置/结果 JSON；未删文件；未改审计正文；未改 `docs/design/current/` 与 `FROZEN.md`；未改 `VERSIONS_MANIFEST.json`/`runs_index.json`/gate 工件数值。
- 状态口径：以 `CURRENT_STATUS.md` + `VERSIONS_MANIFEST.json`（`status=gate_pass`）+ `reviews/final` gate/full-launch 签核为准——**v2.3.8 gate PASS（46/0）、full 未启动、等用户明确授权**。

---

# 维护记录（第五轮，2026-12-04 01:47 起，full 启动）

触发：Lead task-74——**full 已启动**，要求更新 CURRENT_STATUS/README/INDEX 记录 full 运行中、launch/gate/artifacts tag 映射、PID 与 log/out 路径；保留 gate PASS 工件；full 结果未出；记录 full run 块。

## 10.1 本轮同步（已完成）

1. **full run 块已记录**：`reports/VERSIONS_MANIFEST.json` 由 Lead 回填（`0dbe0d0` 等）——顶层 `status=full_running`（gate 段保持 gate_pass）；`git` 块补 launch tag `rl-v23.9=52badc0`、launch/release commit、gate source/artifacts；新增 `full` 块（`status=running`、`launch_tag/launch_commit`、`pid=1060586`、`log`、`out`、`note`）；JSON 校验通过。
2. **CURRENT_STATUS**：一句话 / Full 行 / §3 关键点 / §5 入口 / §6 口径均更新为 full 运行中（launch/PID/out/log）；sign-off 行改为“用户已授权、full 已启动”；`runs_index` 记录更新为 **3 条**（2 gate + `full_launch_v239_52badc0_20261204-0147` running，`6cd16f7` 回填）。
3. **reports/INDEX**：header 更新；§1 入口新增 `FULL_LAUNCH_20261204.md`；新增 **§6 full 运行记录**（状态/启动时间/tag 映射/PID/out/log/前置校验/方法 seed/后续动作）；维护规则与关联审计重编号为 §7/§8；§8 增 full 启动/运行监控 4 份入口。
4. **README / docs/00_index / 项目 2 README / PROJECT_STRUCTURE / FULL_PREFLIGHT §10**：同步 full 运行中、launch tag `rl-v23.9=52badc0`、gate source `rl-v23.8=7bfe04f`、gate artifacts `22cead7`、PID 1060586、out `/workspace/outputs/rl_full`、log `/workspace/logs/rl_full/run_rl_full_v239.log`。
5. **reviews/INDEX / reviews/final/README**：§1.1 扩为“gate PASS / full-launch 签核与 full 启动监控（01:38–01:58）”，收录 4 份监控基线（auditor2 启动审计、auditor 即时审计、auditor3 监控、architect 监控）；§2 更新 VERSIONS=full_running、runs_index 3 条、Full=运行中。
6. **gate PASS 工件保留**：canonical `reports/gate/` 9 件未动；历史 PASS/FAIL 归档（`reports/archive/gate_v236/`、`reviews/gate_v237_fail_20261203/`、`reviews/gate_fail_20261203/`）未动、未覆盖。

## 10.2 full 启动事实（本轮记录值）

```text
launch_time：2026-12-04 01:47 CST
launch_tag：rl-v23.9 = 52badc0（52badc027b249d47480f94bdbcdd4c8478ab5f6d）
gate_source_tag：rl-v23.8 = 7bfe04f（7bfe04ff98cb41e9ece507ff5e58e61488f612a8）
gate_artifacts_commit：22cead7（22cead727ab1c6a3dd9110ad2aa8903c9ecdfc1a）
gate：PASS，46 checks / 0 failed
pid：1060586（VERSIONS `full.pid` / `runs_index.pid`）
runs_index run_id：full_launch_v239_52badc0_20261204-0147（kind=full_launch，status=running）
full_out：/workspace/outputs/rl_full
server_log：/workspace/logs/rl_full/run_rl_full_v239.log
gate_out：/workspace/outputs/rl_fix
前置：GATE_CONTRACT_PASS / ALL_SEEDS3_DONE / C 14/14 / BC adapter 复用 / full 目录启动前为空
方法：主方法 2 seed（42/43）；控制 1 seed；E 只评一次；DAPO LOO 4×1；不跑 vLLM/pass@8
```

## 10.3 待 full 完成后（下一轮）

1. 回传 full out/log；更新 `VERSIONS_MANIFEST.full`（status/results，实测值）与 `runs_index` 的 `full_launch_v239_52badc0_20261204-0147` 条目（补结果字段；不虚构）；
2. `CURRENT_STATUS`/`README`/各索引更新为 full 完成状态；写最终报告；
3. 按 PREREG 主表/CI 做项目最终结果 sign-off（需新审计报告）；
4. 维护记录追加第六轮；P1 保持：DPO dev/eval 口径差、`VERSIONS.release_commit` 字段语义、`sft_commit=null`、raw log 命名。

## 10.4 验证与边界

- `python docs/architecture/check_links.py`：**PASS**（MUST 失败 0；本轮后复跑）。
- 本轮变更：`README.md`、`docs/00_index.md`、`PROJECT_STRUCTURE.md`、项目 2 `README.md`、`projects/project2-posttrain/reports/{CURRENT_STATUS,INDEX,FULL_PREFLIGHT_FINAL_20261203}.md`、`reviews/{INDEX,final/README}.md`、本文件；**VERSIONS/runs_index 的 full 块与 full_launch 条目由 Lead 回填提交**（6cd16f7/0dbe0d0），本角色只做文档索引，不改实测数值。
- **未做**：未跑 GPU、未连服务器、未改训练代码/配置/数据/结果；未删文件；未改审计正文；gate PASS 工件与 FAIL/PASS 历史归档原样保留。
- 状态口径：以 `CURRENT_STATUS.md` + `VERSIONS_MANIFEST.json`（`status=full_running`，含 full 块）+ `FULL_LAUNCH_20261204.md` 为准——**v2.3.8 gate PASS（46/0）、full 运行中（PID 1060586）、结果未出**。
