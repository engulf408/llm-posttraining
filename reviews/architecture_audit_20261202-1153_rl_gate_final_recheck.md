# 最终工件复审：v2.2 gate 可审计性与 clean tag 前置

- 审查人：项目架构师 / architect（task-43；**只读**：只写本文件，未改代码/配置/数据、未跑 GPU）
- 审查时间：2026-12-02 11:53（Asia/Shanghai）
- 快照：`HEAD = bf3557b`（`docs(rl): align full DAPO, gate, K12 manifests and ledgers`）；工作区 **仍有 9 项未提交**（6 unstaged + 3 untracked，审查期间 Lead 在持续编辑；status 从 14 降到 9）。无新 tag（仅 `pre-arch-reorg`）。
- 上一轮：`reviews/architecture_audit_20261202-1139_rl_artifacts_recheck.md`（有条件通过，P0×6）。
- 本地验证（只读/CPU）：`pytest tests -q -p no:cacheprovider` = **212 passed**；10 个 manifest 条目与本地文件逐项 sha256 复核 **10/10 MATCH**。

## 0. 结论

**有条件通过**（工件主体已达标；但**仍有 4 个 P0 阻塞 clean tag → gate**，关闭后可 tag→gate；gate 跑完后需按 §7 做最后一次产物抽验）。

- **已关闭（上轮 P0）**：`data/manifests/` 已入库（RL_SPLIT/D1_D2/K12/E_business，full sha256/rows/generator/seed/git_commit/intersections）✅；DAPO full/LOO 配置已入库 ✅；gate 脚本含 DAPO 步骤 + `make_gate_summary` + `check_gate`（PASS/FAIL，失败 exit 1）✅；`versions.json` 已有 git_commit/git_dirty/adapter_sha256/pairs_sha256 ✅；`aggregate_stats.py`、`equal_token_ledger.py`、`build_manifests.py`、`make_e_business.py` 已入库 ✅；FROZEN v2.2/current 已晋升、v0.5.3 已归档 ✅；E_gsm8k/E_business 已生成并有 manifest ✅。
- **剩 4 个 P0（详见 §5）**：① 工作区未 clean（含 substantive 的 `eval_bench.py` verify-timeout 修复未提交、archive CRLF 噪声、`local_metrics.jsonl` untracked）**且 link checker MUST 2 处 FAIL**；② gate 决策与冻结预注册仍有缺口（NaN 判据实际是 no-op/缺失、PPO 用 last_reward 而冻结要求 reward mean、DPO margin/acc 非退化未检查）；③ gate 输出闭环不足（`versions.json` 缺 tokenizer/数据 sha（v2.2:113），产物只留服务器 `$OUT`、未回传 `reports/gate/`（v2.2:195），无 run_id/runs_index）；④ manifest 的 `server_block` 无 server sha256/上传时间，且 `build_manifests.py` 不生成 server_block → **server/local 同版无法审计**。

---

## 1. manifests / hash / server block（大部分通过）

### 1.1 已验证（通过）

`data/manifests/` 已入库 5 个文件；本审查按 `RL_SPLIT_MANIFEST.json` 逐项重算本地文件：

| 组 | rows | sha256[:16] | 本地文件校验 |
|---|---:|---|---|
| A | 10,900 | `a077d4352c1eb777` | ✅ |
| B | 5,000 | `6be436d065b8bd6f` | ✅ |
| C | 300 | `4777e3b9e7a48b4d` | ✅ |
| D | 300 | `a3a41871b08b668a` | ✅ |
| D1 | 150 | `8b5c3f273a44eb2d` | ✅ |
| D2 | 150 | `4e8c3ecec2f7e031` | ✅ |
| K12 | 200 | `39a033163d1e6190` | ✅ |
| E | 2,519 | `9dba236603f2eb52` | ✅ |
| E_gsm8k | 1,319 | `16dce7aafc7ad59b` | ✅ |
| E_business | 500 | `b2ffd801b505e998` | ✅ |

