# 工件复审（v2.2）：D1/D2/K12、gate 可审计性、run_id/映射、图表可重算

- 审查人：项目架构师 / architect（task-40；**只读**：只写本文件，未改代码/配置/数据、未跑 GPU）
- 审查时间：2026-12-02 11:39（Asia/Shanghai）
- 快照：`HEAD = d0b55f1`（`docs(rl): finalize v2.2 experiment plan and gate map`）+ **未提交工作区**（`git status` 24 项改动/9 项 untracked；Lead 与 auditor/auditor2 正在并行编辑，含 `run_rl_gate.sh`、`make_gate_summary.py`、DAPO configs、设计草案等）。
- 上一轮：`reviews/architecture_audit_20261202-1052_rl_artifacts_reproducibility.md`（不通过，P0×5/P1×8）。本轮对象：commit `2feefb2`/`d0b55f1` + 工作区。
- 验证执行（只读、本地 CPU）：`pytest tests -q -p no:cacheprovider` → **212 passed**；`bash -n run_rl_gate.sh` → OK；本地 D1/D2/K12 等 8 个切分文件独立 sha256 复核。

## 0. 结论

**有条件通过**（工件结构已大幅收敛；**但 gate/sign-off 前必须关闭 P0-1..P0-6，当前不能签核，也不能把 gate 结果当最终证据**）。

- **已关闭（上轮 P0）**：gate 评测入口改 `src/eval_bench.py` ✅；gate/DPO 全部改用 D1（无残留 D 全量用于选择）✅；`make_d1_d2.py`、`make_k12_calib.py`、`make_gate_summary.py`、`eval_risk_coverage.py`、`dapo.py`、`test_dapo.py`、设计草案/计划/预注册已入库 ✅；本地切分文件 hash 与 tracked manifest 完全一致（8/8）✅。
- **未提交但工作区已有**：DAPO gate 步骤（`run_rl_gate.sh` 工作区 6 步；**HEAD d0b55f1 仍是 5 步、无 DAPO**）、configs README 的 DAPO 更新、5 个 DAPO full/LOO 配置、`aggregate_stats.py`。**这些在提交前不算已关闭**（见 P0-5/P0-6/P1-7）。
- **仍未关闭（6 个 P0）**：① 冻结用 JSON manifest 不在库（`data/manifests/` 不存在，JSON 仍在 gitignored `data/processed/`，tracked 的只是 MD 摘要）；② server/local 一致性无 server 侧 hash 证据（计划文档自述"server 上传待完成"）；③ gate 输出不可审计（`versions.json` 缺 commit/adapter/tokenizer/hash，`gate_summary` 无判据 pass/fail，train_record 字段不足以判定预注册条件，`|| true` 吞错、输出路径未按计划回传）；④ 业务 primary（E-GSM8K coverage）所需工件/脚本缺失；⑤ DAPO full/LOO 配置未入库且预注册/计划/配置 README 对"DAPO 完整度"表述冲突；⑥ 统计复算脚本 `aggregate_stats.py` 未入库。
- 另外：**gate 尚未运行**（工作区/`artifacts/server` 均无 `rl_fix` 输出），本复审只能审"生成器与工件契约"，无法审实际 gate 数字；gate 跑完后需按 §6 再抽验一次。

---

## 1. 重点一：D1/D2/K12 server/local 一致性

### 1.1 本地一致性（通过，已独立复核）

本地 `data/processed/` 实际文件与 tracked `reports/RL_DATA_SPLIT_MANIFEST.md` 声明**逐项一致**（本审查独立计算 sha256 前 16 位）：

| 组 | 文件 | bytes | sha256[:16] | 与 manifest |
|---|---|---:|---|---|
| A | `A.jsonl` | 24,357,358 | `a077d4352c1eb777` | ✅ |
| B | `B.jsonl` | 1,993,919 | `6be436d065b8bd6f` | ✅ |
| C | `C.jsonl` | 117,996 | `4777e3b9e7a48b4d` | ✅ |
| D | `D.jsonl` | 125,857 | `a3a41871b08b668a` | ✅ |
| D1 | `D1.jsonl` | 67,943 | `8b5c3f273a44eb2d` | ✅ |
| D2 | `D2.jsonl` | 57,914 | `4e8c3ecec2f7e031` | ✅ |
| K12 | `K12_calib.jsonl` | 146,852 | `39a033163d1e6190` | ✅ |
| E | `E.jsonl` | 1,072,288 | `9dba236603f2eb52` | ✅ |

