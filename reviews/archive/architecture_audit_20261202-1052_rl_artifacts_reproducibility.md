# 工件审查：RL 数据/评测可复现性与目录结构

- 审查人：项目架构师 / architect（task-37；**只读**：未改代码/配置/数据，未跑 GPU，只写本文件）
- 审查时间：2026-12-02 ~10:50（Asia/Shanghai）
- 快照：`HEAD = 2b05593`（`fix(rl): use sampled-token logprobs; ...`）；工作区**有未提交改动**（Lead task-26 正在改 src/scripts/configs；auditor/auditor2 正在写 reviews）。本报告以"审查时工作区"为准，涉及未跟踪文件的结论在提交后可能变化（见 §8 复审清单）。
- 审查对象：D1/D2、B_band、E/业务子集；server/local 路径与 preflight；消融配置/结果/图表命名映射；表格/图表可重算性；最小目录/manifest 重排。
- 依据：`scripts/make_d1_d2.py`、`scripts/build_grpo_band.py`、`scripts/eval_risk_coverage.py`、`scripts/run_rl_gate.sh`、`scripts/make_figures.py`、`data/DATA_CARD.md`、`data/processed/D1_D2_manifest.json`、`docs/design/项目2.0_v2.1_业务与DAPO_20261202.md`（下称 v2.1 草案）、`projects/project2-posttrain/reports/{EXPERIMENT_PLAN_V2,RL_FIX_PLAN}.md`、`configs/server/tuning/rl_fix/`、`results/aggregated/`、`reports/figures/`。

## 0. 结论

**不通过（工件可复现性未达标；P0×5、P1×8）。** 当前 D1/D2 本身数值上可复现（独立重算通过），但**生成脚本与 manifest 未入库、且没有 hash/版本；gate 脚本调用了不存在的评测入口；协议上 D1/D2 拆了却仍用全 D 做选择/早停；gate_summary/hash 记录缺失；DAPO/B_band/risk-coverage 关键工件未纳入 VCS**。在关闭 P0 之前，**gate 结果与后续表格/图表无法从仓库重建或审计**。

- 若 P0-1..P0-5 关闭（且 P1 中 B_band/E business/manifest/预检/图表映射落地），可改判为**有条件通过**（见 §8 复审清单）。
- 好的一面（已核实）：D/D1/D2 计数与互斥正确、seed=42 可精确重放；E 的来源/license/revision 在 DATA_CARD 有记录；已入库的 `FINAL_ALL_RESULTS/final_summary/P1_P5_summary` 与 5 张图**数字一致**（本审查抽查 fig2/fig3/fig4 与 JSON 完全一致）；`run_rl_gate.sh` 已有 preflight 雏形与 env 覆盖。

---

## 1. D1/D2：数值可复现，但工件不可复现（P0）

### 1.1 独立重算（通过项）

用与本仓库 `make_d1_d2.py` 相同的规范化（`prompt` NFKC→小写→空白压缩→sha256）独立重算：

| 检查 | 结果 |
|---|---|
| D / D1 / D2 / E / B 行数 | 300 / 150 / 150 / 2519 / 5000 ✅ |
| D1 ∪ D2 == D（题面 key 集合） | ✅ True |
| D1 ∩ D2 | **0** ✅ |
| D1 ∩ E、D2 ∩ E、D1 ∩ B、D2 ∩ B | **均为 0** ✅ |
| D 内题面 key 重复 | 0 ✅ |
| seed=42 重跑 `random.Random(42).shuffle` 复现 D1 行 | **逐行完全一致** ✅ |
| D1/D2 行 `group` 字段 | 仍为 `"D"`（未改写成 D1/D2）⚠️ |

文件指纹（本审查实测，供补 manifest 用；sha256 取前 16 位）：`D.jsonl` 125,857B `a3a41871b08b668a`；`D1.jsonl` 67,943B `8b5c3f273a44eb2d`；`D2.jsonl` 57,914B `4e8c3ecec2f7e031`；`E.jsonl` 1,072,288B `9dba236603f2eb52`；`B.jsonl` 1,993,919B `6be436d065b8bd6f`。

### 1.2 P0 问题