- 字段齐全：`path`（相对）、`rows`、**full sha256**、`generator`、`seed`（D1/D2/K12/E_business=42；A–E 的 seed 记 null，build_splits 实际 seed=42 未回填）、`git_commit`（d0b55f1，= 生成时 HEAD），`pair_intersections` 全表（含 E_gsm8k/E_business，E&E_business=500 符合子集关系）。
- D1_D2/K12/E_business 三个专用 manifest 也含 `git_commit`+files+intersections ✅。
- E_business 由 `make_e_business.py` 从 E-GSM8K 固定 500（seed 42）生成 ✅；E_gsm8k 为 E 的 `source=gsm8k_test` 过滤（1319）✅。

### 1.2 仍不通过（P0-4 / P1）

1. **`server_block` 不可审计（P0-4）**：`RL_SPLIT_MANIFEST.json` 的 server_block 仅为
   `{"path": "/workspace/project2-posttrain/data/processed", "note": "server generated D1/D2/K12; hashes checked separately"}`——**没有 server 侧 sha256、上传时间、git_commit、与本地逐项 diff 结果**；D1_D2/K12/E_business 专用 manifest 无 server_block。因此 task 要求的"server/local 一致"仍无法从仓库证明。
2. **manifest 不能由脚本复现（P1）**：`build_manifests.py` 只写 `{git_commit, files, pair_intersections}`（`:59-71`），**不写 server_block**；已入库的 RL_SPLIT 含 server_block → 重跑脚本会删除 server_block；且 `git_commit` 每次都取当前 HEAD（重跑必然产生 diff）。脚本无 `--check` 模式（不能校验"仓库 manifest 与当前数据/HEAD 一致"）。
3. **命名与 v2.2 §11 不一致（P1）**：v2.2:190 要求 `data/manifests/{splits_manifest_v2,D1_D2_manifest,B_band_manifest,K12_manifest,E_business_manifest}.json`；实际是 `RL_SPLIT_MANIFEST.json`（无 `splits_manifest_v2.json`），且 **`B_band_manifest.json` 不存在**（README 写"待 gate 重建后补"，但 `run_rl_gate.sh` 不生成它）。
4. **A–E 的 seed 字段为 null（P2）**：可由 `build_splits.py --seed 42` 回填，提升可审计性。

## 2. gate 入口/输出/versions/gate_summary（部分通过）

### 2.1 已修复并复核

- `run_rl_gate.sh`：D1/D2/DAPO config 进 preflight（`:32-41`）；A2/DPO/GRPO/PPO/DAPO 评测全用 `D1.jsonl`（`:103/125/137/149/161`，仅命名仍 `*_D.json`）；DAPO gate 段（`:154-164`）；`make_gate_summary` + `check_gate` 串联（`:167-168`，**失败即 `fail`，已无 `|| true`**）；DAPO gate 配置/LOO/full 配置均已入库；`bash -n` 通过（本轮复核）；`pytest` 212 passed。
- `versions.json`（`:49-62`）已含：date、**git_commit**、git_dirty（行数）、model、sft_adapter、**adapter_sha256**、pairs、**pairs_sha256**、data_root、gate_configs。

### 2.2 仍缺（P0-2 / P0-3）