- 交叉验证（独立 qkey 重算）：K12∩A6=**200**（按构造来自 GSM8K train，符合"A6 不用于 K12 业务表"声明）、K12∩{A,B,C,E}=**0**；D1/D2 与 E/B/A/C 交集沿用上轮 0 的结果；D1/D2/K12 行数 150/150/200 ✅。
- K12 行字段：`group="K12_CALIB"`、`id="k12-calib-0000..0199"`、`source="gsm8k_train_k12_calib"` ✅（未混入 A6 训练集身份）。
- **D1/D2 行内 `group` 仍为 `"D"`**（未改 split 字段），下游按 `group=="D"` 过滤会混同全 D——需在 manifest 显式声明，见 P1-5。

### 1.2 服务端一致性（未能审计 → P0-2）

- 计划文档自己写的状态：`reports/EXPERIMENT_PLAN_FINAL_20261202.md:200` "数据：D1/D2/K12 已生成本地 manifest；**server 上传待完成**"——而 task 描述称"已在 server 生成"；两者不一致，仓库内**没有** service 侧 hash/manifest/上传记录可核。
- 更根本的：`make_d1_d2.py`/`make_k12_calib.py` 生成的 manifest（`data/processed/D1_D2_manifest.json`、`K12_calib_manifest.json`）**写入绝对路径**（如 `C:\Users\...\D1.jsonl`）且无 sha256/commit；若在 server 独立生成，manifest 的路径字段必然不同 → 即使用同样数据，**两个环境的 manifest 文件内容也不一致**，无法用 manifest 本体判断"server/local 同版"。
- 建议（见 §5）：manifest 全部用**仓库相对路径** + 内容 sha256，tracked 到 `data/manifests/`；server 侧上传后回填 `source: "server", server_path, server_sha256, uploaded_at, git_commit` 字段（或直接把 server 生成的 `RL_SPLIT_MANIFEST.json` 回传到 `data/manifests/`，与本地逐字节 diff）。

---

## 2. 重点二：gate 输出可审计性

### 2.1 已修复并复核通过

- 评测入口：`run_rl_gate.sh` 5 处均调用 `src/eval_bench.py`（`run_rl_gate.sh:95/117/129/141/153`），`scripts/eval_bench.py` 不存在的问题已消除 ✅（上轮 P0-3 关闭）。
- D1 使用：DPO `dev_data: .../D1.jsonl`（`dpo_06b_gate.yaml:6`）；A2/DPO/GRPO/PPO/DAPO 的评测均 `--data "$DATA/D1.jsonl"`（`run_rl_gate.sh:98/120/132/144/156`）；grep 全 `rl_fix` 配置/脚本已无"全 D 评测"残留（唯一 `D.jsonl` 是 `make_d1_d2.py:31` 的源数据与 `run_rl_gate.sh:34` 的存在性检查）✅（上轮 P0-2 关闭）。
- DAPO gate **工作区已加入**：`run_rl_gate.sh:149-159` 跑 `dapo_06b_gate.yaml` + `dapo_D.json` 评测（**HEAD d0b55f1 未含该段**，`git show HEAD:...run_rl_gate.sh` 只有 5 步、无 DAPO；提交后才算关闭）⚠️。
- 脚本可执行性：`bash -n run_rl_gate.sh` 通过；`pytest tests -q` = **212 passed** ✅。

### 2.2 仍不可审计（→ P0-3）