**P0-1｜D1/D2 生成脚本与 manifest 不在版本库，manifest 无 hash/版本。**
- 证据：`git ls-files` 无 `scripts/make_d1_d2.py`（**untracked**）；`data/processed/D1_D2_manifest.json` 位于 **gitignored** `data/processed/`，不会随仓库发布。
- manifest 现状（只读）：`source: "data\\processed\\D.jsonl"`（Windows 反斜杠）、`D1_file/D2_file` 为 **本机绝对路径**（`C:\Users\...`）、仅 `seed/n_total/D1/D2/intersection`，**无**：源文件 sha256、D1/D2 文件 sha256/行数校验、题面 hash 集合摘要、D1/D2 与 B/E 的排除断言、生成脚本/参数/commit、生成时间。
- 影响：新机器/CI/面试官无法复现或核验 D1/D2；绝对路径在服务器/他人机器上无效；无法判断"某个 gate 结果用的是哪一版 D1/D2"。
- 建议路径（最小）：`projects/project2-posttrain/data/manifests/D1_D2_manifest.json`（入库），字段见 §6.2；生成器 `scripts/make_d1_d2.py` 一并提交，并在 `DATA_CARD`/`data/README.md` 引用。

**P0-2｜D1/D2 拆分未进入选择协议：gate 仍用全 D（D2 被用于模型选择/早停）。**
- 设计 v2.1 §3（`:74-85`）："D1：RL 选型/早停；D2：abstention 阈值校准；**D2 不参与任何模型选择**"。
- 实际：`configs/server/tuning/rl_fix/dpo_06b_gate.yaml:6` `dev_data: /workspace/project2-posttrain/data/processed/D.jsonl`（全 300）；`scripts/run_rl_gate.sh:86,108,120,132` 对 A2/DPO/GRPO/PPO 全部用 `--data "$DATA/D.jsonl"` 评测。DPO 的 best checkpoint 由全 D dev 选点 → **D2 参与了选择**，之后再用 D2 校准阈值即构成泄漏/自证。
- 影响：risk-coverage/abstention 结果不可信；D1/D2 的 150/150 拆分形同虚设。
- 最小修复：gate 的 `dev_data` 与 `--data` 全部改 `D1.jsonl`（`:6` 与 4 处 eval）；D2 只允许出现在 `eval_risk_coverage.py --calib`。

**P0-3｜`run_rl_gate.sh` 调用的评测入口不存在（gate 必失败）。**
- 证据：`scripts/run_rl_gate.sh:83,105,117,129` 调用 `scripts/eval_bench.py`；实际文件**只在** `src/eval_bench.py`（`scripts/eval_bench.py` 不存在，已用 `Test-Path` 核实）。与其对应，`src/eval_bench.py` 的 docstring 用法也是 `python src/eval_bench.py ...`。
- 影响：在服务器上逐行执行到 "[2/5] A2 SFT D-baseline" 即 `No such file or directory`，gate 无法产出任何结果。
- 最小修复：`sed`/编辑 4 处为 `src/eval_bench.py`（或新增 `scripts/eval_bench.py` 薄 wrapper，二选一并在 README 注明）。

**P0-4｜gate 结果不可追溯：缺 `gate_summary.json`、缺 adapter/tokenizer/commit hash。**
- v2.1 §6（`:139`）与 §11.2（`:243`）要求 gate 输出 `gate_summary.json`；`RL_FIX_PLAN.md:122` 要求"记录 adapter/tokenizer/commit hash"。
- 实际：`run_rl_gate.sh` 无任何 `git rev-parse`/sha256/`gate_summary` 生成逻辑（grep 无命中）；只保留 `a2_sft_D.json`、`dpo_best_D.json`、`grpo_D.json`、`ppo_D.json` 与各 `*_06b_gate/train_record.json`，判据需要人工对 log 比对。
- 影响：无法从 artifact 判定"gate 通过/失败"是由哪个代码/数据版本产生；面试/审计无法复核判据。
- 最小修复：`run_rl_gate.sh` 末尾调用新 `scripts/make_gate_summary.py`：读 4 个 `train_record.json` + 4 个 D 评测 JSON + `band_stats.json`，输出 `$OUT/gate_summary.json`（含判据布尔值、实际值、config sha256、adapter sha256、git commit、时间戳）。

