# 项目 2 RL 方案 v2.3 二次复评（round 5，auditor3 / task-64）

- 评审人：**auditor3**（独立二次复评；只读；**未跑 GPU、未训练、未启动 gate/full**）
- 时间：2026-12-03 02:12（Asia/Shanghai）
- 快照：`HEAD = dc634ad`（`docs(rl): promote v2.3 current candidate and close process P0`，2026-12-03 02:10）；**annotated tag `rl-v23` → dc634ad**（tag 对象 d332485，已核 `rl-v23^{}` = dc634ad）；**worktree clean**。
- 范围：diff `fbed8bd..dc634ad`（7 文件）：FROZEN、v2.3 current、VERSIONS、collector、fill_gate_versions、run_rl_gate、review；逐项核 lead 列出的修复：v2.3 晋升 current、FROZEN、VERSIONS provenance、collector run_id/git fallback、fill_gate_versions、预算表、primary 2seed。
- 方法：静态审阅 + **仅 CPU** 运行 collector/fill_gate_versions 复现 + `bash -n` 5 个 runner + 62 个 py `ast.parse` + `check_links.py`。**未跑 pytest**（本机可用 Python 无 torch）；服务器 `/workspace` 不可达。
- 只评 dc634ad 快照；密码轮换**不假设已完成**（按 lead 指示）。

---

## 0. 结论（直接回答）

> **技术/版本/流程侧：条件通过（上轮 P0-1 已基本闭环）。**
> **但仍有 2 个 P0 → 当前 gate/full 仍不放行：**
> **P0-A（新引入，gate 阻断）**：`collect_gate_artifacts.py` 调用了**未定义**的 `_git_short()`（`:44`），CPU 实测 collector 直接 `NameError` 退出——gate PASS 路径 `run_rl_gate.sh:187 || fail` 会在 gate PASS 后中断、且 `runs_index` 永远写不出。一行修复 + 重新 tag 即可。
> **P0-B（外部条件）**：服务器密码轮换仍需**用户书面确认**（FROZEN §3.5 明确“密码轮换确认前不得运行 gate/full”）；未确认前不放行。

| 维度 | 评分 | 理由 |
|---|---|---|
| 合理性 | **4.5/5** | v2.3 晋升 current、tag/pin、预算 §12、primary 2seed 均已落地；FROZEN 状态与放行条件写清。 |
| 完整性 | **4.0/5** | 流程工件基本闭环；扣分在 collector 新 bug、VERSIONS 仍为本地 sha 目标、current/FROZEN 有 stale 段落。 |
| 创新性 | **2.5/5** | 不变。 |
| 可行性 | **4.0/5** | 修 collector（1 行）+ 用户确认后即可 gate；full 的 P1 可在 gate 运行期并行。 |
| **综合** | **3.8/5** | **条件通过（技术/版本/流程）；放行条件未满足前仍零实验。** |

---

## 1. 本轮修复逐项核验

