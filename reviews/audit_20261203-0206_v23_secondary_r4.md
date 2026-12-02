# 项目 2 RL 方案 v2.3 二次复评（round 4，auditor3 / task-63）

- 评审人：**auditor3**（独立二次复评；只读；**未跑 GPU、未训练、未启动 gate/full**）
- 时间：2026-12-03 02:06（Asia/Shanghai）
- 快照：`HEAD = fbed8bd`（`fix(rl): v2.3 secondary round4 fixes`，2026-12-03 02:03）；**worktree clean**；tag 仍 `rl-v22-gate = 89dbd88`（**HEAD 领先 tag 7 个提交，v2.3 无 tag**）。
- 范围：diff `8890f2f..fbed8bd`（8 文件）；逐项核 lead 列出的 6 项修复：primary DAPO vs GRPO + 2 seed mean/range、SFT 单次、LOO optional pass@8、collector run_id/FAIL 证据、VERSIONS known sha、预算砍后表；并复核剩余 P0/P1。
- 方法：静态审阅 + **仅 CPU** 联动复现（`%TEMP%` 构造布局运行脚本，不写项目目录）+ `bash -n` 5 个 runner + 61 个 py `ast.parse` + `check_links.py`。**未跑 pytest**（本机可用 Python 无 torch）；服务器 `/workspace` 不可达。
- 只评 fbed8bd 快照；他人在同一工作区的后续修改需重跑本清单。

---

## 0. 结论（直接回答）

> **技术/统计侧：本轮 P0 已清零（有条件通过）。**
> **放行判定：当前仍不放行 gate/full**——剩余 P0 全部是零 GPU 的流程/版本/安全项（P0-1、P0-3）；关闭这两项后可开 gate，full 再按 P1 清单在 gate 后完成。
> 6 项指定修复：**4 项通过、2 项部分通过**（collector run_id 仍不合 schema；VERSIONS 仍有 provenance/时效缺口）。

| 维度 | 评分 | 理由 |
|---|---|---|
| 合理性 | **4.0/5** | primary 对照/2 seed、SFT 单次、LOO pass@8、预算砍后表都已落地；统计侧预注册主对照可计算。 |
| 完整性 | **3.5/5** | 技术工件基本闭环；扣分在 VERSIONS/collector 细节、FROZEN/tag 未动、pass@8 默认、预算 cut 未实现。 |
| 创新性 | **2.5/5** | 不变（DAPO-style + LOO + no-gold risk–coverage，工程/应用贡献）。 |
| 可行性 | **4.0/5** | gate 只差 5 项零 GPU 流程（~1h）；full 的剩余 P1 可在 gate 运行期间并行处理。 |
| **综合** | **3.5/5** | **技术侧有条件通过；放行条件未满足前仍零实验。** |

---

## 1. 本轮 6 项指定修复逐项核验

