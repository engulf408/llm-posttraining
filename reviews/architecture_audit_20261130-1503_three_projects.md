# 架构审计：三个项目单元目录结构（只读）

- 审计人：项目架构师 / architect（**只读**；未跑训练、未删文件、未改代码/配置；未读取任何凭据内容）
- 审计时间：2026-11-30 15:03（当前 A100 训练在跑，本审计不涉及 GPU）
- 审计对象：`C:\Users\33709\Desktop\大模型后训练实习` 的 `projects/sft-peft-lab`、`projects/project2-posttrain`、`projects/archive` + 根目录（README/TEAM/docs/reviews/.idea/散落脚本/.gitignore）
- 方法：`git status --short` / `git ls-files` / `git check-ignore` / 目录与文件清单 / 大小统计 / 文件哈希对比 / `fsutil hardlink list` / grep 路径与密钥模式 / 现有 `docs/architecture/check_links.py`（只读运行）。工作区当前 clean（仅 2 个未跟踪文件，见 P0-2/P1-5）。

## 0. 结论与范围说明

1. **archive 不是第三个项目**：`projects/archive/` 只有 `README.md` + `dpo-pref-align/README.md`（1 份被取代的旧设计），`grpo-lora-lab/` 是 0 文件空目录。它是**只读归档区**。本报告因此按「**2 个活跃项目 + 1 个归档区**」审计，同时覆盖 archive 的两个子项（结论：符合预期，无需动作）。
2. **两个活跃项目职责基本清晰，但 project2 的"证据/产物/文档"三层边界正在劣化**：结果、报告、运维文档、服务器产物、本地调试产物混在 `results/ reports/ server_artifacts/ outputs/` 中，且**三份入口文档（根 README、TEAM、project2 README）与实际进度严重脱节**——这是当前最高优先级问题。
3. **问题计数**：P0 × 3、P1 × 8、P2 × 10（详见 §2）。**未发现凭据内容入库**（脚本仅引用 `~/.compshare/credentials.json` 路径；唯一敏感项是未跟踪启动脚本里的服务器 IP/root/SSH key 路径与一份报告里的服务器 IP）。
4. **当前进度事实**（据 git log/报告/产物推断，供 Lead 确认）：4090 上的 **P0–P5 已全部跑完**（`reports/ALL_4090_EXPERIMENTS_DONE.json`、`reports/P1_P5_summary.md`、`results/final_summary.json`，2026-11-30 12:17）；**A100 1.7B D1/GRPO 正在运行**（`_start_d1_a100.py` 未跟踪、`reports/LOCAL_DEBUG.md` 14:52 更新、`server_artifacts/d1/` 仍为空）；本地 12G 调试已跑通。**所有入口文档仍写着"暂停/仅骨架/P0 未启动"**。
5. 链接完整性：`python docs/architecture/check_links.py` 仍 **PASS**（MUST 集合 0 失效）；文档移动未造成新的强制链接债。

---

## 1. 三项目定位与职责矩阵

### 1.1 一句话定位

| 单元 | 定位 | 状态 | 主要证据 |
|---|---|---|---|
| `projects/sft-peft-lab` | **项目 1**：Qwen3-0.6B 上 PEFT/SFT 消融（A0–A6、B1–B3、双 seed、ppl、报告），面试简历主资产 | **已完成、冻结、只读**（自架构重排后 0 改动，已核实） | `git log pre-arch-reorg..HEAD -- projects/sft-peft-lab` 为空 |
| `projects/project2-posttrain` | **项目 2.0**：新数据主线 → SFT 选优 → DPO/PPO/GRPO + 1.7B 规模观察；当前主线 | **执行中**（4090 P0–P5 完成；A100 1.7B 在跑；本地调试完成） | `reports/P1_P5_summary.md`、`results/final_summary.json`、`server_artifacts/` |
| `projects/archive` | **归档区**（非项目）：旧 DPO 设计 + 空占位目录 | 只读、无动作 | `projects/archive/README.md` 2 文件 |

### 1.2 目录职责矩阵（src/configs/scripts/tests/data/outputs/results/reports/docs）