| # | 修复项 | 结论 | 核验证据（文件:行） |
|---|---|---|---|
| 1 | v2.3 晋升 current | ✅ **通过**（P1/P2 文档卫生） | `docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md` 新增（224 行，含 §1–§12）；FROZEN:14 权威表已列 v2.3 主方案。P1：新 current 是 v2.3 修订稿的整份拷贝，头部 `:8` 仍写“状态：revise only / no experiments”；`:19` RQ3 仍“SFT/其他方法”（PREREG §10.3 已收窄）；`:61` 执行链仍“full 5 方法”（实际 7 arms）；§5 旧预算表（77–106）与新增 §12（86–114→69–91）并存。P2：v2.2 仍留在 `current/` 作为“1b 历史基线”（FROZEN §4.4 说旧 current 应移入 archive）。 |
| 2 | FROZEN 更新 | ⚠️ **部分**（P1/P2） | FROZEN:4-5 已写 v2.3 current candidate 与“最终 sign-off 前不跑 gate/full”；`:14-15` 权威表更新；`:38` 执行优先级“RL 阶段以 v2.3 为准”；`:48` 状态“四方一致 + 二次确认 + 密码轮换确认前不得运行 gate/full”。**但** §2 谱系 `:32` 仍写“v2.2（RL 主方案，current）”；§3.1 `:44` 仍“4 份文档”（现 5）；§5 变更记录未加 2026-12-03 v2.3 晋升条目；§7 `:74` 项目 2 入口仍指 v2.2/旧 FINAL_PLAN。 |
| 3 | VERSIONS provenance | ⚠️ **部分**（P1） | `VERSIONS_MANIFEST.json:7-12` 新增 `revision="Qwen/Qwen3-0.6B-Base"`、`sha_target="local D:/models/.../model.safetensors"`；tokenizer/adapter 同样标注 local sha_target；`:46-48` `git.commit=null, tag=rl-v23`。**问题**：① `revision` 是 repo 名而非不可变 revision（应为 HF commit/tag SHA 或 local tag）；② 所有 sha 目标为本地 `D:/` 副本，服务器 `/workspace` 是否同字节未验证（gate 只回填 adapter/pairs 的服务器 sha；base/tokenizer 服务器 sha 仍缺）；③ `sft_commit=null`、`dpo_pairs.sha256=null`（v2.3 §6 要求 SFT commit/tag、pairs sha；runtime gate versions 有 pairs_sha256，可补）。 |
| 4 | collector run_id / git fallback | ❌ **未通过（P0-A，新 bug）** | run_id 结构已改为 `%s_%s_s%s_%s_%s`（kind/stage/seed/git7/ts，`:43-44`），方向正确；**但 `:44` 调用的 `_git_short()` 在该文件中从未定义**（全文件 56 行，无 helper 定义）→ **CPU 实测**：`NameError: name '_git_short' is not defined`，rc=1；`run_rl_gate.sh:187` 的 `|| fail "gate artifact collect failed"` 会在 gate PASS 后中断，且 runs_index 无法写出（FAIL 分支 `:184 || true` 时 artifacts 已复制但 index 也缺）。期望：补 `_git_short()`（`git rev-parse --short HEAD` 加 try/except fallback，如 `nogit`），CPU 冒烟后重新 tag。 |
| 5 | fill_gate_versions | ✅ **通过** | 新增 `scripts/fill_gate_versions.py`（31 行）：把 `reports/VERSIONS_MANIFEST.json` 的 base/tokenizer/adapter/dpo_pairs/git 写入 gate `versions.json` 的 `provenance`；`run_rl_gate.sh:69` 在 versions.json 生成后立即调用（失败即 fail）。**CPU 实测**：rc=0、provenance 正确注入且保留 runtime 字段。P2：provenance 中 git.commit 仍 null（runtime `git_commit` 已在 versions.json 顶层，可接受）。 |
| 6 | 预算表 | ✅ **通过**（P1：cut 未在 runner 实现） | current doc §12:205-224：未砍 86–114h → 砍后 **69–91h ≤100**（CPU 复算一致）；且写明“实测 step time 重算/不静默改 primary”。P1：砍后假设（E 控制臂只评 GSM8K/MATH、LOO 4→2、LOO 评测 GSM8K-only、abstention 300→200）在 runner 中仍无开关；abstention 300→200 与 PREREG §10.2 冻结 `E_business=500` 冲突。 |
| 7 | primary 2seed | ✅ **通过**（本轮未改动） | round4 代码保持：`run_rl_eval.sh:78-86` per-seed `aggregate_primary` + `aggregate_primary_seeds.py` 汇总；sha 与 round4 相同（aggregate_primary `005d1113…`、seeds `79404fab…`、run_rl_eval `8c04689d…`）。P1 仍在：方向为 GRPO−DAPO（文件名叫 dapo_vs_grpo）、macro vs PREREG“题级平均”、PREREG 未写 2 seed 聚合规则（PREREG §9 规定开 gate 后判定规则不得改 → 建议 gate 前冻结）。 |

---

## 2. 剩余 P0

### P0-A（gate 阻断，本轮新引入）：collector `_git_short` 未定义 → gate artifact collection 必崩