1. **`versions.json` 字段严重不足**（`run_rl_gate.sh:48-57` 只写 date/model/sft_adapter/pairs/data_root/gate_configs）：
   - 缺 **git commit / dirty 标记**、缺 **adapter sha256**、缺 **tokenizer 版本/路径**、缺各 config 文件 sha256、缺 B_band/band_stats sha；
   - 而 `EXPERIMENT_PLAN_FINAL_20261202.md:113` 明确要求 "adapter/tokenizer/git commit 写入 `versions.json`"；`PREREGISTRATION_RL_20261202.md:113` 要求 "预注册文件版本与 commit hash"。
   - 当前若用 dirty worktree 跑 gate（正在发生，见 §4），事后无法判断 gate 是哪个代码版本产出的。
2. **`gate_summary.json` 不产出判据结论**（`make_gate_summary.py:36-46`）：只汇总 `records/evals/missing`；**没有** 按 `PREREGISTRATION_RL_20261202.md:60-64` / `EXPERIMENT_PLAN_FINAL_20261202.md:105-116` 逐条输出 `{criterion, actual, pass}`，也没有 overall gate 判定。
3. **train_record 字段不足以机械判定判据**：
   - GRPO/DAPO：`reward_mean` 是全步均值（`src/train_grpo.py:296`），判据要求"reward mean（近 10 步）"（PREREG:63）；无 NaN 标记；EOS/KL/clipfrac 只有 last 值（`train_grpo.py:297-302`）——趋势类判据（≥10 步 EOS=0）无法从 record 判定（per-step log 只留在服务器 `log` 路径，未回传）；
   - PPO：只记 `last_value_loss/last_explained_var`（`src/train_ppo.py:296-314`），**无 initial value loss/entropy**，无法判定"value loss↓≥30% 或 EV>-1、entropy>0.5×初始"；
   - 无任何 `nan/inf` 标志（grep 三个 train 脚本无 `nan` 字段）。
4. **错误被吞**：`run_rl_gate.sh:162` `make_gate_summary.py ... || true`——gate summary 失败不阻断，gate 可"无 summary 结束"。
5. **输出路径与计划不符、无回传**：计划要求 `reports/gate/gate_summary.json`（`EXPERIMENT_PLAN_FINAL_20261202.md:194`），脚本写 `$OUT/gate_summary.json`（服务器 `/workspace/outputs/rl_fix/`）；仓库无同步脚本/无回传目录，`artifacts/server/` 也没有 `rl_fix/` 产物——**gate 结果目前无处可审计**。
6. **gate 未运行**：FINAL_PLAN:203 自述"gate 未开跑"；本审查确认本地/仓库无 gate 输出，故无法复核实际数字。

---

## 3. 重点三：run_id / 命名 / 映射

（P1-1；上轮 P1-4/P1-5 未关闭）

1. **无 run_id**：`run_rl_gate.sh:11` `OUT=/workspace/outputs/rl_fix` 固定目录；DPO/GRPO/PPO/DAPO gate 复用同名 `*_06b_gate` 目录 → 2 seed/重跑会**覆盖**；计划要求的 `results/runs/runs_index.json`（FINAL_PLAN:190）**不存在**。
2. **命名误导**：评测文件 `a2_sft_D.json`、`dpo_best_D.json`、`grpo_D.json`、`ppo_D.json`、`dapo_D.json`（`run_rl_gate.sh:99/121/133/145/157`）实际评的是 **D1**，文件名仍写 `D` → 报告/表格引用时极易串台。
3. **DAPO full/LOO 配置未入库**（5 个 untracked）：`dapo_06b_full.yaml`、`dapo_06b_loo_no_{ds,clip_high,overlong,token_level}.yaml`；且计划 §7 的"GRPO + 同 prompt 过滤/同 token 控制"、§3 的"DAPO+KL=0.02 稳定性对照"没有对应配置（P1-1/§4 P0-5）。
4. **gate→eval→报告→图 无映射表**：`configs/server/tuning/rl_fix/README.md` 有 gate 表（config→output）但没有 eval 文件名→报告表格→图 的映射；步标签仍 `[1/5]..[5/5]`+`[6/6]`（`run_rl_gate.sh:58/93/109/125/137/149`）不一致（P2）。
5. 旧/新结果空间相邻：旧 `p3_dpo_06b`（已作废）与新 `rl_fix/dpo_06b_gate` 同名方法前缀并存；无 `stage/run_id` 隔离字段，报告必须靠人工标注。