| 目录 | 项目 1（sft-peft-lab） | 项目 2（project2-posttrain） | 一致性/问题 |
|---|---|---|---|
| `src/` | train_sft / eval_gsm8k / eval_ppl / summarize / utils / verify_model | common / dpo_loss / grpo / ppo / n1_sampling / reward_verifier / eval_verifier / eval_bench / train_{sft,dpo,grpo,ppo} | 两项目定位一致；**project2 的评测实现同时存在于 `src/eval_bench.py` 与 `scripts/eval_vllm.py`**（P2-1） |
| `configs/` | 9 个扁平 yaml | `global_frozen.yaml` + `local/` + `phase_a/` + `p3/` + `p4/` + `tuning/`（32 文件） | project2 分层更清晰；但 **`p3/p4` 与 README §4.1 约定的 `S*/BUD-*` 不一致**（P1-6） |
| `scripts/` | 数据准备/下载/队列/smoke（ps1/sh 混合） | 25 个脚本（+ `.gitkeep`）：data 准备、采样、评测、编排、服务器运维、聚合 | **project2 scripts 混入 5 类职责**（数据处理/训练编排/评测/服务器运维/工具），建议分域（P2-5 / 方案 B） |
| `tests/` | **无** | 4 个（losses/n1/splits/verifiers） | project2 有测试是加分项；但 **测试依赖项目 1 的 gitignored 数据**（P1-3） |
| `data/` | 脚本（prepare/check/make_holdout）与数据（processed/、general_holdout）混放；忽略产物在 `data/processed`、`data/raw` | `DATA_CARD.md` + `raw/`（1.23GB，忽略）+ `processed/`（66MB，忽略）+ 无 `fixtures/` | **project1 的 data/ 混放脚本（冻结不动）**；project2 数据卡规范；**fixtures 缺失**（P1-3） |
| `outputs/` | adapter 产物（忽略） | 本地调试 adapter/整份 tokenizer（53.7MB，忽略） | 两项目都用 `outputs/` 放训练产物，一致；project2 另有 `server_artifacts/`（新概念，见下） |
| `results/` | eval json/preds/ppl/main_table（**入库**，约 5MB） | 仅 summary/smoke/tuning_plan 入库；**原始 eval json/preds 未回传**（只在服务器）；`local_metrics.jsonl` 未跟踪 | **证据标准不一致**（P1-1/P1-5） |
| `reports/` | report_template + report_v2（2 文件） | **8 文件混 3 类**：实验报告（P0 三件 + P1_P5_summary）、运维文档（LOCAL_DEBUG/BUGS_AND_LESSONS）、完成 marker（ALL_4090_*.json） | project2 无 `reports/INDEX.md`；P1/P3/P4/P5 无独立报告（P1-4） |
| `docs/` | 1 份内部文档（评测指标与任务构建） | **无**（内部运维/调试文档放在 `reports/`） | 两项目对"项目内 docs"约定不一致（P1-4） |
| `server_artifacts/` | — | 服务器回传暂存（忽略，50.5MB）：仅 `a1/`（adapter+2 eval）+ `final/`（summary+summary.md+marker）；`d1/` **空** | **回传不完整/无同步流程**（P1-1） |
| `.run/` | — | `Local_Debug_SFT.run.xml` **已入库**（含 `E:\anaconda` SDK 路径）；`.idea/`、`.pytest_cache/` 忽略 | IDE 配置策略不一致（P2-2） |

### 1.3 跨项目重复/缺失/命名一致性小结

- **重复**：`configs`/`src`/`scripts` 概念在两个项目各有实现——**合理**（项目独立、项目 1 冻结），不算问题；真正重复的是 project2 内部：`server_artifacts/final/summary.json` 与 `results/final_summary.json` **逐字节相同**、`reports/P1_P5_summary.md` 与 `server_artifacts/final/P1_P5_summary.md` **逐字节相同**（P1-1）；8 组数据 **legacy A–H 与 canonical MATH-*/TUNE-* 是硬链接别名**（`fsutil hardlink list` 已核实同一 inode，非磁盘浪费），但命名双轨（P1-6）。
- **缺失**：project2 无 `requirements.txt`/环境锁定（project1 有）；无 `reports/INDEX.md`；无 `data/fixtures/`（尽管 `.gitignore` 已预留规则）；无 P1/P3/P4/P5 独立阶段报告；无服务器证据回传流程脚本。
- **命名不一致**：数据组（A–H vs MATH-*/TUNE-*）、阶段（`p3/p4` vs README `S*/BUD-*` vs 报告 `P0/P1_P5`）、raw 文件（`math500_test.jsonl` vs `test_math500.jsonl`）、results（`final_summary.json` vs 服务器 `summary.json`）。

---

## 2. 问题清单（P0 会误导/污染 → P1 影响维护/可复现 → P2 美化）

### P0（3 项，建议立即处理；均为文档/忽略规则级，不需重跑实验）

**P0-1｜四份"入口/状态"文档与实际进度严重脱节（会误导人/会话，可能导致重复实验或证据误判）**

