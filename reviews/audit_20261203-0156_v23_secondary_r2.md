# 项目 2 RL 方案 v2.3 二次复评（round 2，auditor3 / task-61）

- 评审人：**auditor3**（独立二次复评；只读；**未跑 GPU、未训练、未启动 gate/full**）
- 时间：2026-12-03 01:56（Asia/Shanghai）
- 快照：`HEAD = ae72432`（`fix(rl): v2.3 coverage/eval/equal-token/secondary fixes`，2026-12-03 01:50）；`HEAD~1 = 25bd57d`（`fix(rl): close v2.3 P0-F eval/aggregate/gate guards`）；tag 仍 `rl-v22-gate = 89dbd88`（**HEAD 已领先 tag 4 个提交，v2.3 无 tag**）；worktree 仅 2 个 untracked（`reports/RL_FORMULAS_OBSIDIAN.md`、`reports/RL_METHOD_COMPARISON_OBSIDIAN.md`），tracked 无改动。
- 范围：diff `12dba2c..ae72432` 全部 14 个文件；重点核 lead 列出的 10 项修复：E_subsets+manifest、SFT 基线、aggregate 平铺、ledger run 发现、PPO token、coverage paired 10k CI/MDE、E-once、BC preflight、gate PASS guard、DPO best；并复核上轮剩余 P0/P1。
- 方法：静态审阅 + **仅 CPU** 联动复现（`%TEMP%` 构造 runner 真实布局运行脚本，不写项目目录）+ 本地数据 sha/交集复算 + `bash -n` 全部 runner + 59 个 py `ast.parse` + `check_links.py`。**未跑 pytest**（本机可用 Python 无 torch）；服务器 `/workspace` 不可达。
- 注意：本报告只评 ae72432 快照；他人在同一工作区的后续修改需重跑本清单。

---

## 0. 结论（直接回答）

> **本轮二次确认：不通过。当前仍不允许进入正式 gate / full。**
> 但本轮修复质量明显提升：**10 项指定修复中 8 项核验通过、2 项部分通过**；上轮 P0-F **仍未整体关闭**（F1 部分 / F2 部分 / F3 未闭 / F4 部分）。

| 维度 | 评分 | 理由 |
|---|---|---|
| 合理性 | **4.0/5** | PREREG §10 已把 RQ↔primary 映射、业务评测集、RQ3 收窄写清；PPO 步数对齐 2000 rollout 合理。 |
| 完整性 | **2.5/5** | 8/10 修复过；但 aggregate 有双计 bug、primary pooled CI 仍无、FROZEN/current/VERSIONS/tag 未动。 |
| 创新性 | **2.5/5** | 不变（DAPO-style + LOO + no-gold risk–coverage，工程/应用贡献）。 |
| 可行性 | **3.0/5** | gate 侧已接近可执行；full 侧卡在统计/预算/评测 wiring，但均为零 GPU 可修。 |
| **综合** | **3.0/5** | **不通过（P0 未清零）**；距离“可 gate”只差 P0-1 + 安全确认（零 GPU）；距离“可 full”还差 P0-2 + P1 组。 |