**P0-5｜DAPO/risk-coverage/设计草案等关键工件未纳入 VCS（当前快照）。**
- untracked（截至审查时）：`src/dapo.py`、`tests/test_dapo.py`、`configs/server/tuning/rl_fix/dapo_06b_gate.yaml`、`configs/local/rl_smoke_dapo.yaml`、`scripts/make_d1_d2.py`、`scripts/eval_risk_coverage.py`、`reports/EXPERIMENT_PLAN_V2.md`、`docs/design/项目2.0_v2.1_业务与DAPO_20261202.md`。
- 更严重：工作区 `src/train_grpo.py:24` 已 `from dapo import ...`，而 `git ls-files` 中**没有 dapo.py**、`HEAD:src/train_grpo.py` 也没有该 import → 若只提交部分文件，HEAD 会引用不存在的模块；若全部提交，则当前 HEAD 与工作区不一致（gate 代码只存在于未提交状态）。
- 影响：gate 一旦运行，其代码/配置/设计依据无法从 commit 定位；"DAPO 已实现"在仓库层面不可验证。
- 最小修复：本轮结束前 `git add` 上述 8 个文件（含设计草案，即使未晋升 current）+ 在 `DATA_CARD`/`reports/INDEX.md` 登记；给 commit 打 tag（如 `rl-fix-v2`），gate 用该 tag。

---

## 2. B_band（N1 难度过滤）：生成器在库，但无 manifest/可核验产物（P1）

- 生成器：`scripts/build_grpo_band.py`（**tracked**），逻辑：读 `--data`（默认 B.jsonl），A2 SFT 采样 n1=8，保留 pass_rate∈[lo,hi] 的 prompt，输出 `--out`（B_band.jsonl）+ 可选 `--stats`。
- 现状：本地 `data/processed/B_band.jsonl` **不存在**（gate 未跑；它是服务器产物，`data/processed/` 被 ignore）；仓库内**没有** B_band 的 stats/manifest/kept 列表。
- 缺口（P1-1）：
  1. `--stats` 字段只有 `data/out/n1/band/kept/kept_ratio/stats/seconds`，**缺** model、adapter、采样 seed（`torch.manual_seed(seed)` 只固定 torch，未固定 prompt 顺序外的采样流；temperature/top_p 有参数但未写入 stats）、limit、git commit、输入 B 的 sha256、kept 行 hash 摘要；
  2. `run_rl_gate.sh:13` 默认 `BAND_LIMIT=1000`：B 有 5000 题，band 只在**文件前 1000 题**上建（非随机抽样），但未在任何 artifact 记录"gate 用 1000/全量 5000"——full 阶段若用全量 B_band，与 gate 的 B_band 不是同一分布；
  3. `run_rl_gate.sh:48` 在 `BAND_REBUILD=1` 时直接 `rm` band_stats，**不保留历史版本**；`band_stats.json` 只写服务器 `$OUT`，未回传入库；
  4. 无脚本在训练前校验 `B_band` 的 manifest 与 B 的对应关系（只有行数/band/zero-var 的即时断言 `:61-79`）。
- 影响：GRPO/DAPO/PPO 训练数据不可复现；"B_band kept=N" 的数字无法独立核验；gate 与 full 的数据口径可能不一致。
- 最小修复（§6.3）：`data/manifests/B_band_manifest.json` 记录 inputs/outputs/hashes/args/kept-hash/limit/seed/commit；gate 完成后回传该 manifest + `band_stats.json`（小文件，入库）；`BAND_LIMIT` 与 `BAND_REBUILD` 写入 manifest。

## 3. E 业务子集：未定义/未物化（P1）

- E 现状：`E.jsonl` = 2,519 题，`source` 分布：`gsm8k_test` 1319 / `gsmsymbolic` 500 / `livemathbench` 200 / `math500` 500（本审查实测）；来源/license/revision 在 `DATA_CARD.md` §2 有记录 ✅。
- 设计 v2.1 §3（`:77`）只写"E：仅最终报告"，§6 Stage 4 写"在 E 报 coverage/selective accuracy/..."；`scripts/eval_risk_coverage.py:164` 的帮助文本为 `--eval required, help="E 或业务子集 JSONL"`，但仓库中**不存在** `E_business.jsonl`、子集规则或 manifest。
- 影响：业务 proxy（K12 作业辅导）的评测口径未固化；"E 业务子集"在不同口径（全 E / 难度分层 / 年级分层）下数字不可比；risk-coverage 结果无法说明用的是哪一版子集。
- 建议（P1-2）：二选一并落文档——
  - **A（推荐，最小）**：明确"E 全量 = 业务 proxy"，在 `DATA_CARD`/`reports/INDEX.md` 写明；`eval_risk_coverage.py` 输出记录 `eval_file_sha256` + `eval_source_distribution`；
  - **B**：定义 `E_business`（如仅 K12/小学-初中难度/特定 source 子集）并生成 `data/manifests/E_business_manifest.json`（规则、seed、行 id 列表 hash、来源分布）。