| # | 修复项 | 结论 | 核验证据（文件:行） |
|---|---|---|---|
| 1 | primary DAPO vs GRPO + 2 seed mean/range | ✅ **通过**（P1：方向约定） | `run_rl_eval.sh:78-81` 按 seed 调 `aggregate_primary.py --a-prefix dapo_s${seed} --b-prefix grpo_s${seed}`；`:86` 调新增 `aggregate_primary_seeds.py` 汇总 `primary_dapo_vs_grpo_2seed.json`。**CPU 实测**：两个 seed JSON → `n_seeds=2, mean/min/max` 正确（`aggregate_primary_seeds.py:22-31`）。P1：a=dapo、b=grpo → 输出为 **GRPO−DAPO**（CPU 复现：DAPO 更优时 `pooled_mean_diff=-0.15`、verdict="a 优于 b"）；文件名 `primary_dapo_vs_grpo_*` 与数值方向相反，报告/图表须明确 `Δ=GRPO−DAPO` 或交换 a/b。 |
| 2 | SFT 单次 | ✅ **通过** | `run_rl_eval.sh:41-43`：`sft` 且 `seed != 42` 时 `continue`，同一 A2 只评一次（4 benchmark + pass@8 + PPL 不再 ×2）。 |
| 3 | LOO optional pass@8 | ✅ **通过**（P2：静默降级） | `run_rl_loo.sh:34-39`：`LOO_PASS8=1` 且 `VLLM_PY` 可执行时，对 4 臂 × GSM8K/MATH-500 跑 pass@8。P2：vLLM 不可执行时静默跳过（无 WARN）。 |
| 4 | collector run_id / FAIL 证据 | ⚠️ **部分** | FAIL：`run_rl_gate.sh:182-185` 改为 `if ! check_gate; then collect || true; fail; fi` → gate FAIL 时 `gate_decision.json` 现在会进 `reports/gate/` ✅；PASS：`:186` 只 collect 一次（不再双 entry）✅。**但** `collect_gate_artifacts.py:40-43` run_id 仅 `gate_s42_<git7>_<ts>`，仍缺 `<method>_<stage>`（v2.3 §6:107 schema）→ P1；且 `:41` `git rev-parse` 无 fallback（**CPU 实测**：非 git cwd 下 collector 直接 `CalledProcessError` 退出，PASS 路径 `|| fail` 会使 gate 在 PASS 后中断）→ P1。 |
| 5 | VERSIONS known sha | ⚠️ **部分** | `VERSIONS_MANIFEST.json` 已填 base sha、tokenizer 4 文件 sha、adapter 2 文件 sha ✅（JSON 可解析）。**但** `base_model.revision="local-D:/models/Qwen3-0.6B-Base"`（本地路径冒充 revision，与 `path=/workspace/...` 不一致，sha 目标未注明）；`git.commit="8890f2f"` 落后 HEAD `fbed8bd`；`tag=null`；`dpo_pairs.sha256=null`；`status=pending_gate`；gate `run_rl_gate.sh:49-67` 的 `versions.json` 仍未写 tokenizer sha/base revision/SFT commit/tag，且 collector 不回填 VERSIONS → P0-1 残留。 |
| 6 | 预算砍后表 | ✅ **通过**（P1：cut 未在 runner 实现） | `EXPERIMENT_PLAN_V2_3_REVISION.md:200-216` 新增 §12：未砍 86–114h → 砍后 **69–91h ≤100**（CPU 复算分项和一致）。P1：① 砍后假设“E 控制臂只评 GSM8K/MATH、LOO 4→2 臂、LOO 评测 GSM8K only、abstention 300→200”在 runner 里均未实现（`run_rl_eval` 仍 8 arms×4 bench；`run_rl_loo` 仍 4 臂；abstention 用 `E_business=500` 与 PREREG §10.2 冻结冲突）→ 执行前需加开关/写清；② 分项（E 18–24、pass@8 6–9）与 runner 实际 15 model-evals 的口径需实测校准。 |

---

## 2. 剩余 P0（阻断放行；全部零 GPU）

### P0-1（上轮 P0-F3）权威 / 版本 / 冻结流程未闭环

证据：

- `docs/design/FROZEN.md:36` 仍写“RL 阶段以 **v2.2** 为准…v2.2 为唯一权威”；`:4` 仍写“gate-entry 审批正在落定”（实际已于 89dbd88 记录批准）；`docs/design/current/` 仍 4 份文件、**无 v2.3**。
- tag `rl-v22-gate=89dbd88`；HEAD `fbed8bd` 领先 **7 个提交**、无 v2.3 tag。
- `VERSIONS_MANIFEST.json`：`git.commit=8890f2f`（过期）、`tag=null`、base `revision` 为本地路径、sha 目标未注明、`dpo_pairs.sha256=null`、`status=pending_gate`。
- `collect_gate_artifacts.py:40-43` run_id 缺 `<method>_<stage>`；`:41` git 依赖无 fallback；full/LOO/abstention 结果仍不入 `runs_index`。
- `run_rl_gate.sh:49-67` 的 gate `versions.json` 仍缺 tokenizer sha/base revision/sha/SFT commit/tag。
- ✅ 本轮 worktree 仍 clean。

影响：按 FROZEN 语义，在未登记 v2.3 时跑 gate/full 属未授权变更；gate 工件仍不满足 v2.3 §6 自身要求。**gate 与 full 阻断。**

期望（零 GPU，约 1h）：① FROZEN §4 登记 v2.3（`docs/design/current` 新文件或明确 addendum 为唯一执行依据，更新 FROZEN/INDEX）；② clean commit + `v2.3` tag；③ VERSIONS 由 collector 在 gate 时从 `versions.json` 回填并记录 base revision/tokenizer sha/adapter sha/pairs sha/SFT commit/tag（核实 `sft_commit=2b05593`）；④ collector run_id 按 schema、git fallback、full/LOO/abstention 索引。