**原因归纳：**
1. **P0-1（上轮 P0-F3，未动）**：FROZEN/current 仍只认 v2.2；VERSIONS_MANIFEST 仍全 null；v2.3 无 tag、HEAD 领先 tag 4 提交；collector run_id 不合 v2.3 schema；gate versions 缺 tokenizer sha/base revision/SFT commit/tag；worktree 2 untracked。→ **gate 与 full 都阻断**（按 FROZEN §3.4/§4 与 v2.3 §8）。
2. **P0-2（上轮 P0-F2，部分）**：v2.3 §6:123 自身的验收线“**aggregate_stats 支持 pass@1/pass@8/coverage/多 seed CI**”仍未达到——`aggregate_stats.py` 未改且无任何 runner 调用；`aggregate_v23.py` 只做简单 mean，且 **CPU 复现发现 pass@8 文件里的 pass@1 被重复计入 pass@1**（见 §5），也无“题级 pooled”与多 seed 维度；DAPO vs GRPO 的 pooled paired 95% CI 无脚本产出（PREREG §10.1:133 要求）。→ **full 结论不可按预注册计算**。
3. **P0-3（条件 P0，安全）**：v2.3 §7:129 要求轮换服务器密码；仓库侧已清（无凭据入库、`.gitignore` 覆盖），但**轮换无法从仓库验证**，需 Lead 书面确认；未确认前 gate/full 不放行。
4. **P0-F4 预算**：列为 P1-1（gate 后按实测重算并写死 cut 后 total；按 v2.3 表上限线性外推：PPO 500 步 +3.5h、E 评测 arms 7→8（SFT 双 seed）与 pass@8/PPL 扩容，未砍上限约 **115–126h**；现有砍序最大节省 8–13h，砍后仍约 **102–118h**，**未证明 ≤100**；需先定义 E 评测实际覆盖 arms 再重算）。

---

## 1. 上轮 P0-F 关闭情况总表

| P0-F | 上轮要求 | 本轮状态 | 依据 |
|---|---|---|---|
| **F1** E/pass@8/PPL/LOO 评测链 | E 四 benchmark、pass@8 主方法+BC+LOO、PPL、只评一次、E subsets | **部分**：E_subsets/manifest 新增 ✅、SFT 基线 ✅、E-once ✅、DPO best ✅；**pass@8 默认仍被静默跳过**、**LOO pass@8 仍缺**、**E_subsets 未接入 runner/preflight** | `run_rl_eval.sh:15,51-56`、`run_rl_loo.sh:30`、v2.3:121 |
| **F2** equal-token/aggregate 接入 | ledger 汇总 online+offline+dropped；aggregate 支持 pass@1/pass@8/coverage/多 seed CI | **部分**：ledger run 发现 ✅、PPO token ✅、coverage paired 10k ✅；**DPO/BC 离线 token 仍为空**、**aggregate_stats 未扩展**、**aggregate_v23 双计 bug + 无 pooled/多 seed** | `equal_token_ledger.py:37,47,65-75`、`run_rl_full.sh:64`、`aggregate_stats.py:15-38`、v2.3:122-123 |
| **F3** plan/PREREG/VERSIONS/collector 闭环 | v2.3 进权威、VERSIONS 填实、run_id schema、clean tag | **未关闭**：本轮 diff **不含** FROZEN/current/VERSIONS/collector/gate 脚本；FROZEN 仍 v2.2 唯一权威、VERSIONS 全 null、tag 落后 4 提交、worktree 非 clean | `FROZEN.md:36,42-46`、`VERSIONS_MANIFEST.json:2,8-9,13,18,20,24,34-36`、`collect_gate_artifacts.py:35`、v2.3:107 |
| **F4** full BC+控制臂 / 预算 | BC+两控制进 full；预算 cut 后 ≤100 | **部分**：BC preflight ✅、gate PASS guard ✅、DPO best ✅；**预算表未重算**（PPO 500、E 评测 arms 扩到 8 含 SFT 双 seed） | `run_rl_full.sh:28-31`、`ppo_06b_full.yaml:8`、v2.3:74-93,196 |

---

## 2. 本轮 10 项指定修复逐项核验