- 证据：`scripts/collect_gate_artifacts.py:44` 调用 `_git_short()`，全文件无定义；CPU 实测 `NameError`（rc=1）。
- 影响：gate PASS 后 `run_rl_gate.sh:187` 的 collector 以非零退出 → `|| fail "gate artifact collect failed"` → **gate 脚本在 PASS 后失败退出，runs_index 缺失**；gate 工件闭环不成立（v2.3 §6 要求 runs_index）。
- 修复：补 `_git_short()`（subprocess `git rev-parse --short HEAD` + try/except fallback）+ CPU 冒烟；修复后需 **重新 commit/tag（rl-v23.1 或移动 rl-v23）**，使 gate 运行在 clean tag 上。

### P0-B（外部条件）：服务器密码轮换未书面确认

- FROZEN §3.5:48：“**四方一致 + 二次确认 + 密码轮换确认前不得运行 gate/full**”；v2.3 §7:134 同要求。
- 仓库侧已清（`_venv_check.py` 删除且从未入库、`.gitignore` 覆盖、tracked 无明文凭据 ✅）；lead 明确“密码轮换仍需用户书面确认，不要假设已完成”。
- 未确认前，gate/full 不放行（即使 P0-A 已修）。

---

## 3. 剩余 P1（不阻断 gate，但 full 前/报告前必须；标 ★ 者建议 gate 前冻结）

1. ★ **PREREG 估计量/方向/2 seed 规则**：`aggregate_primary_seeds.py` 自述 “benchmark equal-weight macro”；`PREREG:27` 仍“四 benchmark 题级平均”；primary 方向 a=dapo,b=grpo → Δ=GRPO−DAPO；PREREG 未写 2 seed 聚合（mean/min/max）。PREREG §9 规定“开 gate 后判定规则不得修改”→ 建议 gate 前在 PREREG 加 1–2 行冻结（macro 等权、Δ 符号、per-seed mean/min/max）。
2. **FROZEN/current 文档卫生**：FROZEN §2:32 谱系仍 v2.2 current、§3.1:44 “4 份”、§5 无 2026-12-03 晋升条目、§7:74 入口旧；current v2.3 头部 `:8` “revise only”、`:19` RQ3 旧措辞、`:61` 5 方法、§5 与 §12 两套预算并存；v2.2 未按 §4.4 移入 archive。
3. **VERSIONS 服务器 provenance**：base `revision` 非不可变 revision；base/tokenizer sha 仍是本地 `D:/` 目标；`sft_commit=null`、`dpo_pairs.sha256=null`。建议 gate 时由 server 计算 base/tokenizer/pairs sha 或明确“local 副本 provenance”并记录 server 侧 sha。
4. **pass@8 默认仍跳过**：`run_rl_eval.sh:15,60-62` 默认 hf 仅 WARN；v2.3:126 要求 pass@8 覆盖主方法+BC+LOO。
5. **预算 cut 未在 runner 实现/与 PREREG 冲突**：E 控制臂限 GSM8K/MATH、LOO 4→2、LOO 评测 GSM8K-only 无开关；abstention 300→200 与 PREREG §10.2 `E_business=500` 冲突。
6. **collector 仍缺 full/LOO/abstention 索引**（gate 后需要）；run_id 修好后确认 `gate_gate_s42_<git7>_<ts>` 语义（kind=gate, stage=gate 可接受）。
7. **aggregate 失败重跑陷阱**：aggregate_primary 失败发生在 E 评测后、`run_rl_eval.sh:87` marker 前 → 重跑会重评 E（E-once 协议被破坏）；建议 marker 与聚合解耦。
8. **equal-token 口径**：offline 计 chosen+rejected 文本 token（`equal_token_ledger.py:65-75`），非 A2 采样 k=8 生成成本；DS control 仍无 `generated_tokens_target`；`run_rl_full.sh:65` 仍 `|| true`；note 文案过期。
9. **secondary 对照缺口**：PREREG §10.1 的 DAPO vs PPO、DPO vs SFT 未在 runner 聚合（仅 GRPO vs SFT / DAPO vs SFT）。
10. **aggregate_v23 完整性**：不校验每 method 是否恰好 4 bench×2 seed；coverage 不接 abstention 目录。
11. **D2 空置 / DS shaped-reward 边界 / 新脚本无单测**（`train_grpo.py:162`；`aggregate_primary/collector/fill_gate_versions` 无 test）。
12. **文档索引**：`reports/INDEX.md`、`v2.2 §12`、`reports/EXPERIMENT_PLAN_FINAL_20261202.md:3` 过期；`reviews/INDEX.md` 未登记 round2–5 评审。