| 文件:行 | 现状文字 | 实际 |
|---|---|---|
| `README.md:10` | "项目暂停中…不租卡、不跑 GPU" | 4090 P0–P5 已跑完；A100 1.7B 正在跑 |
| `README.md:14` | "项目 2.0 代码 **仅骨架**（无实验代码/结果；P0 未启动）" | 99 个跟踪文件/0.41MB 代码 + 32 configs + 4 tests + 报告/结果 |
| `README.md:41,46-48` | "34 份审计报告 + 12 辅助"、"下一步：等解除暂停后从 P0 开始" | reviews 实为 **53 文件**（39 md 含 INDEX = 38 报告 + 14 辅助）；P0–P5 已完成 |
| `TEAM.md:97,101,103` | "当前状态快照（2026-11-28）… 代码仅骨架；P0 未启动"、"reviews 46 个文件" | 同上，已过期 |
| `projects/project2-posttrain/README.md:1,3` | "# 项目 2.0 代码骨架"、"P0 本地完成…**未租卡、未跑正式训练**" | 4090 P1–P5 已跑完；A100 在跑 |
| `project2/README.md:23-28,46` | L1–L4 层产物全部标 "**待建**" | 已实现（DATA_CARD、configs、src、verifier、smoke 等均存在） |
| `project2/README.md:112-115` | "不下载大数据集、不租卡、不跑 GPU…不提前写实验代码" | data/raw 1.23GB、A100 已跑、代码 99 文件 |
| `docs/00_index.md:4,13,45,56,113,123` | "项目暂停中…项目 2.0 未执行/仅骨架/无实验代码" | 同上 |

- **影响**：新会话/合作者/面试复盘会按"没有结果、P0 未开始"决策，**重复跑实验或重复消耗 GPU**；也可能误判"项目 2 尚未出结果"而错过证据更新。这是当前最容易被用户/面试官直接发现的矛盾。
- **修复成本**：低（纯文档，1 次状态同步 + 数字/链接引用），但**须 Lead 先确认 A100 真实进度与是否允许在文档中写结果数字**（见 §4 Q1）。

**P0-2｜根目录未跟踪的服务器启动脚本含服务器地址/root/SSH key 路径（仓库污染 + 安全风险）**

- 证据：`_start_d1_a100.py`（根目录，`git status` 未跟踪，gitignore 未覆盖）第 2 行：`connect("117.50.x.x", port=23, username="root", key_filename=<ssh-key-path>, ...)`（IP/路径已脱敏）；第 3 行含服务器训练命令。
- **影响**：一次 `git add -A` 即把服务器 IP/账号/私钥路径入库；若仓库未来公开（面试作品集常见），属于敏感信息泄露；且它是**一次性的 A100 启动脚本**，不属于任何项目目录，功能上又和 `projects/project2-posttrain/scripts/run_*` 重叠。
- **注意**：文件本身可能是**当前 A100 任务的启动凭据路径来源/操作记录**——本次只读审计不动它；处置需用户确认（模板化入库 or 移出仓库 or 仅 gitignore）。
- **同类**：`projects/project2-posttrain/reports/BUGS_AND_LESSONS.md:197` 有服务器 IP `117.50.x.x`（已入库，历史 bug 报告）。发布前建议脱敏（P1-8）——**本轮整改已脱敏**。

**P0-3｜`reviews/INDEX.md` 过期，项目 2 P0 的 4 份审计证据未被索引**

- 证据：`reviews/INDEX.md:4` "共 46 个文件 = 34 报告 + 12 辅助"；实际 `reviews/` = **53 文件**（38 份报告 + INDEX + 14 辅助）。新增未索引：`audit_20261128-1745_project2_p0.md`、`-1752_..._round2.md`、`-1756_..._round3.md`、`-1808_..._final.md`、`_p0_audit_verify.py`、`_p0_audit_verify_out.json`；§1"当前有效审计链"缺「项目 2.0 P0」一行（P0 审计已全部通过，是项目 2 的重要证据）。
- **影响**：审计闭环证据不可检索；INDEX 自称"46 文件"与实际不符（对"证据链"叙事是硬伤）；新增报告违反 TEAM.md"新增报告后同步 INDEX"约定。
- **修复成本**：极低（追加 4 行 + 2 辅助文件 + 1 条审计链 + 改计数）；本次按"不执行整改"约束**未改**。

### P1（8 项，影响维护/可复现/可索引；不需要动 GPU）

**P1-1｜服务器证据回传不完整，原始评测结果只在服务器（证据链风险）**