---

## 4. 重点四：报告/图表能否从 artifact 重算

- **表格**：可以（FINAL_RESULTS/P1_P5_summary 与 `FINAL_ALL_RESULTS.json` 一致；`eval_bench` 的 preds 含 `id/ok`，与 `aggregate_stats.py` 兼容 ✅）。但 `aggregate_stats.py` **未入库**（`git status` untracked）→ 预注册要求的 10,000 次 paired bootstrap + MDE（PREREG:51-53）无法在仓库内复算（P0-6）。
- **图表**：**仍不能自动重算**——`scripts/make_figures.py` 数字仍是硬编码（`:81` fig1；`:102-108` fig2；`:133-134` fig3；`:158-161` fig4；`:193` fig5），不读取任何 JSON/不校验；`reports/figures/INDEX.md` 仍不存在（FINAL_PLAN:195 要求）；没有 make_tables。当前图与 JSON 一致是人工同步的结果（上轮抽查 fig2/3/4 一致，本轮未见变化）。
- **v2.2 新图/新表**（gate、full、DAPO LOO、risk–coverage）尚无生成器/索引约定；`results/runs/`、`reports/gate/` 目录均不存在（FINAL_PLAN:189-195 列出的工件清单**全部未落地**，见 P1-8）。

---

## 5. 剩余 P0（sign-off 前必须关闭）

| # | P0 | 证据 | 最小修复（路径） |
|---|---|---|---|
| P0-1 | 冻结数据 manifest 未入库 | `data/manifests/` 不存在；`D1_D2_manifest.json`/`K12_calib_manifest.json`/`RL_SPLIT_MANIFEST.json` 均在 gitignored `data/processed/`；tracked `reports/RL_DATA_SPLIT_MANIFEST.md` 只有 sha16、无 seed/generator/args/full sha/commit；`make_d1_d2.py:60-73`、`make_k12_calib.py:63-73` 写绝对路径/无 hash | 新建 `projects/project2-posttrain/data/manifests/{README.md,RL_SPLIT_MANIFEST.json,D1_D2_manifest.json,K12_manifest.json,B_band_manifest.json,E_business_manifest.json}`（入库，相对路径+full sha256+rows+seed+generator+git_commit+intersections）；生成器改为写此目录；`reports/RL_DATA_SPLIT_MANIFEST.md` 改为指向 JSON 的人读摘要 |
| P0-2 | server/local 一致性不可审计 | FINAL_PLAN:200 "server 上传待完成"；仓库无 server 侧 hash/manifest/上传记录；manifest 若各环境独立生成会因绝对路径不同而不同 | 在 `RL_SPLIT_MANIFEST.json` 加 `server: {path, sha256, uploaded_at, git_commit}`；或把 server 生成的 `RL_SPLIT_MANIFEST.json` 回传到 `data/manifests/` 并与本地逐字节 diff（在报告中记录 diff 结果） |
| P0-3 | gate 输出不可审计 | `versions.json`（run_rl_gate.sh:48-57）缺 git commit/dirty/adapter sha/tokenizer/config sha；`make_gate_summary.py:36-46` 无 pass/fail/NaN/last10/初始值；`train_grpo.py:296` reward_mean 全步；`train_ppo.py:296-314` 无初始值；`run_rl_gate.sh:162` `\|\| true`；输出在 `$OUT` 非 `reports/gate/`（FINAL_PLAN:194） | `versions.json` 增字段并用 `git rev-parse HEAD`+`sha256sum` 生成；`make_gate_summary.py` 输出每判据 `{actual, pass}` + overall；train_record 补：last-10 reward mean、NaN/Inf、PPO initial value/entropy；去掉 `\|\| true`；gate 完成后把 `versions.json`/`gate_summary.json`/`band_stats.json` 回传 `reports/gate/` 并入库 |
| P0-4 | 业务 primary 工件缺失 | PREREG:31 要求"K12_calib 选 τ → E-GSM8K 报 coverage"；仓库无 `E_gsm8k.jsonl`/E-Business manifest（`run_a100_eval.sh` 仅服务器生成 E_gsm8k，无 hash/回传）；`eval_risk_coverage.py:161-172` 无 `--seed`/source filter/逐行输出；`make_k12_calib.py:41-43` E 缺失时静默空集合 | 新增 `scripts/make_e_business.py`（或给 `eval_risk_coverage.py` 加 `--source gsm8k`），生成 `data/manifests/E_business_manifest.json`（规则+rows+sha256）；`eval_risk_coverage.py` 增 `--seed`、输出 `git_commit/eval_sha256/calib_sha256/adapter_sha256/per_row`；`make_k12_calib.py` 无 E 时 `SystemExit` |
| P0-5 | DAPO 配置/协议不一致 | 5 个 DAPO full/LOO 配置 untracked；**HEAD 的 `run_rl_gate.sh` 无 DAPO 段**（仅工作区有）；`PREREGISTRATION_RL_20261202.md:86` 仍写"DS=filtering variant、overlong=truncation proxy，不宣称完整四机制"，`HEAD` 的 configs README 也写"完整四机制尚未实现"，而 FINAL_PLAN:55-63/201、design v2.1（工作区）称"完整四机制已实现" | 提交 5 个 DAPO 配置 + 工作区 `run_rl_gate.sh` 的 DAPO 段；补 `GRPO 同过滤/同 token 控制` 与 `DAPO+KL=0.02` 对照配置；在 PREREGISTRATION 或 addendum 里把 DAPO 状态改成当前实现（保留"待 gate smoke 验证 DS 真实填满/token-level 生效"的边界）；冻结后不得再改 |
| P0-6 | 统计复算脚本未入库 | `scripts/aggregate_stats.py` untracked；PREREG:51-53 要求 10,000 次 bootstrap/MDE；FINAL_PLAN 工件未列它 | 提交 `scripts/aggregate_stats.py`，并新增 `scripts/make_stats_table.py`（批量对 eval JSON 配对，输出 `results/aggregated/stats/*.json` + 报告表）；在 `reports/INDEX.md` 登记 |