| # | 修复项 | 结论 | 核验证据（文件:行） |
|---|---|---|---|
| 1 | E_subsets + manifest | ✅ 通过（有 2 个 P1） | `make_e_subsets.py` 新增；`data/manifests/E_subsets_manifest.json` 提交；**本地复算**：source_sha 与 E.jsonl 一致，三子集 rows=500/500/200、重生成 sha 与 manifest 全一致；本地 `data/processed/E_math500|E_gsmsymbolic|E_livemathbench.jsonl` 已存在。P1：未接入 runner/preflight（全仓仅 `make_e_subsets.py` 自引用）；manifest 为本地序列化 sha，服务器 E.jsonl 字节可能不同，需服务器重生成并回填。 |
| 2 | SFT 基线 | ✅ 通过（P2：重复 seed） | `run_rl_eval.sh:29` METHODS 含 `sft`；`:35` adapter=`SFT_ADAPTER`（默认 a2）。P2：`:33-34` SFT 也跑 2 seeds → 同一 A2 模型 E/pass@8/PPL 各评两次。 |
| 3 | aggregate 平铺 | ⚠️ 部分通过 | `aggregate_v23.py:33` 改 `rglob("*.json")`，CPU 复现 8 个 method 全部出现 ✅；**但** `:45-46` 把 `*_pass8.json` 里的 pass@1 再次计入 → 实测 `n=12`（应为 8）、mean 0.2333（应为 0.2）；无 pooled 题级平均、无 seed 维度、coverage 不接 abstention 目录。→ 属 P0-2 证据。 |
| 4 | ledger run 发现 | ⚠️ 部分通过 | `equal_token_ledger.py:47-48` 改为枚举含 `train_record.json` 的目录；CPU 复现实测发现 7 个 full run，`ppo/grpo/grpo_kl0/grpo_ds_control/dapo` 均有 online token ✅；**但** `bc/dpo` 仍 `missing token accounting`、`offline_generation={}`：`run_rl_full.sh:64` 未传 `--tokenizer`，且 DPO/BC train_record 无 token 字段；note 文案（`:78`）已过期。→ P1-4（P0-F2 的“DPO/BC 离线生成”未闭）。 |
| 5 | PPO token | ✅ 通过（设计层） | `ppo_06b_full.yaml:8` max_steps 250→**500**；4×500 = 8×250 = **2000 rollout/seed**，与 GRPO/DAPO 对齐；v2.3:191-197 写明“近似等 token、报告 actual”。⚠️ 预算未更新（P1-1）。 |
| 6 | coverage paired 10k CI/MDE | ✅ 通过 | `compare_coverage.py` 新增（题级 id 配对、10k bootstrap、MDE=0.02、CI/verdict，`:31-63`）；`eval_risk_coverage.py:175,227-228` 加 `--dump-rows`；`run_rl_abstention.sh:29,34-35` 接线 DAPO vs SFT（primary）/GRPO vs SFT（secondary），与 PREREG §10.1 一致；**CPU 合成数据实测**：a=0%、b=100% → mean_diff=1.0、ci95=[1.0,1.0]、verdict 正确。P1：`|| true` 吞失败；只 s42；未输出 wrong-accept/feasibility。 |
| 7 | E-once | ✅ 通过 | `run_rl_eval.sh:25-26` marker 检查（已评过 exit 1）；`:66` 全 arms 完成后写 marker。P2：SFT 双 seed 使同一模型评两次。 |
| 8 | BC preflight | ✅ 通过（P1：未登记 sha） | `run_rl_full.sh:28-31`：`bc_06b.jsonl` 缺失时用 `build_bc_data.py` 从 `dpo_pairs_06b.jsonl` 构建；且仅在 gate PASS 之后执行（`:5-7`）。P1：构建产物未写 sha/rows 进 manifest/VERSIONS。 |
| 9 | gate PASS guard | ✅ 通过 | `run_rl_full.sh:5-7`、`run_rl_eval.sh:5-7`、`run_rl_loo.sh:4-6`、`run_rl_abstention.sh:4-6` 均 `[ -f gate_decision ]` + `grep -q '"gate_decision": "PASS"'`；**CPU 验证**：与 `check_gate.py` 的 `json.dumps(indent=2)` 输出匹配（PASS 匹配、FAIL 不匹配），路径与 `run_rl_gate.sh:182` 输出一致。 |
| 10 | DPO best | ✅ 通过 | `run_rl_eval.sh:39-40`：`dpo` 且存在 `best/` 时 `adapter="$adapter/best"`；gate 侧仍用 best（`run_rl_gate.sh:133-134`）。 |