---

## 4. CPU/静态验证证据（不写项目目录、不跑 GPU）

1) **collector P0-A 复现**：临时 gate 工件目录跑 `collect_gate_artifacts.py` → rc=1，stderr：`NameError: name '_git_short' is not defined`（line 44）；4 个工件复制成功但 `runs_index.json` 未生成 → gate PASS 路径 `|| fail` 必然中断。
2) **fill_gate_versions**：临时 versions.json + manifest → rc=0，provenance（base/tokenizer/sft_adapter/dpo_pairs/git）正确注入，runtime 字段保留。
3) **tag/clean**：annotated tag `rl-v23` → `dc634ad`（`git cat-file -p rl-v23` 首行 `object dc634ad…`）；HEAD=dc634ad；`git status --porcelain` 空。
4) **预算**：§12 分项和 = 未砍 86–114h、砍后 69–91h（≤100）。
5) **静态检查**：62 个 py `ast.parse` 全过；5 个 runner `bash -n` 全 rc=0；`check_links.py` = **PASS**（MUST 0 失败）。
6) 快照 sha（`sha256[:16]`）：FROZEN `e9c541e6c4452ce4`、current v2.3 `cc416720aedc4bee`、VERSIONS `987b45e6ab8274cc`、collector `fb6d107294db94e3`、fill_gate_versions `e6493165f9ea84cd`、run_rl_gate `012cc5bbd9a02a01`、aggregate_primary `005d1113c72c5115`、aggregate_primary_seeds `79404fab56cd347e`、run_rl_eval `8c04689d546a9428`。

---

## 5. 是否允许正式 gate / full

**当前：均不放行。** 技术/版本/流程侧已条件通过，剩余仅 2 个 P0（均零 GPU 或外部确认）：

- **gate 放行清单（完成后可开 gate）**：
  1. **修 P0-A**：collector 补 `_git_short()`（git + fallback）+ CPU 冒烟通过；
  2. commit + 重新打 tag（`rl-v23.1` 或移动 `rl-v23`），使 gate 运行在 clean tag 上；VERSIONS `git.tag` 同步；
  3. **P0-B**：用户书面确认服务器密码轮换完成（lead 留档，不写凭据）；
  4. 建议同 commit 处理 P1-1（PREREG 冻结 macro/方向/2seed 规则，避免 gate 后不得改）与 P1-2（FROZEN/current stale 段落）；
- **full 放行清单（gate PASS 后）**：P1-3（VERSIONS 服务器 sha）、P1-4（pass@8 默认强制）、P1-5（预算 cut 开关/冲突）、P1-6（collector full/LOO/abstention 索引）、P1-7（E marker 与聚合解耦）、P1-8（equal-token/DS control target）、P1-9（secondary 对照）等。
- 判定：**条件通过（技术/版本/流程）；2 个 P0 关闭前维持零实验**（用户要求二次确认前不得跑实验；gate 自动启动已停，符合）。

---

## 6. 限制与不可验证项

1. 只读快照评审（HEAD dc634ad / tag rl-v23；sha 见 §4）；未运行 GPU/训练/gate/full。
2. **未运行 pytest**：本机可用 Python 无 torch；新脚本无单测，故只做合成/临时目录行为验证（collector/fill_gate_versions）。
3. 服务器状态不可验证：`/workspace` 的模型/adapter/E subsets/BC/DPO pairs 字节 sha、git 环境均需服务器回传；VERSIONS 中 local `D:/` sha 目标与 `/workspace` 的对应需 lead 确认。
4. 密码轮换：按 lead 指示**不假设已完成**，需用户书面确认。
5. 本报告只新增本文件，不修改任何项目代码/配置/数据。