## 4. server/local 路径与 preflight 一致性（P1-3/P1-4）

### 4.1 路径布局实测

| 项 | 现状 | 风险 |
|---|---|---|
| 服务器数据根 | **两套**：`/workspace/project2-posttrain/data/processed/`（phase_a、rl_fix 等 **17 处**）与 `/workspace/data/processed/`（`p3/bc_06b.yaml` + 2 个旧 pairs 路径，**3 处**）；另有 `/workspace/scratch/pairs_smoke3.jsonl`（2 个 smoke 配置） | 同一逻辑数据两个物理根；`run_rl_gate.sh:20-23` 甚至写"兼容旧数据根"的 copy 逻辑 → 配置与脚本对根目录的假设不一致 |
| 服务器 metrics | 8 个配置写 `/workspace/results/metrics.jsonl`（实例根），其余结果在 `/workspace/outputs/...` | 结果分散两处；回传/汇总易漏 |
| 本地配置 | `configs/local/*.yaml` 用 `D:/models/...` 与相对 `outputs/...`、`data/processed/...`；`configs/local/rl_smoke_*.yaml` 为相对路径（可在项目根直接跑）✅ | 与 server 绝对路径风格不同；`configs/README.md` 有映射说明 ✅ 但未覆盖新 `tuning/rl_fix` |
| 文档映射 | `configs/server/README.md` 给出 `/workspace/... ↔ 本地` 映射 ✅ | 未提及 `/workspace/data` 旧根、`/workspace/results` 与 `project2-posttrain/data` 新根 |

### 4.2 preflight 覆盖（P1-4）

`run_rl_gate.sh:27-38` 的 preflight **只检查存在性**：`ALL_SEEDS3_DONE`、无 SFT 进程、`A/B/D.jsonl`、`dpo_pairs`、adapter 目录/adapter_model、DPO config。**缺**：
- D1/D2、B_band、E 文件及其 manifest/hash 校验；
- `data/processed/splits_manifest.json`/`hash_intersection.json` 与当前数据一致性的校验（grep 全仓库 scripts **0 命中** sha256/manifest 验证逻辑）；
- DPO pairs 的生成脚本/版本/seed（pairs 来自 `sample_pairs_vllm.py`，但仓库无 pairs 的 manifest）；
- adapter 的 sha256（只有目录存在）、tokenizer、git commit；
- 磁盘/显存/GPU 空闲的显式检查（仅 pgrep SFT 进程）；
- **本地等价 preflight**：`make_d1_d2.py`/`eval_risk_coverage.py` 可在本地跑（CPU/GPU），但无 `--check`/preflight 校验 D/D1/D2/E 的 sha256 与互斥。
- 建议：新增 `scripts/preflight.py`（本地/服务器共用，见 §6.4），`run_rl_gate.sh` 第一步调用并输出 `preflight_report.json`。

## 5. 消融配置/结果/图表命名映射 & 可重算性（P1-5/P1-6/P1-7/P1-8）

### 5.1 配置 → 结果 → 报告/图表 映射现状

| 方法（gate） | 配置 | 计划产物（`RL_FIX_PLAN` §4） | 实际存在 | 问题 |
|---|---|---|---|---|
| DPO | `configs/server/tuning/rl_fix/dpo_06b_gate.yaml`（tracked） | `$OUT/dpo_06b_gate/train_record.json`、`dpo_best_D.json` | 无（gate 未跑） | 产物名不含 config/seed/commit；`best` 目录与 `train_record` 分离 |
| GRPO | `grpo_06b_gate.yaml`（tracked） | `$OUT/grpo_06b_gate/train_record.json`、`grpo_D.json` | 无 | 同上 |
| PPO | `ppo_06b_gate.yaml`（tracked） | `$OUT/ppo_06b_gate/train_record.json`、`ppo_D.json` | 无 | 同上 |
| **DAPO** | `dapo_06b_gate.yaml`（**untracked**） | **无**（`run_rl_gate.sh` 未包含 DAPO，grep 无命中） | 无 | 配置存在但无 runner/命名，未来易串台 |
| 旧 P1/P3/P4/P5（已完成） | `configs/server/{phase_a,p3,p4}/` | `/workspace/outputs/<arm>` → `results/aggregated/*` | ✅ 已入库聚合 | 旧结果与 v2.1 新结果**同名空间相邻**（`p3_dpo_06b` vs `rl_fix/dpo_06b_gate`），报告中必须按 `stage` 区分 |