- 证据：`server_artifacts/`（50.5MB，已被忽略）只有 `a1/`（adapter + `eval_a1_C.json/preds`）与 `final/`（`summary.json`、`P1_P5_summary.md`、marker）；**`d1/` 为空**；`reports/P1_P5_summary.md` 显示 **60+ 条** eval/ppl 结果，但对应原始 `eval_*.json`/`.preds.jsonl` 未回传；`scripts/aggregate_results.py:6` 写死 `ROOT = Path("/workspace")`（只能服务器跑），且它生成的 `results/summary.json` 被人工改名复制成本地 `results/final_summary.json`（与 `server_artifacts/final/summary.json` 逐字节相同）。
- **影响**：A100/4090 实例释放后，报告里每个数字**无法本地重算/复核**（对比项目 1 的 `results/eval_*.preds.jsonl` 全部入库）；面试防守要求"每条数字能指到文件"，当前只有聚合表。另 `final_summary` vs `summary` 命名不一致，来源不易追溯。
- **建议**：定义"轻量证据回传"（eval json / preds / manifest 小文件 → `results/` 入库；adapter/大文件保持忽略），并加同步脚本与说明（方案 A4 / B2）。

**P1-2｜服务器路径 / 本地路径混用与硬编码**

- 证据：
  - server 路径写死：`configs/phase_a/*.yaml`、`configs/p3/*.yaml`、`configs/p4/*.yaml` 均为 `/workspace/...`；`scripts/run_phase_a_queue.sh`、`run_a100_grpo.sh`、`setup_a100.sh` 内 `/workspace`；`scripts/aggregate_results.py:6`。
  - 本机绝对路径：`configs/local/debug_a1.yaml:1-2`（`D:/models/...`、`C:/Users/...`）；`configs/global_frozen.yaml:11-12`（`D:/models`，注释"租卡时再拉"）；`data/DATA_CARD.md:238-240`（`E:\anaconda\...`）；`reports/LOCAL_DEBUG.md` 多处；`.run/Local_Debug_SFT.run.xml:8`（`E:\anaconda`）。
  - 报告/聚合表直接出现 `/workspace/...`（`reports/P1_P5_summary.md` 训练表、`reports/ALL_4090_EXPERIMENTS_DONE.json`）。
- **判断**：这些是**真实的运行环境路径**，不是错误；问题是**没有统一约定与说明**（哪类 config 属于服务器、哪些属于本机；`global_frozen.yaml` 作为"冻结口径"却放本机 model 路径），新人易混用/误跑。部分脚本已支持 env 覆盖（`smoke_0_6b.py:26`、`build_splits.py:303`、`WATCHDOG_*`），说明参数化可行。
- **影响**：可移植性差；迁移服务器/换机需手改多处；`/workspace` 写死导致 `aggregate_results.py` 无法本地重放。

**P1-3｜业务边界：项目 2 的测试/冒烟默认依赖项目 1 的 gitignored 数据；`data/fixtures/` 缺失**

- 证据：`tests/test_verifiers.py:30-38`：`GSM8K_DEV = ../../sft-peft-lab/data/processed/dev.jsonl`（"若文件不存在则 skip"），`MATH500_DEV = data/raw/math500_test.jsonl`（`data/raw/` 被忽略）；`scripts/smoke_0_6b.py:30`、`scripts/smoke_rl_toy.py:27` 的默认数据路径是 `projects/sft-peft-lab/data/processed/train.jsonl`；`project2/.gitignore:10` 预留了 `data/fixtures/*.large.jsonl` 但目录不存在；`data/processed` 的 manifest 与 `DATA_CARD` 已完整描述切分，但测试**没有可入库的小 fixture**。
- **影响**：新机器/CI `pytest` 会 skip 关键 gold 回放；项目 2 与项目 1 的数据边界在代码层模糊（项目 1 已冻结，项目 2 不应依赖其未版本化产物）。
- **建议**：把 40–100 条 dev/gold 小样本复制进 `projects/project2-posttrain/data/fixtures/`（`.gitignore` 只忽略 `*.large.jsonl`，可入库）并更新测试路径；或由 `build_splits.py` 生成 fixture（二选一，需用户拍板，见 Q3）。

**P1-4｜P0/P1/P3/P4/P5 报告不可索引；reports/ 混放三类内容；项目内文档无归处**