1. **`versions.json` 仍不满足 v2.2:113**：缺 **tokenizer 版本/路径**、缺 D1/D2/B/B_band/E_business 的 **数据 sha256**、缺 gate config 文件 sha、缺 band_stats sha；`git rev-parse` 在服务器无 `.git` 时会得到 `unknown`、`git status --porcelain | wc -l` 得到 0（**假 clean**）——应以 `GIT_COMMIT`/`GIT_DIRTY` 环境变量或预先写入 commit 文件为准（P0/P1）。
2. **`check_gate.py`（committed）与冻结预注册仍有缺口**（P0-2）：
   - **NaN 判据基本无效**：`dpo:no_nan`（`:53`）与 `dapo:no_nan`（`:85`）读 `nan_detected`，但 **train_dpo/train_ppo 的 final record 无该字段，train_grpo final record 也无**（`nan_detected` 只在 `train_grpo.py:275` 的 per-step log 里），默认 `False` → 永远 pass；GRPO/PPO 完全没有 NaN 检查。而 PREREG:63-65 / v2.2:105-109 要求"无 NaN"。
   - **PPO reward 口径不符**：check_gate 用 `last_reward`（`:65`），冻结要求 `reward mean>0.10`；record 只有 last_reward，无 mean。
   - **DPO 判据不全**：只查 `best_path`、`best_dev_acc ≥ sft−2pp`、`no_nan`；PREREG 还要求"margin/acc 非退化"，未检查。
   - **DAPO 判据相对完整**：reward>0.10、zero_var_all<0.35、eos、clipfrac、batch_filled≥0.9、token_level、overlong_shaping、kl=0（grpo_loss 在 kl_coef=0 时 kl 恒 0，该检查成立）——但 overlong"带 EOS 也生效"（v2.2:115）无字段/日志验证。
3. **gate 产物闭环未定义（P0-3）**：v2.2:195 要求 `reports/gate/gate_summary.json`（:191 `results/runs/runs_index.json`、:196 `reports/figures/INDEX.md`）；当前只有服务器 `$OUT/{versions,gate_summary,gate_decision,band_stats}.json`，**仓库无 `reports/gate/`、`results/runs/`、`figures/INDEX.md`，无回传/入库脚本**；`equal_token_ledger.py` 已入库但**没有任何 runner 调用**（PREREG:111 要求 ledger）；eval 文件名仍 `a2_sft_D.json/dpo_best_D.json/...` 实际评 D1（串台风险）；无 `run_id`（`$OUT` 固定，2 seed 会覆盖）。

## 3. DAPO config 覆盖（覆盖 gate/full/LOO，但控制组/runner 不足）

- 已入库 9 个 rl_fix 配置：`dpo/grpo/ppo/dapo_06b_gate` + `dapo_06b_full` + `dapo_06b_loo_no_{ds,clip_high,token_level,overlong}` ✅（gate/full/LOO 四臂齐全）。
- 仍缺（P1）：
  1. v2.2:138 要求 **DS 控制同过滤/同 token**，v2.2 §7 矩阵含 `GRPO + 同过滤/同 token 控制`——**无对应配置**；
  2. v2.2:63 的 `DAPO+KL=0.02` 稳定性对照——**无配置**；
  3. **full/LOO 无 runner**（只有 gate 脚本）；`equal_token_ledger.py` 未接入；
  4. 1.7B Tier-2 与 full 2-seed 的 run_id/输出目录约定未实现（见 §2.2-3）。

## 4. clean tag 前置（当前被阻塞）

`git status`（审查时）**9 项未提交**：

| 状态 | 文件 | 说明 |
|---|---|---|
| M | `src/eval_bench.py` | **+36 行 verify SIGALRM 超时保护**——gate 评测需要（防 verifier 病理输出卡死）；**必须提交**，否则 clean tag 的 gate 仍是无超时旧版 |
| M | `docs/archive/design/…v0.5.3.md` | 内容 diff 为空（CRLF/stat 噪声）；`git checkout`/normalize 即可 |
| M | `data/DATA_CARD.md` | 表格格式化 churn（**未补 D1/D2/K12/E_business 登记**，P1） |
| M | `configs/local/debug_a1.yaml` | 路径改相对（合理，可提交） |
| M | `scripts/download_data.py`、`src/train_sft.py` | 仅删空行（可提交/回退） |
| ?? | `results/local_metrics.jsonl` | 未忽略的本地调试指标；应移入 `results/local/` 或加 ignore（P0-1 的 clean 部分） |
| ?? | `reviews/audit_20261202-1155_rl_gate_signoff.md`、`reviews/external_review_20261202-1150_v22_final_signoff.md` | auditor/auditor2 正在写的 sign-off 报告；tag 前需一并提交或由 Lead 决定 |