---

## 3. 剩余 P0（阻断 gate/full；逐条：证据 → 影响 → 期望）

### P0-1（上轮 P0-F3）权威 / 版本 / 冻结流程未闭环

证据：

- `docs/design/FROZEN.md:36` 仍写“RL 阶段以 **v2.2** 为准…v2.2 为唯一权威”；`:4` 仍写“gate-entry 审批正在落定”（实际 89dbd88 已记录批准）；`:42-46` 要求设计变更按 §4 新版本+审计+更新 FROZEN。
- `docs/design/current/` 仍只有 v2.2 等 4 份文件，**无 v2.3**；v2.3 仍是 `reports/` 下 addendum（`EXPERIMENT_PLAN_V2_3_REVISION.md:3` status 仍 “revise only”）。
- `reports/VERSIONS_MANIFEST.json` 本轮未改：`status=pending_gate`（`:2`）、base revision/sha（`:8-9`）、tokenizer sha（`:13`）、adapter sha（`:18`）、pairs sha（`:24`）、git commit/tag（`:34-36`）全 null；`sft_commit="2b05593"`（`:20`）仍存疑（疑为 RL 修复提交而非 A2 SFT 训练提交）。
- tag `rl-v22-gate = 89dbd88`；HEAD `ae72432` **领先 4 个提交且无 tag**；worktree 2 个 untracked。
- `collect_gate_artifacts.py:35` run_id 仍是 `gate_<ts>`，不符合 v2.3 §6:107 的 `<method>_<stage>_s<seed>_<git7>_<timestamp>`；`:10` 只拷 4 个文件，不拷 `B_band_manifest.json`。
- `run_rl_gate.sh:49-68` 的 `versions.json` 缺 base revision/sha、tokenizer sha、SFT commit/tag（只给 tokenizer 路径 `:55` 与 config_sha256 `:64`）。

影响：按 FROZEN 语义，在未登记 v2.3 的情况下跑 gate/full 属“未授权变更”；gate 工件（versions/run_id/索引）也不满足 v2.3 §6 自身要求。**gate 与 full 均阻断。**

期望（零 GPU，约 1–2h）：① 按 FROZEN §4 新建 `docs/design/current/项目2.0_v2.3_*`（或 FROZEN 明确 addendum 为唯一执行依据），更新 FROZEN 状态/changelog/INDEX，记录 PREREG §10 与 equal-token §11；② clean commit + `v2.3` tag，处理 2 个 untracked；③ VERSIONS 填可填项、核实 sft_commit；④ collector run_id 按 schema、补 B_band_manifest 与 full/LOO/abstention 索引；⑤ gate versions.json 补 tokenizer sha/base revision/SFT commit/tag。

### P0-2（上轮 P0-F2）primary 聚合/统计未达 v2.3 自身验收线

证据：

- v2.3 §6:123 明文要求“**aggregate_stats 支持 pass@1/pass@8/coverage/多 seed CI**”；`aggregate_stats.py` 本轮**未改动**（mtime 2026-12-02，sha 与上轮相同 `80c6752bf6d89c49`），只支持两个 eval JSON 的 pass@1 配对（`:15-20,35-38`），且**没有任何 runner 调用它**（全仓 grep 仅 docstring 示例）。
- `aggregate_v23.py:33` 平铺解析已修 ✅，但：
  - `:45-46` 把 `*_pass8.json` 的 pass@1 重复计入 → **CPU 复现**：4 bench×2 seed 应为 n=8，实际 n=12、mean 0.2333（应为 0.2）；
  - 只做文件级 mean（`:57`），**无“E 四 benchmark 题级平均” pooled 计算**（不读 preds）；
  - **无 seed 维度**（42/43 混在一起），无 seed mean/range、无多 seed CI；
  - coverage 只能从 `eval.coverage` 读（`:52-53`），abstention 结果在另一目录，aggregate 收不到（业务主指标已由 compare_coverage 覆盖，但 v2.3:123 的 aggregate 要求仍不满足）。