**串台风险点（P1-5）**：同一 `dpo/grpo/ppo` 前缀会出现在旧 `p3_*`（已作废结论）与 v2.1 `rl_fix/*`（待重跑）两套结果中；当前结果文件命名没有 `v2.1`/`run_id`/`seed`/`commit` 字段，2 seed 后同方法文件会互相覆盖（`train_grpo.py` 的 `save_dir` 固定）。建议为 v2.1 引入 `run_id = <method>_<stage>_s<seed>_<git7>_<YYYYMMDDHHMM>`，并落 `results/runs/runs_index.json`；旧结果不动，报告中按 `stage` 区分。

### 5.2 表格/图表能否从 artifact 重算（P1-6）

- **表格**：可以。`reports/FINAL_RESULTS_20261130.md` 的 P5/A100 数字与 `results/aggregated/FINAL_ALL_RESULTS.json` 一致（抽查 4 组全部一致）；`P1_P5_summary.md`、`final_summary.json` 在库。但没有 `make_tables.py`（手工抄写）→ P2。
- **图表**：**不能自动重算**。`scripts/make_figures.py:81`（fig1 值）、`:102-108`（fig2）、`:133-134`（fig3）、`:158-161`（fig4）、`:193`（fig5）**硬编码数字**；脚本不读取任何 JSON，仅"按最终有效结果人工同步"。本审查确认**当前数字与 JSON 一致**（fig2/3/4 抽查全对），但若 JSON 更新，图表不会自动更新，也无断言。
- **风险**：报告/图表/JSON 三者靠人工保持同步；无 `figures/INDEX.md` 记录"图 → 源 artifact 路径/字段"。

### 5.3 索引/文档同步（P1-7）

- `reports/INDEX.md:4` 最后更新 **2026-11-30**：未列 `RL_FIX_PLAN.md`、`EXPERIMENT_PLAN_V2.md`、v2.1 设计草案、本轮 12-02 审计；
- 根 `README.md:5/8` 与 `PROJECT_STRUCTURE.md` 仍写"2026-11-30 实验全部结束"，未提 v2.1/RL 修复/risk-coverage 工作流（草案期可接受，但 **gate 前必须更新**，否则入口文档与工件现实脱节）；
- `reviews/INDEX.md:3` 计数口径过期（见 §8 P1-6）；12-02 新增 4 份审计未入索引。

### 5.4 D1/D2 命名与字段登记（P1-8）

- D1/D2 行内 `group` 仍为 `"D"`（本审查实测），下游若按 `group=="D"` 过滤会把 D1/D2 混同全 D；需在 manifest 显式声明"D1/D2 由文件+manifest 定义，行内 group 不变"或给每行加 `split` 字段（加字段会改变文件 hash，需同步 manifest）；
- `DATA_CARD.md` §4/§8.2/§10 未登记 D1/D2（无行数/无 sha256/复现命令无 `make_d1_d2.py` 步骤）；`data/README.md` 亦未提；
- 设计全名（`MATH-*`/`TUNE-*`）未给 D1/D2 起 canonical 别名（如 `MATH-RLHFDEV-D1/D2`），与既有"短名↔设计名"约定不一致。

## 6. 最小目录/manifest 重排建议（不改数据物理位置）

> 原则：**数据（raw/processed/outputs/artifacts server）继续 gitignored**；只把**小 manifest / 结果索引 / 生成脚本**入库；不移动已有大件，不重命名已入库结果。

### 6.1 新增入库目录（建议路径）