### P0-2（条件 P0，安全）服务器密码轮换未书面确认

- 仓库侧：`_venv_check.py` 已删且从未入库、`.gitignore:40-46` 覆盖、tracked 无明文凭据 ✅。
- v2.3 §7:129 要求“必须轮换服务器密码”，仓库无法验证；未确认前 gate/full 不放行。期望：Lead 书面确认（不写具体凭据）。

> 技术/统计侧原 P0（primary 聚合/CI、equal-token 账本、E 评测链、full 矩阵）本轮已核验关闭或降级为 P1（见 §3）。

---

## 3. 剩余 P1（不阻断 gate；full 前/报告前必须）

1. **primary 方向约定**：`run_rl_eval.sh:79-80` a=dapo,b=grpo → 输出 Δ=GRPO−DAPO（CPU 复现 DAPO 更优时 −0.15）；文件名为 `primary_dapo_vs_grpo_*`。建议交换 a/b（或加 `direction` 字段/在 PREREG 写明符号），避免报告符号误读。
2. **PREREG 估计量/seed 规则未冻结**：`aggregate_primary_seeds.py` 自述 estimand 为 “benchmark equal-weight macro”，但 `PREREG:27` 仍写“E 四 benchmark 题级平均”（pooled 与 macro 不同），且 §10.1 未写 2 seed 聚合规则（mean/min/max）。建议 PREREG 加 1–2 行冻结（macro/4 bench 等权、per-seed mean/min/max、Δ 方向）。
3. **pass@8 默认仍跳过**：`run_rl_eval.sh:15,60-62` 默认 `EVAL_BACKEND=hf` 仅 WARN；v2.3:121 要求 pass@8 覆盖主方法+BC+LOO。建议默认 vllm 或缺失即 fail。
4. **预算 cut 未实现/与 PREREG 冲突**：E 控制臂只评 GSM8K/MATH、LOO 4→2、LOO 评测 GSM8K-only 在 runner 中无开关；abstention 砍 300→200 与 PREREG §10.2 冻结 `E_business=500` 冲突。建议加 runner 开关（`EVAL_ARMS`/`LOO_ARMS`）或改用不冲突的砍法，并在 gate 后按实测重算。
5. **collector 健壮性**：`git rev-parse` 无 fallback（非 git/无 git 环境会崩，PASS 路径会中断 gate）；run_id 缺 method/stage；gate FAIL 证据已修 ✅。
6. **E_subsets 校验**：`run_rl_eval.sh:25-30` 只查存在性，不校验 rows/sha 与 manifest；服务器运行覆写 manifest 后需回填/入 versions。
7. **aggregate_primary 失败重跑陷阱**：`:78-86` 无 `|| true`（好），但若 aggregate 失败发生在 E 评测之后、`:87` marker 之前，重跑会**重新评 E**（E 只评一次协议被破坏）。建议 marker 与聚合解耦（E marker 先写，聚合可重跑）。
8. **equal-token 口径**：offline 计 `chosen+rejected` 文本 token（`equal_token_ledger.py:65-75`），非 A2 采样 k=8 生成成本；DS control 仍无 `generated_tokens_target`；`run_rl_full.sh:65` 仍 `|| true`；note 文案过期。
9. **secondary 对照缺口**：PREREG §10.1 的 secondary（DAPO vs PPO、DPO vs SFT）未在 runner 聚合（只做了 GRPO vs SFT / DAPO vs SFT）；可手动补或写清 exploratory 清单。
10. **aggregate_v23 完整性**：不校验每 method 是否恰好 4 bench×2 seed；缺失静默改变 mean；coverage 仍不接 abstention 目录。
11. **VERSIONS/文档**：base revision/sha 目标、`sft_commit=2b05593`、`git.commit` 时效；`reports/INDEX.md`、`v2.2 §12`、`reports/EXPERIMENT_PLAN_FINAL_20261202.md:3` 过期；v2.3 §6 工件清单未列 `aggregate_primary/aggregate_primary_seeds/E_subsets_manifest`。
12. **D2 空置**（`run_rl_gate.sh:36` 注释仍误写 abstention 校准）；**DS shaped reward 边界**（`train_grpo.py:162`）；新脚本无单测。

---