- PREREG §10.1:133 要求 primary = DAPO vs GRPO 的 E pass@1、**题级 paired bootstrap 95% CI**；当前无脚本把 4 个 benchmark 的 preds 合并做 pooled 配对 CI（aggregate_stats 只接受两个单文件）。

影响：**full 的预注册 primary 结论无法按协议计算**；若用 aggregate_v23 的 mean 当 primary 点估计，会因 pass@8 双计/benchmark 等权而口径错误。**full 阻断。**

期望（零 GPU）：① 修 `aggregate_v23`：排除 `*_pass8.json` 的 pass@1 或按文件名白名单只取 4 benchmark；按 seed 分组；② 新增/扩展 pooled primary：合并 E 四 benchmark 的 `preds[].id/ok`（2519 题）做 DAPO vs GRPO 题级 paired bootstrap（10k，MDE 1.5pp）；③ 多 seed：per-seed 结果 + mean/range + CI 规则写入 PREREG；④ 让 `aggregate_stats` 至少支持 pooled 输入或由新脚本取代并在 §6 注记；⑤ 或在 PREREG §10.1 预注册“per-benchmark CI + 宏平均”为可计算 estimand（二选一，gate 前冻结）。

### P0-3（条件 P0，安全）服务器密码轮换需 Lead 书面确认

- 仓库侧：`_venv_check.py` 已删除且从未入库、`.gitignore:40-46` 覆盖、tracked 无明文凭据（已核）✅。
- 但 v2.3 §7:129 要求“**必须轮换服务器密码**”，仓库无法验证。若未轮换，gate/full 访问服务器的前提不成立。期望：Lead 书面确认轮换完成（不必写具体凭据），否则 gate/full 不放行。

---

## 4. 剩余 P1（不单独作为 gate 阻断，但 full 前/报告前必须）