- 现状（`projects/project2-posttrain/reports/`，7 个文件 + `.gitkeep`）：`P0.md`、`P0_data.md`、`P0_verifier.md`（P0 报告 3 份）；`P1_P5_summary.md`（P1–P5 自动汇总 1 份）；`BUGS_AND_LESSONS.md`、`LOCAL_DEBUG.md`（运维/调试文档）；`ALL_4090_EXPERIMENTS_DONE.json`（完成 marker）。**无 P1/P2/P3/P4/P5 独立报告、无 INDEX.md**。
- 对应审计：`reviews/audit_20261128-1745/1752/1756/1808_project2_p0*.md`（4 份 P0 审计，均通过）；报告与审计之间**无交叉引用**（grep `reviews/` 在 project2 reports 中 0 命中）。
- README §3 的目录树**未包含** `tests/`、`server_artifacts/`、`.run/`、`.pytest_cache`；`reports/` 的职责（实验报告 vs 运维文档）未定义。
- **影响**：面试/复盘找证据需人肉翻 8+4 个文件；"P1/P3/P4/P5 做了什么"只有一张聚合表，**没有阶段结论/失败分析报告**（PPO 全 0 的失败分析只在 BUGS 文档里）。
- **建议**：新增 `reports/INDEX.md`（阶段 → 报告/审计/结果文件映射），并把运维文档移到项目内 `docs/ops/`（方案 B）或加 `reports/ops/` 子目录（方案 A 变体）。

**P1-5｜本地调试产物污染工作区：`results/local_metrics.jsonl` 未跟踪且未忽略**

- 证据：`configs/local/debug_a1.yaml:20` `metrics: results/local_metrics.jsonl`；实际文件 `projects/project2-posttrain/results/local_metrics.jsonl`（537B，`git status` 显示 `??`，未被 gitignore）。根 `.gitignore` 无 `results/local_*` 规则。
- **影响**：工作区长期脏（每次本地调试都提醒未跟踪）；误 `git add -A` 会把调试指标混入证据目录；违反"results/ 存放正式实验结果"的边界。
- **建议**：本地 debug 输出改到 `outputs/local_debug_a1/`（已被忽略），或 project2 `.gitignore` 增 `results/local_*`；并清理该未跟踪文件（需用户同意删除）。

**P1-6｜命名双轨/不一致（数据组、阶段、报告名）**

- 数据组：设计/README §4.3 约定 canonical `MATH-TRAIN`/`TUNE-G` 等；实际 `data/processed` 同时有 `A–H`（**硬链接别名**，已核实）与 `MATH-*/TUNE-*`；`configs/phase_a/*.yaml` 仍用 `A.jsonl`/`A6.jsonl`/`A6p.jsonl`；`configs/global_frozen.yaml:19` `groups: [A..H]`；`build_splits.py:16-17` 自述"主文件 A–H + 设计全名别名（硬链接/复制）"；`reports/LOCAL_DEBUG.md:39` 用 `A.jsonl`。
- 阶段：`configs/` 用 `phase_a/ p3/ p4/`；README §4.1 约定 `S0–S6`/`BUD-*`/`stage{N}_*.py`；报告用 `P0/P1_P5`；设计文档用 `P0–P6`（阶段）与 `P1–P5`（预算行，语义冲突——历史 D1 问题）。
- raw 文件：`data/raw/math500_test.jsonl`（测试用）与 `data/raw/test_math500.jsonl`（切分用）并存；`gsm8k_test.jsonl` vs `test_gsm8k.jsonl` 同理。
- **影响**：跨脚本/报告引用易错；新 A100/新机器拉数据时可能只同步一套名字（**硬链接在跨机复制后会变成两份真实拷贝**，磁盘与版本一致性风险）；"按 README §4 命名"的约定实际未生效。
- **建议**：明确"canonical 优先、A–H 为兼容别名（由 manifest/build_splits 维护）"，或反过来（需用户拍板，见 Q5）；至少加一份命名说明并把新文件统一到 canonical。

**P1-7｜project2 缺依赖/环境锁定文件（项目 1 有 `requirements.txt`）**

- 证据：`projects/project2-posttrain/` 根只有 `README.md`、`.gitignore`（无 `requirements.txt`/`pyproject.toml`/`environment.yml`）；项目 1 有 `requirements.txt`（340B）。project2 实际需要 transformers/torch/peft/datasets/accelerate/math-verify/vLLM/paramiko/compshare SDK 等，且服务器有 **3 套环境**（本地 `qwen` py3.11、A100 py3.12、vLLM 独立 venv，见 `reports/BUGS_AND_LESSONS.md:5` 与 `scripts/setup_a100.sh`）。
- **影响**：复现/换机需要从报告叙述反推版本；面试"可复现"会被追问。
- **建议**：新增 `requirements.txt`（分 core/server/vllm 三组或 `requirements/*.txt`）+ README 环境段（最小改动即可）。

**P1-8｜已入库的历史报告含服务器公网 IP（发布前脱敏）**