## 4. CPU/静态验证证据（不写项目目录、不跑 GPU）

1) **预算表复算**：§12 分项和 = 未砍 **86–114h**、砍后 **69–91h**（与文档一致，≤100 ✅）。
2) **primary 对照方向**：构造 4 benchmark（a=dapo 前 8/20 对、b=grpo 前 5/20 对）→ `pooled_mean_diff_b_minus_a=-0.15`、`ci95=[-0.2375,-0.075]`、`verdict="a 优于 b"`；即 DAPO 更优时数值为负（Δ=GRPO−DAPO）。
3) **aggregate_primary_seeds**：两个 per-seed JSON → `n_seeds=2, per_seed=[0.02,-0.01], mean=0.005, min=-0.01, max=0.02, estimand="benchmark equal-weight macro"` ✅。
4) **collector git 依赖**：非 git cwd 运行 collector → `CalledProcessError`（`git rev-parse --short HEAD` rc 128）；服务器仓库若为 git clone 可工作，否则 PASS 路径 gate 中断。
5) **静态检查**：61 个 py `ast.parse` 全过；5 个 runner `bash -n` 全 rc=0；`check_links.py` = **PASS**（MUST 0 失败）；`git status --porcelain` 空（clean）。
6) 快照 sha（`sha256[:16]`）：aggregate_primary_seeds `79404fab56cd347e`、aggregate_primary `005d1113c72c5115`、aggregate_v23 `65c7b1c5c25328d5`、collect_gate_artifacts `3856a2f8039d4742`、run_rl_eval `8c04689d546a9428`、run_rl_full `5728cce19423f913`、run_rl_gate `f7884f592f8a12fd`、run_rl_loo `5282c43e31f33265`、VERSIONS_MANIFEST `5d067cdb5972e704`、V2.3 `7d4cefab75c0a7ed`、PREREG `45ec1bda44d20297`（未变）、FROZEN `595ebb947c936186`（未变）。

---

## 5. 是否允许正式 gate / full

**当前：均不放行**（技术侧已通过，剩余 P0 为流程/安全项）。

- **gate 放行清单（零 GPU，约 1h；完成后即可开 gate，建议 lead 留档证据）**：
  1. FROZEN §4 登记 v2.3（current 新文件或明确 addendum 唯一依据，更新 FROZEN/INDEX 状态与 changelog）；
  2. clean commit + `v2.3` tag（含 `reports/audit_2026120*` 及本轮脚本）；
  3. VERSIONS 由 collector 从 gate `versions.json` 回填（base revision/sha、tokenizer sha、adapter sha、pairs sha、SFT commit/tag 核实），`git.commit` 指向 tag；
  4. collector run_id 按 v2.3 §6:107 schema（含 method/stage）、git fallback、full/LOO/abstention 索引；
  5. gate `versions.json` 补 tokenizer sha/base revision/SFT commit/tag；
  6. P0-2：服务器密码轮换的 Lead 书面确认。
- **full 放行清单（gate PASS 后）**：P1-1/2（primary 方向与 PREREG 估计量/seed 冻结）、P1-3（pass@8 默认强制）、P1-4（预算 cut 开关/冲突处理 + 实测重算）、P1-5/6（collector/E_subsets 校验）、P1-7（E marker 与聚合解耦）、P1-8（equal-token 口径/DS control target）、P1-9（secondary 对照）等。
- 判定：**技术侧有条件通过**；在 gate 放行清单 1–6 关闭前，维持**零实验**（用户要求二次确认前不得跑实验；当前 gate 自动启动已停，符合）。

---

## 6. 限制与不可验证项

1. 只读快照评审（HEAD fbed8bd；sha 见 §4）；未运行 GPU/训练/gate/full。
2. **未运行 pytest**：本机可用 Python 无 torch；新脚本无单测，故只做合成数据行为验证；tokenizer 路径（ledger offline）与服务器模型 sha 只做静态/字段审阅。
3. 服务器状态不可验证：`/workspace` 的模型/adapter/E subsets/BC/DPO pairs 字节 sha、git 环境等需服务器侧回传；VERSIONS 中 `local-D:/...` 与 `/workspace/...` 的对应关系需 lead 确认。
4. `reports/gate/`、`results/runs/` 当前不存在属预期（gate 后生成）。
5. 本报告只新增本文件，不修改任何项目代码/配置/数据。