1. **预算 cap 未复核（上轮 P0-F4 残留）**：v2.3 §5:74-93 仍 77–106h（未含 PPO 250→500 增项），§11:196 只说“额外时间计入预算，超出 cap 按砍序”；按各项上限线性外推：PPO 500 约 +3.5h（P5 实测 0.42min/step），E 评测 arms 7→8 且 SFT 双 seed（10→16 model-eval，约 ×1.6），pass@8 与 PPL 同步扩容 → 未砍上限约 **115–126h**；砍序最大节省 8–13h → 砍后仍约 **102–118h，未证明 ≤100**（若把 E 评测限定为主方法+SFT 单次可压到 ~101–114h，仍可能超）。且 `docs/design/current/v2.2:155-156` 预算算术错误（实际上界 98 写成 94）仍在权威文档。期望：先定义 full E 评测实际覆盖 arms/seed，gate 后按实测 step time 重算并写死 cut 后 total；若砍序不足，按 PREREG §7 停止或扩砍序。
2. **E 评测链残留（上轮 P0-F1 部分）**：`pass@8` 仍只在 `EVAL_BACKEND=vllm` 且 `VLLM_PY` 可执行时运行（`run_rl_eval.sh:15,51`），默认 hf **静默跳过**；`run_rl_loo.sh` 仍无 LOO pass@8（v2.3:121 要求覆盖 LOO）；`make_e_subsets.py` 未接入任何 runner/preflight（`run_rl_eval.sh:44-48` 直接用 `$DATA/${b}.jsonl`，不校验 manifest/sha）。
3. **equal-token 残留（上轮 P0-F2 部分）**：DPO/BC 离线 token 未计（`run_rl_full.sh:64` 未传 `--tokenizer`；`equal_token_ledger.py:65-75` 因此 `offline_generation={}`）；DS control 仍无显式 `generated_tokens_target`（`grpo_06b_ds_control.yaml` 无 token 预算）；`run_rl_full.sh:64` 用 `|| true` 静默吞错；ledger note 文案过期。
4. **PREREG 内部冲突**：§6:94 仍写“技术主结论：**某一方法 vs SFT** 的 pass@1 差值≥MDE 且 CI 不含 0，才写‘优于’”，与 §10.1:133 的 primary=DAPO vs GRPO 冲突；需标注 §6 被 §10.1 取代或重写，避免报告口径歧义。
5. **compare_coverage 健壮性**：`run_rl_abstention.sh:34-35` 两处 `|| true` 吞失败；未输出/传递 `threshold_feasible` 与 eval wrong-accept（预注册要求报告）；只用 s42（主线 2 seed，业务 primary 单 seed 需在报告标明 exploratory）。
6. **collector/版本细节**：`collect_gate_artifacts.py:10` 不拷 `B_band_manifest.json`；full/LOO/abstention 结果不写 `runs_index`；gate FAIL 时 `run_rl_gate.sh:182-183` 先 fail 后 collector → FAIL 证据不入 `reports/gate/`。期望把 collect 提前或 fail 分支也 collect。
7. **E_subsets manifest 细节**：`E_subsets_manifest.json` 的 source 是反斜杠路径且无结尾换行；未登记进 VERSIONS/§6 工件清单；提交的是**本地** sha，服务器 E.jsonl 字节若不同需重生成并回填（建议 gate/full 前在服务器跑 `make_e_subsets.py` 并将服务器 manifest 入 versions）。
8. **SFT 双 seed 重复**：`run_rl_eval.sh:33-34` 对 sft 也循环 42/43 → 同一 A2 模型 E/pass@8/PPL 各评两次，浪费预算且与“E 只评一次”精神不符；期望 sft 只评一次。
9. **聚合完整性校验缺失**：`aggregate_v23.py` 不校验每个 method 是否恰好 4 benchmark×2 seed；缺失/多余文件静默改变 mean。期望加 expected-set 断言。
10. **D2 空置**：D2 仍只在 `run_rl_gate.sh:36` preflight 出现（且注释误写“abstention 校准”，实际 K12 才是）；v2.2 写 D2 通用对照，但无任何评测。期望写明“仅保留、不参与决策”或补 dev 对照。
11. **DS/overlong 实现边界**：`train_grpo.py:162` 的 DS 有效性用 **shaped reward** 判 `0<sum<G`，与 overlong shaping 耦合（LOO −overlong 会同时改变 DS 过滤）；PREREG:97 要求边界随结果报告，建议在 v2.3 §11 或报告模板写清。
12. **测试与文档**：新增 `compare_coverage.py`/`aggregate_v23.py`/`make_e_subsets.py` 无单测；`reports/INDEX.md`、`v2.2 §12`、`reports/EXPERIMENT_PLAN_FINAL_20261202.md:3` 状态过期；2 个 untracked Obsidian 文档未处理。

---

## 5. CPU 复现/验证证据（不写项目目录、不跑 GPU）