> 结论：**当前不能 clean tag**；需 commit 上述全部（或回退噪声）+ 忽略 local_metrics，再 `git tag rl-v22-gate`。**tag 之后**再跑 gate（FROZEN 头部状态行：sign-off 前不跑正式 gate；sign-off 完成后 gate 用 tag 版本）。
> 另：**当前 `python docs/architecture/check_links.py` = FAIL**（MUST 2 处：`docs/00_index.md:62` 仍指 `docs/design/current/…v0.5.3.md`（已移 archive）；`docs/design/FROZEN.md:71` 写 `reports/FINAL_RESULTS_20261130.md` 相对路径，应为 `projects/project2-posttrain/reports/…`）→ tag 前必须修复（TEAM「提交前检查 link checker 通过」）。

## 5. 剩余 P0（clean tag → gate 前必须关闭）

| # | P0 | 证据 | 最小修复 |
|---|---|---|---|
| P0-1 | 工作区未 clean（含 gate 相关 substantive 改动未提交）+ link checker FAIL | `git status` 9 项；`eval_bench.py` SIGALRM 未提交；`local_metrics.jsonl` untracked；archive CRLF M；`check_links.py` MUST 2 处 FAIL（`docs/00_index.md:62` 旧 v0.5.3 路径、`docs/design/FROZEN.md:71` FINAL_RESULTS 相对路径） | commit 有用改动（eval_bench/debug_a1/blank-line）、回退噪声（archive/DATA_CARD 或补内容）、ignore/move local_metrics、修 00_index/FROZEN 两处链接、提交两份 sign-off 报告；确认 `git status --short` 为空 + link checker PASS 后 `git tag rl-v22-gate` |
| P0-2 | gate 决策与冻结预注册不一致 / NaN 无法判定 | check_gate:53/85 的 `nan_detected` 在 final records 不存在（train_grpo.py 仅 per-step）；GRPO/PPO 无 NaN 检查；PPO 用 last_reward（:65）而 PREREG:65 要求 reward mean；DPO margin/acc 未检查 | 在 train_grpo/ppo/dpo final record 写 `nan_detected`（任一 log/nan）并让 check_gate 检查四方法；PPO 记录 reward_mean 或改 check_gate/PREREG 二选一并冻结；补 DPO margin/acc 非退化；补 DAPO overlong-EOS 证据字段 |
| P0-3 | gate 输出闭环不足 | `versions.json` 缺 tokenizer/数据 sha/config sha（v2.2:113）；产物只在服务器 `$OUT`；`reports/gate/`、`results/runs/`、`figures/INDEX.md` 不存在（v2.2:191/195/196）；无 `run_id` | versions 增 tokenizer/`data_sha256{}`/`configs_sha256{}`/`band_stats_sha`；引入 `RUN_ID`+输出目录；gate 后回传 `reports/gate/{versions,gate_summary,gate_decision,band_stats}.json` 并入库；建 `results/runs/runs_index.json` 表 |
| P0-4 | server block 无 hash，server/local 一致性不可审计 | `data/manifests/RL_SPLIT_MANIFEST.json` `server_block` 仅 path+note；`build_manifests.py` 不生成 server_block | 在 server 侧 `sha256sum` D1/D2/K12/E_gsm8k/E_business/E 后回填 `server_block{sha256{}, uploaded_at, git_commit}`；或 gate preflight 计算并在 versions.json 记录，再与 manifest 对比；`build_manifests.py` 支持 `--server-block`/`--check` |

## 6. 剩余 P1（gate 后、报告/图表/复现前关闭）