> 另：**gate 尚未运行**，P0-1..P0-6 关闭且 gate 产出回传后，需按 §6 复审一次实际数字/判据（本报告只能预审生成器）。

## 6. 剩余 P1

| # | P1 | 证据 | 建议 |
|---|---|---|---|
| P1-1 | run_id/命名/映射 | 无 `results/runs/runs_index.json`；固定 `$OUT` 重跑覆盖；`*_D.json` 实评 D1；无 eval→报告→图 映射表；步标签不一致 | `RUN_ID=<method>_<stage>_s<seed>_<git7>_<ts>`，`OUT=$OUT/$RUN_ID`；输出名 `eval_D1.json`；建立 runs_index + rl_fix README 的 eval/图 映射列 |
| P1-2 | 图表不可自动重算 | `make_figures.py` 硬编码 :81/:102-108/:133-134/:158-161/:193；无 `reports/figures/INDEX.md` | 让脚本读 `results/aggregated/FINAL_ALL_RESULTS.json`/`final_summary.json` 并断言；新增 figures/INDEX；v2.2 新图同规则 |
| P1-3 | B_band 无 manifest/回传 | `data/processed/B_band.jsonl` 本地不存在（server-only）；`build_grpo_band.py` stats 缺 model/adapter/limit/seed/输入输出 sha；gate 的 `band_stats.json` 留 `$OUT` 无回传；`BAND_LIMIT=1000` 未记录 | 回传 `band_stats.json` 并入库 `data/manifests/B_band_manifest.json`（含 kept 行 hash/limit/seed/model/adapter sha） |
| P1-4 | 索引/入口文档过期 | `reports/INDEX.md` 停 11-30（未列 FINAL/PREREG/RL_DATA_SPLIT/RL_FIX）；root README/PROJECT_STRUCTURE 未提 v2.2/K12；`data/README.md`/`DATA_CARD.md` 未登记 D1/D2/K12（DATA_CARD 仅格式 diff）；`reviews/INDEX.md:3` 仍写 54 文件（审查时 root reviews 14 文件 + 两项目 archive 50，且 12-02 新审计未索引） | 在 gate 前更新上述 5 处；reviews/INDEX 按"root + 两项目 archive"口径重算并登记 12-02 审计 |
| P1-5 | K12/D1D2 生成器健壮性 | `make_d1_d2.py:67-68` 绝对路径、无 sha；`make_k12_calib.py:41-43` E 缺失静默通过、`:63-73` 无 sha、未显式记录 A6∩K12=200（本审查实测）；D1/D2 行 `group="D"` 未映射 | 统一相对路径+full sha+commit；K12 缺 E 时 fail；manifest 记录 `A6∩K12=200 (by construction; A6 excluded)` 与 `D1/D2 group=D` 说明 |
| P1-6 | preflight 仍只查存在性 | `run_rl_gate.sh:27-40` 只 `[ -f ]` 检查；无 manifest/hash/commit 校验、无 K12/E 检查、无 dirty 检查 | 新增 `scripts/preflight.py`（读 `data/manifests/` 校验 sha256/交集；检查 `git diff --quiet`；输出 `preflight_report.json`），gate 第一步调用 |
| P1-7 | 未跟踪工作区/静默 dirty | 当前 9 项 untracked（5 DAPO configs、`aggregate_stats.py`、`results/local_metrics.jsonl`、2 份别的审计）；HEAD d0b55f1 与工作区差异 24 项；gate 若现在跑，versions 不记录 dirty | 关闭 P0 后 `git add -A` + commit + tag（如 `rl-v22-gate`）+ 确认 `git status` clean，再跑 gate |
| P1-8 | 计划工件目录均未落地 | `data/manifests/`、`results/runs/`、`reports/gate/`、`reports/figures/INDEX.md` 均不存在（FINAL_PLAN:189-195） | 按 P0-1/P0-3/P1-1/P1-2 建目录并入库；在 `reports/INDEX.md` 登记 |