```text
projects/project2-posttrain/
├─ data/
│  ├─ DATA_CARD.md                  # 增补 §3 D1/D2、§8.2 processed sha256、§10 make_d1_d2 步骤
│  └─ manifests/                    # ★ 新增（tracked；小 JSON）
│     ├─ README.md                  # 各 manifest 字段/生成命令/commit 约定
│     ├─ splits_manifest_v2.json    # A–H + D1/D2 + A6/A6′：rows/bytes/sha256/seed/git commit（可从 processed 的 splits_manifest 扩展）
│     ├─ D1_D2_manifest.json        # 见 §6.2 字段
│     ├─ B_band_manifest.json       # gate 后生成并回传（见 §6.3）
│     └─ E_business_manifest.json   # 若定义业务子集（否则写 README 说明 E 全量=proxy）
├─ results/
│  └─ runs/                         # ★ 新增（tracked；每 run 一个 ≤2KB JSON）
│     ├─ runs_index.json            # run_id → config/输出/manifest/报告/图
│     └─ rl_fix/<run_id>.json       # 训练记录摘要（路径指向 artifacts/server 原始件）
├─ reports/figures/
│  └─ INDEX.md                      # ★ 新增：fig → 源 JSON 文件 + 字段 + 生成脚本版本
└─ configs/server/tuning/rl_fix/
   └─ README.md                     # ★ 新增：config ↔ 预期输出 ↔ 评测 ↔ 报告/图 对照表
```

### 6.2 `D1_D2_manifest.json` 建议字段（最小）

```json
{
  "generated_by": "scripts/make_d1_d2.py",
  "generated_at": "2026-12-02T..+08:00",
  "git_commit": "<hash>", "args": {"data": "D.jsonl", "n1": 150, "seed": 42},
  "source": {"file": "D.jsonl", "rows": 300, "sha256": "a3a41871..."},
  "D1": {"file": "D1.jsonl", "rows": 150, "sha256": "8b5c3f27...", "question_hash_set_sha256": "..."},
  "D2": {"file": "D2.jsonl", "rows": 150, "sha256": "4e8c3ece...", "question_hash_set_sha256": "..."},
  "intersections": {"D1_D2": 0, "D1_E": 0, "D2_E": 0, "D1_B": 0, "D2_B": 0},
  "row_group_note": "行内 group 仍为 D；D1/D2 由本 manifest 定义",
  "exclusions": ["D2 不参与模型选择/早停", "E 不参与任何选型"]
}
```
> 去除 `C:\Users\...` 绝对路径（改仓库相对路径）；`source` 用 POSIX 路径。

### 6.3 `B_band_manifest.json`（gate 后自动生成）

字段：`git_commit`、`model`、`adapter`（+sha256）、`data`（B sha256）、`n1=8`、`band=[0.2,0.8]`、`limit`（1000 或 0=全量）、`sampling`（temperature/top_p/seed）、`kept`/`kept_ratio`、`kept_question_hash_set_sha256`、`pass_rate_hist`、`zero_var`、`stats_file`、`generated_at`。原 `B_band.jsonl` 继续只留服务器（gitignored）；若需更强调可复核，可入库 `kept_ids.json`（若 <50KB）。

### 6.4 gate 修复清单（最小改动，路径明确）

1. `scripts/run_rl_gate.sh`：`scripts/eval_bench.py` → `src/eval_bench.py`（4 处）；`--data "$DATA/D.jsonl"` → `D1.jsonl`（4 处）；`dpo_06b_gate.yaml:6 dev_data` → `D1.jsonl`；
2. `run_rl_gate.sh` 开头调用 `scripts/preflight.py`，输出 `$OUT/preflight_report.json`；末尾调用 `scripts/make_gate_summary.py`，输出 `$OUT/gate_summary.json`（含 §11.2 每条判据的 actual/pass/fail）；
3. 在 `run_rl_gate.sh` 中记录 `git rev-parse HEAD`、`sha256sum`（adapter_model / B_band / D1 / D2 / configs）写入 `$OUT/versions.json`；
4. `run_rl_gate.sh` 增加 DAPO 段（`configs/server/tuning/rl_fix/dapo_06b_gate.yaml`），或在脚本头明确"Tier-1 gate 不含 DAPO"并删除/归档该配置，二选一，避免孤儿配置；
5. `scripts/preflight.py` 校验：`data/manifests/*.json` 存在且 sha256 与当前文件一致；D1/D2/B_band/B/D/E 关键文件存在；`D1∩D2=0`、`D1/D2∩E=0`；adapter sha256；`git status` 是否 clean（防止用未提交代码跑 gate）；
6. `scripts/eval_risk_coverage.py`：新增 `--seed`（采样）；输出增加 `git_commit/eval_file_sha256/calib_file_sha256/seed/model_adapter_sha256/per_row`（或 `--dump-preds`）；`--calib` 断言只接受 D2。
7. `scripts/make_figures.py`：改为读取 `results/aggregated/FINAL_ALL_RESULTS.json` + `final_summary.json`（或 `figures/figN.source.json`），断言与硬编码一致后出图；新增 `reports/figures/INDEX.md`。

