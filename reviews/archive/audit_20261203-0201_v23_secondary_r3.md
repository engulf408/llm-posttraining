# 项目 2 RL 方案 v2.3 二次复评（round 3，auditor3 / task-62）

- 评审人：**auditor3**（独立二次复评；只读；**未跑 GPU、未训练、未启动 gate/full**）
- 时间：2026-12-03 02:01（Asia/Shanghai）
- 快照：`HEAD = 8890f2f`（`fix(rl): v2.3 secondary round3 fixes`，2026-12-03 01:59）；`HEAD~1 = 77b22c6`（round2 fixes）；**worktree clean（0 untracked/0 modified）**；tag 仍 `rl-v22-gate = 89dbd88`（**HEAD 领先 tag 6 个提交，v2.3 无 tag**）。
- 范围：diff `ae72432..8890f2f`（10 文件）；逐项核 lead 列出的 8 项修复：aggregate 去重、pooled primary CI、ledger DPO/BC tokenizer、E_subsets 接线、SFT 单次、LOO optional pass@8、collector 闭环、PREREG 冲突说明；并复核上轮剩余 P0/P1。
- 方法：静态审阅 + **仅 CPU** 联动复现（`%TEMP%` 构造 runner 真实布局运行脚本，不写项目目录）+ `bash -n` 5 个 runner + 60 个 py `ast.parse` + `check_links.py`。**未跑 pytest**（本机可用 Python 无 torch）；服务器 `/workspace` 不可达。
- 只评 8890f2f 快照；他人在同一工作区的后续修改需重跑本清单。

---

## 0. 结论（直接回答）

> **本轮二次确认：不通过。当前仍不允许进入正式 gate / full。**
> 8 项指定修复中：**4 项核验通过、2 项部分通过、2 项在仓库快照中未找到对应改动**（SFT 单次、LOO optional pass@8）。

| 维度 | 评分 | 理由 |
|---|---|---|
| 合理性 | **4.0/5** | PREREG §9.5 冲突说明清晰；aggregate 去重、E_subsets 接线、ledger tokenizer 落地正确；PPO 500 步对齐 rollout 数合理。 |
| 完整性 | **3.0/5** | 本轮修复大部分过；但 primary 对照接错线、SFT 双种子与 LOO pass@8 两项声称修复不存在、FROZEN/current/VERSIONS/tag 仍未动。 |
| 创新性 | **2.5/5** | 不变（DAPO-style + LOO + no-gold risk–coverage，工程/应用贡献）。 |
| 可行性 | **3.0/5** | gate 侧只差冻结/版本/安全流程（零 GPU）；full 侧差 primary 接线 + 预算 + 少量评测 wiring。 |
| **综合** | **3.0/5** | **不通过（P0 未清零）**；距离“可 gate”只差 P0-1 + 安全确认；距离“可 full”还差 P0-2 与 P1 组。 |

**原因归纳：**

1. **P0-1（上轮 P0-F3，仍未动）**：FROZEN/current 仍只认 v2.2、VERSIONS_MANIFEST 仍全 null、v2.3 无 tag（HEAD 领先 tag 6 提交）、collector run_id 仍不合 v2.3 schema、gate `versions.json` 仍缺 tokenizer sha/base revision/SFT commit/tag。**gate 与 full 均阻断**（FROZEN §3.4/§4、v2.3 §6/§8）。本轮唯一进展：worktree 已 clean（2 个 Obsidian 文档已入库）✅。
2. **P0-2（上轮 P0-F2，部分）**：`aggregate_primary.py` 已实现 pooled 配对 bootstrap（10k、MDE 1.5pp，CPU 实测可用），**但 runner 接线到了错误的对照**：`run_rl_eval.sh:75-78` 跑的是 `sft_s42 vs dapo_s42`、`sft_s42 vs grpo_s42`，而 PREREG §9.5/§10.1 的技术 primary 是 **DAPO vs GRPO**（secondary 里的 DAPO vs PPO 也未接）；且只用 s42、未做 2 seed mean/range。→ **full 的预注册 primary 仍不会被产出**。
3. **P0-3（条件 P0，安全）**：v2.3 §7:129 的服务器密码轮换仍无书面确认；仓库侧已清（无凭据入库、`.gitignore` 覆盖），但无法从仓库验证。
4. **两项声称修复在仓库中不存在**：① `run_rl_eval.sh:39-40` 仍对 sft 循环 2 个 seed（同一 A2 模型评两次），未做“SFT 单次”；② `run_rl_loo.sh` 自 round2 起未改动（sha `091c590001e4c678`），仍只有 pass@1、无 optional pass@8。若这两项在别处/未提交，请回传具体 commit。