- 证据：`projects/project2-posttrain/reports/BUGS_AND_LESSONS.md:197`（`117.50.x.x`，本轮已脱敏）。未发现密码/token/私钥内容（扫描为路径/变量名误报，已逐项确认）。
- **影响**：仓库若作为作品集公开，暴露租用服务器地址（已释放也建议脱敏）；与 P0-2 同属"发布前卫生"。
- **建议**：脱敏为 `117.50.x.x` 或"公网 SSH 代理 IP"；`_start_d1_a100.py` 同理（不入库/模板化）。

### P2（10 项，美化/低风险；可批量顺手处理）

| # | 问题 | 证据 | 建议 |
|---|---|---|---|
| P2-1 | 评测实现双份、脚本导入风格不一致 | `src/eval_bench.py`（HF 评测）vs `scripts/eval_vllm.py`（vLLM 评测）；`scripts/build_splits.py:49` 用 `from src.common import`，`scripts/eval_vllm.py:13-14` 先 `sys.path.insert` 再裸 `from eval_verifier import` | README 注明 canonical（vLLM 为 P5 正式/ HF 为 fallback）；统一 import 方式 |
| P2-2 | `.run/` 入库但 `.idea/` 忽略；run config 含本机 SDK 路径 | `.run/Local_Debug_SFT.run.xml:8`（`E:\anaconda`）；`.idea/`/`.pytest_cache/` 被忽略 | 决定是否保留共享 run config；保留则去掉本机 SDK 或注明"示例" |
| P2-3 | 已填充目录仍留 `.gitkeep`；`data/fixtures` 规则无对应目录 | `configs/data/results/reports/src/scripts/.gitkeep` 均仍被跟踪（目录已非空）；`project2/.gitignore:10` | 删除 `.gitkeep`（现在目录已有文件）；建 fixtures 或删规则 |
| P2-4 | 根/项目 `.gitignore` 规则重复与兜底缺口 | 根 `.gitignore:8-11` 已忽略 `projects/*/outputs`、`data/{raw,processed}`，project2 `.gitignore:8-9` 重复；根缺 `server_artifacts/`、`results/local_*`、`_start_*.py` 兜底 | 收敛：项目 2 特有规则放 project2；根加兜底（见 P0-2/P1-5） |
| P2-5 | reports 混放"报告/运维文档/marker" | 见 P1-4 | 方案 A：加 `reports/INDEX.md` + 文档置 `reports/ops/`；方案 B：`docs/ops/` |
| P2-6 | `outputs/local_debug_a1/` 含整份 tokenizer（tokenizer.json 11.4MB + vocab 2.8MB + merges 1.7MB），53.7MB | 目录清单 | 本地调试产物，已被忽略；可清理或改 `save_adapter_only`（低优先） |
| P2-7 | 项目 1 遗留布局：`data/` 混放 3 个 prepare 脚本 + 数据；无 tests/；`docs/` 仅 1 文件 | `projects/sft-peft-lab/data/{prepare_gsm8k.py,check_contamination.py,make_general_holdout.py}` | **冻结项目不建议动**（仅记录） |
| P2-8 | 根 `.idea/` 与 project2 `.idea/` 两个 IDE 工程根并存（均忽略） | `git status --ignored` | 统一"用 project2 目录打开 PyCharm"（LOCAL_DEBUG 已这么写）；根 `.idea` 可留 |
| P2-9 | 完成 marker 与 summary 命名不一致/双份 | `reports/ALL_4090_EXPERIMENTS_DONE.json` vs `server_artifacts/final/ALL_4090_EXPERIMENTS_DONE`（无扩展名）；`results/final_summary.json` vs server `summary.json` | 在 reports INDEX 注明来源/重命名关系；后续统一命名 |
| P2-10 | DATA_CARD 称 raw ≈1.15GB，实测 1.23GB；processed 66MB（含硬链接别名）；LiveMathBench provenance `livemathbench_source.json` 位于 ignored `data/raw/`（DATA_CARD 有摘要） | `data/DATA_CARD.md:204`、`:29`；实测统计 | 更新数字；provenance 摘要已在 DATA_CARD，可接受 |

---

## 3. 推荐整改方案（两档）

> **前置约束**：当前 A100 在跑，本轮审计不执行任何整改；以下方案供 Lead/用户选择。项目 1、冻结设计、历史 reviews 报告均不在整改范围。

### 方案 A：最小改动（推荐；约 1–2h，无需 GPU/无需改代码路径）

适用于"近期要投递/继续实验，先把入口与索引修对"：