1. **产物路径/命名与 v2.2 §11 对齐**：`splits_manifest_v2.json`（或把 v2.2 改为 `RL_SPLIT_MANIFEST.json`）、`B_band_manifest.json`（gate 产出后由脚本生成）、`reports/gate/gate_summary.json`、`results/runs/runs_index.json`、`reports/figures/INDEX.md`、`equal_token_ledger` 接入 runner。
2. **eval 文件命名**：`a2_sft_D.json`/`dpo_best_D.json`/`grpo_D.json`/`ppo_D.json`/`dapo_D.json` 实际是 D1 → 改 `*_D1.json`（gate_summary/check_gate 同步改键），避免"D"混淆。
3. **DAPO 控制组**：`GRPO + 同过滤/同 token`、`DAPO+KL=0.02` 配置与 full/LOO runner（v2.2:63/138）。
4. **图表可重算**：`make_figures.py` 仍硬编码（:81/:102-108/:133-134/:158-161/:193），`reports/figures/INDEX.md` 不存在 → 改为读 `results/aggregated/*.json` + 断言，补 fig→artifact 索引；新增 v2.2 gate/full/LOO/risk-coverage 图表生成。
5. **索引/入口文档**：`reports/INDEX.md`（无 v2.2/gate/manifests/E_business）、root README/PROJECT_STRUCTURE（无 v2.2/K12）、`reviews/INDEX.md`（仍 54 文件口径；审查时 root reviews 17 文件，含本报告后 18，12-02 新审计未索引）、`data/README.md`/`DATA_CARD.md`（未登记 D1/D2/K12/E_gsm8k/E_business）需更新。
6. **FROZEN/current 内容矛盾**：FROZEN 写 v2.2 已晋升 current，但 `docs/design/current/项目2.0_v2.2_完整实验方案_20261202.md:3` 仍写"方案定稿草案，待 sign-off 后晋升 current" → 需按 FROZEN §4 出 addendum/新版本修正状态行（不能原地改 current）。
7. **B_band manifest 缺失**：README 说待 gate 补；需在 `build_grpo_band.py`/gate 末尾写 `data/manifests/B_band_manifest.json`（含 model/adapter/limit/seed/kept-hash/输入输出 sha）。
8. **本地测试/脚本**：`bash -n` 通过；`pytest 212 passed`；tag 前再跑一遍并记录。

## 7. sign-off / tag→gate 检查表（全勾后执行）

- [ ] §5 P0-1..P0-4 全部关闭；
- [ ] `git status --short` 为空（无 M/??；`local_metrics` 已 ignore/move）；
- [ ] `python docs/architecture/check_links.py` **PASS**（当前 MUST 2 处 FAIL：00_index:62、FROZEN:71）；
- [ ] `git tag rl-v22-gate`（或类似）指向含 eval_bench timeout + check_gate 修正 + DAPO 配置 + manifests 的 commit；
- [ ] tag 内容含：`data/manifests/*`（含 server_block sha）、`run_rl_gate.sh`（DAPO+gate_decision）、`check_gate.py`、`make_gate_summary.py`、`configs/server/tuning/rl_fix/*`、`FROZEN.md`+`current/v2.2`、PREREG；
- [ ] **先完成 sign-off（auditor/auditor2/architect 三方结论）→ 再在 tag 上跑 gate**（FROZEN 头部状态行/§3 第 5 条）；
- [ ] gate 跑后回传 `reports/gate/{versions,gate_summary,gate_decision,band_stats}.json` + `results/runs/runs_index.json`，本复审按 §5/P0-2/P0-3 抽验一次；
- [ ] 图表/报告基于 `results/aggregated` 重算（figures/INDEX 建立）。

## 8. 不建议动 / 说明

- 已入库的旧结果/图表/项目 1/archive 不动；旧 `p3_*` 命名保留，用 stage/run_id 区分。
- 本报告只读；审查期间工作区被 Lead 持续编辑（status 14→9），**以 §0/§4 快照为准**；若提交后关键文件再变，建议 tag 前按 §7 快速复核。
- gate 未运行：本复审只审"生成器/工件契约"，不审实际 gate 数字；gate 后需补充产物抽验报告。