1) **E_subsets/manifest 可复算**：以 `E.jsonl` 按 source 过滤重生成三子集 → rows=500/500/200，sha 与 `E_subsets_manifest.json` **全部一致**；`source_sha256` 与 E.jsonl sha 一致；本地 `data/processed/E_math500|E_gsmsymbolic|E_livemathbench.jsonl` 已存在。
2) **aggregate 平铺解析 + 双计 bug**：构造 `run_rl_eval.sh` 真实布局（8 method×2 seed×4 bench + 2 pass8 + ppl）→ 8 个 method 均出现 ✅；但 `pass@1.n=12`（4 bench×2 seed=8 + pass8×2 seed=4）、`mean=0.2333`（应为 0.2）→ pass@8 的 pass@1 被重复计入。
3) **ledger run 发现**：构造 `rl_full/<method>_06b_full_s42/train_record.json` 7 目录 → 发现 7 个 run，`ppo/grpo/kl0/ds_control/dapo` 有 token，`bc/dpo` 为 null、`offline_generation={}`。
4) **compare_coverage**：合成 a=0%/b=100% 两 eval JSON（含 `eval.rows`/`chosen_threshold`）→ `mean_diff=1.0`、`ci95=[1.0,1.0]`、verdict=“b coverage 更高”，逻辑正确。
5) **gate guard**：用 `check_gate.py` 同格式 `json.dumps(indent=2)` 样本验证 `grep -q '"gate_decision": "PASS"'` → PASS 匹配、FAIL 不匹配，路径与 `run_rl_gate.sh:182` 输出一致。
6) **静态检查**：59 个 py `ast.parse` 全过；5 个 runner `bash -n` 全 rc=0；`check_links.py` = **PASS**（MUST 0 失败）。
7) 快照 sha（`sha256[:16]`）：FROZEN `595ebb947c936186`、v2.2 current `f9ca306d1d8caa9e`、PREREG `591c8f7127e2d41c`、V2.3 `1831dabe5f4ea311`、VERSIONS `07de96a6be7c8a14`、E_subsets_manifest `ed3de4676b34ec1c`、RL_SPLIT_MANIFEST `d012158696c6778e`、aggregate_v23 `4975919370404ea6`、aggregate_stats `80c6752bf6d89c49`、compare_coverage `62a759b4b538ae7c`、make_e_subsets `f9871c9f7811b639`、equal_token_ledger `0833b3094a74f156`、eval_risk_coverage `6ec6377494c75c76`、run_rl_eval `0fa4f4de13a7fbae`、run_rl_full `0b0ba165a40e49f8`、run_rl_loo `091c590001e4c678`、run_rl_abstention `14b7ee17500978ba`、run_rl_gate `ed871d5a0f0a4380`、collect_gate_artifacts `1062c46c2717772a`、ppo_06b_full `456c12199403c151`。

---

## 6. 是否允许正式 gate / full

**当前：均不允许。**

- **gate 最小闭环（零 GPU，建议先做）**：P0-1（FROZEN/current 登记 v2.3 + clean commit/tag + VERSIONS 可填项 + collector run_id/B_band_manifest + gate versions 字段）+ P0-3（密码轮换书面确认）+ P1-4（PREREG §6/§10.1 冲突一行修正）。这些完成后 gate 自身的判据/数据/工件链（上轮已核：check_gate、B_band、gate collector 调用）没有新增阻断项，可再提交一次 gate 确认。
- **full 追加条件**：P0-2（pooled primary + 多 seed CI + aggregate 双计/口径修正）+ P1-1（预算 cut 后 total ≤100）+ P1-2（pass@8 默认强制 + LOO pass@8 + E_subsets 接入）+ P1-3（DPO/BC 离线 token、DS control token target）+ P1-5/6（compare_coverage 失败传播、collector 细节）+ P1-8（SFT 单次评测）。
- 判定：**本轮二次确认不通过 → 维持零实验**（用户要求二次确认一致性通过前不得跑实验；当前 gate 自动启动已停，符合）。

---

## 7. 限制与不可验证项

1. 只读快照评审（HEAD ae72432；sha 见 §5）；未运行 GPU/训练/gate/full。
2. **未运行 pytest**：本机可用 Python（3.13 运行时）无 torch，`tests/` 无法执行；新脚本（compare_coverage/aggregate_v23/make_e_subsets）也没有对应单测。
3. 服务器状态不可验证：E subset 文件、`bc_06b.jsonl`、`dpo_pairs_06b.jsonl`、E/E.jsonl 服务器字节 sha 均只能按仓库脚本/配置推断；P1-2/P1-7 需服务器侧生成+回传 manifest 才算关闭。
4. `reports/gate/`、`results/runs/` 当前不存在属预期（gate 后生成），但 collector schema/内容要求已在 P0-1 提出。
5. 本报告只新增本文件，不修改任何项目代码/配置/数据。