1. **状态同步（P0-1/P0-3）**：更新 `README.md`、`TEAM.md`（状态快照与 reviews 计数）、`projects/project2-posttrain/README.md`（标题/状态/§2 已完成项/§5 约束）、`docs/00_index.md` 的项目 2 段；`reviews/INDEX.md` 追加 4 份 P0 审计 + 2 辅助 + 「项目 2.0 P0」审计链 + 修正计数（53 文件/38 报告/14 辅助）。
2. **报告索引（P1-4）**：新增 `projects/project2-posttrain/reports/INDEX.md`：P0（3 份报告→4 份审计）、P1–P5（→`P1_P5_summary.md` + 各结果文件）、运维文档（LOCAL_DEBUG/BUGS_AND_LESSONS）、marker 来源说明；README 加链接。
3. **环境锁定（P1-7）**：新增 `projects/project2-posttrain/requirements.txt`（core/server/vllm 三组注释）+ README 环境段（从 BUGS_AND_LESSONS 摘版本）。
4. **未跟踪物处置（P0-2/P1-5）**：`_start_d1_a100.py` → 移入 `scripts/server/start_d1_a100.py` 模板化（host/user/key 读 env/参数）；或移出仓库 + 根 `.gitignore` 加 `_start_*.py`；`results/local_metrics.jsonl` → 本地 config 改输出到 `outputs/`，并删除残留（需用户确认）；`.gitignore` 补 `projects/*/server_artifacts/`、`projects/*/results/local_*`、`_start_*.py`。
5. **隐私（P1-8）**：脱敏 `BUGS_AND_LESSONS.md:197` 的服务器 IP。
6. **路径/命名说明（P1-2/P1-6，只加说明不改 YAML）**：新增 `projects/project2-posttrain/configs/README.md`：`local/`=本机绝对路径、`phase_a|p3|p4`=服务器 `/workspace` 路径、`global_frozen.yaml` 的 model 字段仅本地默认；数据命名 canonical vs A–H 别名（build_splits 维护）说明。
7. **验证**：`git status` clean；`python docs/architecture/check_links.py` 仍 PASS；不改任何实验产物/代码逻辑。

**方案 A 不解决**：服务器原始证据缺失（P1-1）、路径硬编码、命名双轨的物理统一——这些需要用户拍板走方案 B。

### 方案 B：彻底重排（需用户拍板 + Lead 执行 + 回归验证；涉及路径改写）

适用于"决定把 project2 作为长期主线/作品集仓库，愿意承担一次重排成本"：

1. **目录二分**：`projects/project2-posttrain/` 内改为
   `artifacts/{local,server}/`（`outputs/`、`server_artifacts/` 迁入，ignore 规则同步）、`docs/ops/`（LOCAL_DEBUG/BUGS_AND_LESSONS/runbook）、`reports/`（仅实验报告 + INDEX.md）、`scripts/{data,train,eval,server,util}/`、`configs/{local,server}/`（server 路径参数化）。
2. **证据回传流程（P1-1）**：`results/{raw,aggregated,local}/`；新增 `scripts/server/sync_artifacts.py`（rsync/scp 小文件 eval json/preds/manifest → `results/raw/`，若服务器存活）+ 文档："大文件不入库、小证据必入库"。
3. **命名统一（P1-6/P2-9）**：`build_splits.py` 只产出 canonical `MATH-*/TUNE-*`（A–H 仅在 manifest 中做别名映射，不再物理建文件/硬链接）；configs/tests/reports 同步；阶段编号按 README §4.1 `S0–S6/BUD-*` 落地，报告改名 `report_s0.md`…（或保留旧名 + INDEX 映射，避免破坏历史引用）。
4. **测试 fixture 化（P1-3）**：项目 1 dev 40–100 条 + MATH dev 小样本复制到 `data/fixtures/`（入库），`tests/test_verifiers.py` 改读 fixtures，不再依赖项目 1 未版本化数据。
5. **根目录治理（P0-2）**：删除/模板化 `_start_d1_a100.py`；根 `.gitignore` 收敛；可选新增根 `README` 的"当前实验状态"小节。
6. **不动的部分**：项目 1、`docs/design/current/`、`reviews/` 历史报告正文、`projects/archive/`。

**方案 B 的代价**：会改动已入库 configs/scripts 路径（历史报告中的路径引用需注解）、需要 Lead 在 A100 任务结束后执行、并跑一次 `pytest`+冒烟回归；**不建议在 A100 训练期间动**。

---

## 4. 需要用户拍板的问题（3–5 个）