---

## 1. 本轮 8 项指定修复逐项核验

| # | 修复项 | 结论 | 核验证据（文件:行） |
|---|---|---|---|
| 1 | aggregate 去重 | ✅ **通过** | `aggregate_v23.py:37-38` 把文件分为 pass1（无 `_pass8`）/pass8 两路，`:43-52` 只从 pass1 文件计 pass@1/coverage，`:53-56` 只从 pass8 文件计 pass@8。**CPU 复现**：8 method×2 seed×4 bench + pass8 + ppl 布局 → `dapo.pass@1={n:8, mean:0.2}`（修复前 n=12/0.2333）、`dapo.pass@8={8:{n:4,mean:0.5}}`。 |
| 2 | pooled primary CI | ⚠️ **部分** | 脚本 `aggregate_primary.py` 新增：4 benchmark 逐题 id 配对、per-bench mean、macro pooled（`:44-45`）、10k bootstrap CI（`:47-57`）、MDE 0.015/verdict（`:60-62`）；**CPU 实测**可用（合成 grpo vs dapo：pooled=−0.4、ci95=[−0.479,−0.324]、verdict 正确）。**但** `run_rl_eval.sh:75-78` 传入的对照是 `sft_s42 vs dapo_s42` 与 `sft_s42 vs grpo_s42`，**不是 primary DAPO vs GRPO**；且只用 s42（s43 未用）、无 2 seed mean/range；两处 `|| true` 静默；estiman 为 **benchmark 等权 macro**，与 PREREG §2:27“E 四 benchmark **题级平均**”的字面（题级 pooled）需对齐定义。 |
| 3 | ledger DPO/BC tokenizer | ✅ **通过**（P1 口径说明） | `run_rl_full.sh:65` 已传 `--tokenizer "$MODEL" --pairs … --bc-data …`；`equal_token_ledger.py:65-75` 的 offline 分支在 tokenizer 存在时即可输出 DPO pairs/BC tokens。P1：离线口径为 chosen+rejected **文本 token**，不是 A2 对 B 每 prompt 采样 k=8 的真实生成成本；note 文案（`:78`）仍过期；DS control 仍无 token target。 |
| 4 | E_subsets 接线 | ✅ **通过**（P1 校验细节） | `run_rl_eval.sh:25-30`：`E_math500/E_gsmsymbolic/E_livemathbench` 任一缺失即调用 `make_e_subsets.py`（`--data $DATA/E.jsonl --out-dir $DATA --manifest data/manifests/E_subsets_manifest.json`）。P1：只查存在性，不校验 rows/sha 与 manifest；服务器运行会覆写已提交 manifest，且 E_subsets sha 未写入 gate/VERSIONS 工件。 |
| 5 | SFT 单次 | ❌ **未找到实现** | `run_rl_eval.sh:39-40` 仍是 `for method in $METHODS; do for seed in $SEEDS; do`；`:41-42` sft 分支不依赖 seed（同一 adapter），即 SFT 仍被评 2 次（4 benchmark + pass@8 + PPL 均 ×2）。 |
| 6 | LOO optional pass@8 | ❌ **未找到实现** | `run_rl_loo.sh` 自 round2 起未改（本轮 diff 不含该文件）；`:30-31` 只有 `E_gsm8k E_math500` 的 **pass@1** 评测，无 pass@8、无 optional 开关。v2.3 §6:121 的“pass@8 覆盖 … + LOO”仍未满足。 |
| 7 | collector 闭环 | ⚠️ **部分** | `collect_gate_artifacts.py:18,28-30` 新增 `--band-manifest` 并拷 `B_band_manifest.json`（**CPU 实测**复制成功）；`run_rl_gate.sh:182` 在 `check_gate` 前先 collect（改善 FAIL 留证方向）；**但**：① `:39` run_id 仍是 `gate_s42_<ts>`，不符合 v2.3 §6:107 `<method>_<stage>_s<seed>_<git7>_<timestamp>`；② gate FAIL 时 `check_gate || fail`（`:183`）直接退出，`:184` 的 post-collect 不执行 → **gate_decision.json 仍不会进 reports/gate/**；③ PASS 时两次 collect 会往 runs_index **追加两条 entry**（同一次 gate 重复记录，且同秒时 run_id 可能相同）；④ full/LOO/abstention 仍不入 index。 |
| 8 | PREREG 冲突说明 | ✅ **通过** | `PREREGISTRATION_RL_20261202.md:129-134` 新增 §9.5：明确“§9.5 与 §10 优先于 §2/§6 旧对比描述；技术 primary=DAPO vs GRPO；业务 primary=DAPO vs SFT（E_business=500）；method vs SFT 仅 secondary/context”。与 §10.1 `:140-144` 一致。 |

---

## 2. 剩余 P0（阻断 gate/full；逐条：证据 → 影响 → 期望）

### P0-1（上轮 P0-F3）权威 / 版本 / 冻结流程仍未闭环

证据：

- `docs/design/FROZEN.md:36` 仍写“RL 阶段以 **v2.2** 为准…v2.2 为唯一权威”；`:4` 仍写“gate-entry 审批正在落定”（实际 gate-entry 已于 89dbd88 记录批准）；`docs/design/current/` 仍 4 份文件、**无 v2.3**。
- `reports/VERSIONS_MANIFEST.json` 本轮未动（sha `07de96a6be7c8a14`）：base revision/sha、tokenizer sha、adapter sha、pairs sha、git commit/tag 全 null；`sft_commit="2b05593"` 仍存疑。
- tag `rl-v22-gate=89dbd88`，HEAD `8890f2f` 领先 **6 个提交**且无 tag。
- `collect_gate_artifacts.py:39` run_id `gate_s42_<ts>` 仍不合 v2.3 §6:107 schema。
- `run_rl_gate.sh:49-67` 的 `versions.json` 仍缺 tokenizer sha、base revision/sha、SFT config/commit/tag（只有 tokenizer 路径 `:55` 与 config_sha256 `:64`）。
- ✅ 本轮 worktree 已 clean（`git status --porcelain` 空），Obsidian 文档已入库。

影响：按 FROZEN 语义在未登记 v2.3 时跑 gate/full 属未授权变更；gate 工件（versions/run_id/索引）仍不满足 v2.3 §6 自身要求。**gate 与 full 均阻断。**

期望（零 GPU，约 1–2h）：① FROZEN §4 登记 v2.3（新建 `docs/design/current/项目2.0_v2.3_*` 或明确 addendum 为唯一执行依据，更新 FROZEN 状态/changelog/INDEX）；② clean commit + `v2.3` tag；③ VERSIONS 填可填项、核实 sft_commit；④ collector run_id 按 schema、FAIL 分支也 collect、PASS 只 collect 一次、补 full/LOO/abstention 索引；⑤ gate `versions.json` 补 tokenizer sha/base revision/SFT commit/tag，并把 E_subsets_manifest/B_band_manifest 的 sha 记入 versions。

### P0-2（上轮 P0-F2）primary 统计已实现但接线到错误对照 / 缺 seed 汇总

证据：

- PREREG `:129-134`（§9.5）与 `:140`（§10.1）：技术 primary = **DAPO vs GRPO**；secondary = DAPO vs PPO、GRPO vs SFT、DPO vs SFT。
- `aggregate_primary.py:14-62` 能力正确（CPU 合成数据验证通过），但 `run_rl_eval.sh:75-78` 实际调用：
  - `--a-prefix "sft_s42" --b-prefix "dapo_s42"`（= DAPO vs SFT，未在预注册 secondary 列表）
  - `--a-prefix "sft_s42" --b-prefix "grpo_s42"`（= GRPO vs SFT，secondary ✓）
  - **缺 primary `grpo_s42 → dapo_s42`**，也缺 secondary `ppo_s42 → dapo_s42`、`sft_s42 → dpo_s42`。
- 只用 `s42`；`run_rl_eval` 实际产出 s42+s43 两套结果（`SEEDS="42 43"`），但 aggregate_primary 未用 s43；PREREG §3:50 要求 2 seed 起步并报告 mean/seed 范围，当前无 seed 汇总脚本。
- estimand 定义：`aggregate_primary.py:1` 写 “average of benchmark pass@1”（benchmark 等权 macro）；PREREG §2:27 写 “pass@1（greedy，E 四 benchmark **题级平均**）”。若“题级平均”指 2519 题 pooled，当前脚本是按 4 个 benchmark 等权（macro），结果会不同，需二选一并冻结。
- 两处 `|| true`：aggregate_primary 失败被吞；而 `:79` 仍写 E_EVAL_DONE → **primary 缺失但 E 已标记完成，无法重跑**。

影响：**full 的预注册 primary 仍不会被自动产出**；即使人工补跑，也必须先修前缀/seed/estiman 定义。**full 阻断。**

期望（零 GPU）：① runner 改为 primary `grpo_s42 → dapo_s42`，并补 secondary（dapo vs ppo、dpo vs sft），或把 aggregate_primary 参数做成可配置表；② 加 seed 汇总（s42/s43 mean、seed range；或 per-seed 报告 + 说明），并写进 PREREG；③ 明确 estimand（pooled-by-item 加权 vs benchmark 等权 macro），改脚本或 PREREG §2:27 措辞；④ 去掉 `|| true`（至少 primary 失败不写 E_EVAL_DONE）。

### P0-3（条件 P0，安全）服务器密码轮换未书面确认

- 仓库侧：`_venv_check.py` 删除且从未入库、`.gitignore:40-46` 覆盖、tracked 无明文凭据 ✅。
- v2.3 §7:129 要求“必须轮换服务器密码”，仓库无法验证。若未轮换，gate/full 访问服务器前提不成立。期望：Lead 书面确认（不写具体凭据）。

---

## 3. 剩余 P1（不单独作为 gate 阻断，但 full 前/报告前必须）

1. **SFT 单次未落地**：`run_rl_eval.sh:39-40` sft 仍 2 seed 重复评（E/pass@8/PPL），与 E-once 精神/预算冲突；期望 sft 只评一次（或明确 baseline 用 s42 单次）。
2. **LOO optional pass@8 未落地**：`run_rl_loo.sh:30-31` 仍只有 pass@1；v2.3 §6:121 要求 pass@8 覆盖 LOO；期望加 optional flag（如 `LOO_PASS8=1`）。
3. **pass@8 默认仍跳过**：`run_rl_eval.sh:15,57-59` 默认 `EVAL_BACKEND=hf` 只打印 WARN（改进自静默），但不产出 pass@8；期望默认 vllm 或缺失即 fail-fast。
4. **collector 细节**：FAIL 决策不入 reports/gate；PASS 双 entry/同秒同 run_id；run_id 不合 schema；full/LOO/abstention 不入 index；gate `versions.json` 字段缺失（详见 P0-1）。
5. **E_subsets 校验**：`run_rl_eval.sh:25-30` 只查存在性，不校验 manifest 的 rows/sha；服务器重写 manifest 后需回填/入 versions；E_subsets sha 未进 gate versions。
6. **aggregate_primary 健壮性**：`|| true` 吞错 + 失败仍写 E marker（P0-2 已列）；单 seed（P0-2）；macro/题级定义（P0-2）；不输出每 benchmark n/CI 明细（可加）。
7. **equal-token 口径**：offline 计的是 `chosen+rejected` 文本 token（`equal_token_ledger.py:65-75`），不是 A2 采样 k=8 的生成成本（`sample_pairs.py:85-87`）；note 文案过期；DS control 仍无 `generated_tokens_target`；`run_rl_full.sh:65` 仍 `|| true`。
8. **预算 cap 未复核（上轮 P0-F4 残留，未动）**：v2.3 §5:74-93 仍 77–106h；PPO 500（+~3.5h）、SFT 仍双 seed + 8 arms E 评测（10→16 model-eval）+ pass@8/PPL 扩容 → 未砍上限约 **115–126h**；砍序最大 8–13h → 砍后约 **102–118h，未证明 ≤100**；v2.2:155-156 预算算术错误（98 写成 94）仍在权威文档。
9. **compare_coverage 细节**：`run_rl_abstention.sh:34-35` 仍 `|| true`；只 s42、无 feasibility/wrong-accept 输出；业务 primary 单 seed 需在报告标 exploratory。
10. **aggregate_v23 完整性**：不校验每个 method 是否恰好 4 benchmark×2 seed；缺失/多余文件静默改变 mean；coverage 仍不接 abstention 目录（业务主指标走 compare_coverage，可接受但需在 §6 说明）。
11. **VERSIONS/文档**：`sft_commit=2b05593` 存疑；`status=pending_gate`；`reports/INDEX.md`、`v2.2 §12`、`reports/EXPERIMENT_PLAN_FINAL_20261202.md:3` 状态过期；v2.3 §5/§6 未反映 PPO 500/新脚本/新文件。
12. **D2 空置**：仍只在 `run_rl_gate.sh:36` preflight 出现（注释误写“abstention 校准”，K12 才是）；无任何评测。
13. **DS/overlong 边界**：`train_grpo.py:162` DS 有效性用 shaped reward 判 `0<sum<G`，与 overlong 耦合；PREREG:97 要求边界随结果报告（建议写入 v2.3/报告模板）。
14. **测试**：`aggregate_primary.py`/`compare_coverage.py`/`aggregate_v23.py`/`make_e_subsets.py` 无单测；本机无 torch 无法跑 pytest。

---

## 4. CPU/静态验证证据（不写项目目录、不跑 GPU）

1) **aggregate 去重**：构造 `run_rl_eval.sh` 真实布局（8 method×2 seed×4 bench + 2 pass8 + ppl）→ `dapo.pass@1={n:8,mean:0.2}`、`dapo.pass@8={8:{n:4,mean:0.5}}`——去重生效（修复前 n=12/mean=0.2333）。
2) **aggregate_primary**：合成 4 benchmark（n=100/50/40/20，a 全对、b 60% 对）→ `pooled_mean_diff=-0.4`、`ci95=[-0.47875,-0.32375]`、`significant_at_mde=true`、verdict=“a 优于 b”；脚本能力正确，问题在 runner 接线（`sft_s42` vs `dapo_s42`/`grpo_s42`）。
3) **collector**：临时目录造 4 个 gate 工件 + band manifest → 成功复制 5 个文件（含 `B_band_manifest.json`）；runs_index 写入 `run_id="gate_s42_20261203-020058"`（非 v2.3 schema）。
4) **静态检查**：60 个 py `ast.parse` 全过；5 个 runner `bash -n` 全 rc=0；`check_links.py` = **PASS**（MUST 0 失败）；`git status --porcelain` 空（clean）。
5) 快照 sha（`sha256[:16]`）：aggregate_primary `005d1113c72c5115`、aggregate_v23 `65c7b1c5c25328d5`、collect_gate_artifacts `729eaf312165a70f`、run_rl_eval `f6c9aca35cf2c061`、run_rl_full `5728cce19423f913`、run_rl_gate `c16a9f6ea955d060`、run_rl_loo `091c590001e4c678`（未变）、equal_token_ledger `0833b3094a74f156`（未变）、PREREG `45ec1bda44d20297`、VERSIONS_MANIFEST `07de96a6be7c8a14`（未变）、FROZEN `595ebb947c936186`（未变）。

---

## 5. 是否允许正式 gate / full

**当前：均不允许。**

- **gate 最小闭环（零 GPU，约 1–2h）**：P0-1（FROZEN/current 登记 v2.3 + clean commit/tag + VERSIONS 可填项 + collector run_id/FAIL 留证/去重 + gate versions 字段）+ P0-3（密码轮换书面确认）。gate 判据/数据/check_gate/B_band 链上轮已核无新增阻断项；关闭后 gate 可再提交确认。
- **full 追加条件**：P0-2（primary 接线改为 DAPO vs GRPO + 2 seed 汇总 + estimand 口径 + 去 `|| true`）→ P1-1/2（SFT 单次、LOO optional pass@8）→ P1-4/5（collector/E_subsets 校验）→ P1-8（预算 cut 后 total ≤100）→ P1-7（equal-token 口径）等。
- 判定：**本轮二次确认不通过 → 维持零实验**（用户要求二次确认前不得跑实验；当前 gate 自动启动已停，符合）。

---

## 6. 限制与不可验证项

1. 只读快照评审（HEAD 8890f2f；sha 见 §4）；未运行 GPU/训练/gate/full。
2. **未运行 pytest**：本机可用 Python 无 torch；新脚本无单测，故 aggregate_primary/collector 只做合成数据行为验证，tokenizer 路径（ledger offline）只做静态审阅。
3. 服务器状态不可验证：E subsets、BC/DPO pairs、服务器 E.jsonl 字节 sha 等需服务器侧生成并回传 manifest 才能最终关闭 P1-5。
4. `reports/gate/`、`results/runs/` 当前不存在属预期（gate 后生成）。
5. 本报告只新增本文件，不修改任何项目代码/配置/数据。