## 7. sign-off 检查表（全部勾选才可开 gate/签核）

- [ ] P0-1..P0-6 关闭（§5）；
- [ ] `data/manifests/` 入库且包含 full sha256/rows/seed/generator/git_commit/intersections；`reports/RL_DATA_SPLIT_MANIFEST.md` 与 JSON 一致；
- [ ] server 侧 manifest/hash 回传并与本地 diff（P0-2）；
- [ ] `versions.json` 含 git commit/dirty/adapter sha256/tokenizer/config sha；`gate_summary.json` 含逐判据 pass/fail + overall，并回传 `reports/gate/`；
- [ ] `run_rl_gate.sh` 的 DAPO/GRPO/PPO/DPO 步骤、D1 评测、`src/eval_bench.py` 入口均通过 `bash -n` 且在一个 clean commit 上；
- [ ] `pytest tests -q` 通过（本轮 212 passed，以最新提交为准）；
- [ ] `data/manifests/E_business_manifest.json` 与 `eval_risk_coverage.py` 的 seed/hash/逐行输出就绪；
- [ ] `reports/INDEX.md`、root README、PROJECT_STRUCTURE、data README/DATA_CARD、reviews/INDEX 更新到 v2.2 工件；
- [ ] gate 跑完后：`reports/gate/{versions,gate_summary,band_stats}.json` 入库 + 本复审抽验。

## 8. 不建议改动/快照说明

- 已入库的旧结果（`FINAL_ALL_RESULTS.json`、`final_summary.json`、`P1_P5_summary.md`、`a100/`、`reports/figures/`）与项目 1/archive 不动；旧 `p3_*` 命名保留，用 stage/run_id 区分。
- 本报告基于 `HEAD d0b55f1` + 审查时工作区（Lead 正在继续编辑 `run_rl_gate.sh`/`make_gate_summary.py`/DAPO configs/设计草案；auditor/auditor2 正在写 signoff 报告）。**审查后若有提交，结论以提交后状态为准**，建议 gate 前按 §7 复核一遍。
- 只读：未改其他文件、未跑 GPU；`pytest` 使用 `-p no:cacheprovider`，仅本地 CPU。