1. **项目 2 的真实进度与文档口径**：是否确认"4090 P0–P5 已完成、A100 1.7B D1/GRPO 进行中、本地调试完成"？入口文档（根 README/TEAM/00_index/project2 README）是否立即按"已有部分结果（P1–P5 聚合）+ A100 进行中"更新？是否允许在 README/报告中写具体数字（涉及面试防守 R1 边界）？
2. **服务器证据策略**：是否要求把服务器上的 `eval_*.json`/`.preds.jsonl`/manifest 等**小文件回传并入库**（建立同步脚本/流程），还是接受"只保留 summary/P1_P5_summary，原始证据随服务器释放丢弃"？这决定 P1-1 是修还是记录接受。
3. **路径参数化**：configs 中的 `/workspace/...` 与 `D:/models`、`C:/Users/...` 是**保持现状只补说明**（方案 A），还是**参数化 + `configs/server|local` 分离**（方案 B）？另：`tests/` 依赖项目 1 数据是否改为项目 2 自带 fixtures（需复制少量数据入库，用户是否同意）？
4. **仓库公开与敏感信息**：`_start_d1_a100.py`（服务器 IP/root/SSH key 路径）与 `BUGS_AND_LESSONS.md` 中的服务器 IP 如何处理——移出仓库/模板化 + 报告脱敏，还是仅本地 gitignore？**仓库未来是否会公开**（决定脱敏严格度与是否清理历史 commit 中的 IP——历史 commit 里已有该 IP，彻底清除需改写历史，用户需明确）。
5. **重排幅度**：接受**方案 A（最小改动，1–2h，不动代码路径）**，还是授权**方案 B（彻底重排，改 configs/scripts 路径 + results 分层 + 命名统一，需 A100 结束后执行并回归）**？若选 B，是否同意把 reports 阶段名从 `P0/P1_P5` 改为 `S0–S6`（或只加 INDEX 映射不改名）？

---

## 5. 不建议动的部分（避免过度重排）

1. **`projects/sft-peft-lab/`（项目 1）全部**：已完成/冻结/两轮审计通过；`data/` 混放脚本是历史布局，改动会破坏结果引用与面试数字证据链。
2. **`docs/design/current/` + `docs/design/FROZEN.md`**：设计冻结区，不改内容；只更新入口索引文档。
3. **`reviews/` 历史报告正文**：38 份历史报告（32 份设计/评估 + 4 份 P0 审计 + 2 份面试评估 = 38，另有 INDEX 与 14 个辅助文件）是历史证据，只允许更新 `reviews/INDEX.md` 索引行，不改报告内容/文件名。
4. **`projects/archive/`**：只读归档（2 文件 + 空目录），保持现状即可；`grpo-lora-lab` 空目录无文件，无需处理。
5. **实验产物与数据物理位置**：`data/raw`（1.23GB）、`data/processed`（66MB）、`outputs/`（53.7MB）、`server_artifacts/`（50.5MB）均已被 ignore；除非选方案 B，否则不搬动（搬动收益低、破坏硬链接/路径引用风险高）。
6. **configs 的 `/workspace` 路径**：若选方案 A，保持原样（它们是可工作的历史配置），只加说明；不要为了"好看"重写已验证的配置。
7. **tests/ 与 src/ 现有文件位置**：只建议新增 fixtures 与 README 索引，不整体搬移；`status/` 类小问题（P2-3 的 `.gitkeep`）可顺手清理，非必须。
8. **根 `.idea/`**：已忽略，无入库风险，保留即可（P2-8 仅提示）。

---

## 6. 审计方法与限制

- 只读：仅执行 `git status/ls-files/check-ignore/log`、目录/大小统计、文件读取、哈希、`fsutil hardlink list`、grep、`python docs/architecture/check_links.py`；**未跑训练/评测、未删改任何文件、未读取凭据文件内容**（只看到 credentials 的**路径引用**）。
- 未覆盖：A100 服务器内部目录（无法/不应在训练期访问）、git 历史 commit 中的敏感信息清理可行性（需历史改写，超出只读审计）、实验数字正确性（由 auditor 审计，不属结构审计）。
- 已核实关键事实：8 组 legacy↔canonical 数据文件为**硬链接**（非拷贝）；`results/final_summary.json` ≡ `server_artifacts/final/summary.json`；`reports/P1_P5_summary.md` ≡ `server_artifacts/final/P1_P5_summary.md`；项目 1 自架构重排后 0 改动；grep 未发现密码/token/私钥内容（2 处服务器 IP 见 P0-2/P1-8）。

---

*本报告为只读结构审计，不构成整改执行；所有"建议"需 Lead/用户确认后再动。审计报告未加入 `reviews/INDEX.md`（按"不执行整改"约束，P0-3 已记录该索引过期；建议修复时一并追加本报告）。*