## 7. 不建议改动（避免过度重排）

1. **已入库的旧结果**（`FINAL_ALL_RESULTS.json`、`final_summary.json`、`P1_P5_summary.md`、`a100/`、`reports/figures/`）：当前数字与图表一致，不改名/不重排；只需补图表溯源索引。
2. **数据物理位置**：`data/raw`、`data/processed`、`outputs/`、`artifacts/server/` 保持 gitignored；不为了"目录好看"迁移大件（会破坏硬链接/路径引用）。
3. **项目 1 与 archive**：不动（只读）。
4. **SFT 定稿文件**：不改（`RL_FIX_PLAN` 边界）。
5. **旧结果命名空间**（`p3_*`、`p4_*`）：保留，用报告/索引中的 `stage` 区分；不要给旧结果改名（会破坏历史报告引用）。

## 8. 复审清单（最小可关闭项）

| 优先级 | 关闭条件（可验证） |
|---|---|
| P0-1 | `make_d1_d2.py` 入库；`data/manifests/D1_D2_manifest.json` 入库且含 sha256/seed/commit/互斥断言；`DATA_CARD`+`data/README` 引用 |
| P0-2 | gate/DPO 早停改用 D1；D2 只出现在 risk-coverage `--calib`；grep 全仓 `dev_data: .*D.jsonl`/`--data .*D.jsonl` 为 0 |
| P0-3 | `run_rl_gate.sh` 4 处评测入口指向存在文件；`bash -n` 通过 |
| P0-4 | gate 产出 `gate_summary.json` + `versions.json`（含 git commit/adapter sha256/各判据） |
| P0-5 | 8 个 untracked 工件全部入库；`git status --short` 无关键未跟踪工件；给 gate 打 tag |
| P1-1 | `B_band_manifest.json` 入库（含 model/adapter/limit/seed/输入输出 sha256/kept-hash） |
| P1-2 | E 业务子集：定义 manifest 或明确"E 全量=proxy"；risk-coverage 输出含 seed/文件 sha256/逐行记录（或 preds） |
| P1-3 | server 双数据根/旧 pairs 根在文档明确（或统一根）；configs 路径约定表更新到 `tuning/rl_fix` |
| P1-4 | `scripts/preflight.py` 校验 manifest/hash/commit/D1-D2-E-B_band 互斥；gate 输出 `preflight_report.json` |
| P1-5 | v2.1 引入 `run_id`（method/stage/seed/git7）与 `results/runs/runs_index.json`，避免 2 seed/旧结果串台 |
| P1-6 | `make_figures.py` 读 JSON + 断言；`reports/figures/INDEX.md` 建立 fig→artifact 映射 |
| P1-7 | `reports/INDEX.md`/根 README/PROJECT_STRUCTURE 在 gate 前更新；`reviews/INDEX.md` 计数与 12-02 审计入索引 |
| P1-8 | `DATA_CARD`/`data/README` 登记 D1/D2（行数/sha256/复现命令/canonical 别名/行内 group 说明） |

> 补充（P1-7 计数证据）：`reviews/INDEX.md:3` 仍写"54 个文件"，而审查时实测 root `reviews/` 11 + 项目 archive 50 = **61 文件**（本报告写入后 root 12 → 62，且 12-02 的 4 份新审计未入索引）；数量需按"root + 两项目 archive"口径重算并注明。

---

*本报告只读（未改代码/数据；未跑 GPU）。审查时工作区含 Lead/auditor/auditor2 的未提交改动，结论以审查快照为准；P0-5 若在本轮后提交完成，可按 §8 复审。*
