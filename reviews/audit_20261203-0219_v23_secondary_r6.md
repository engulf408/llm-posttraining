# 项目 2 RL 方案 v2.3 二次复评（round 6 快速复核，auditor3 / task-65 复核）

- 评审人：**auditor3**（独立二次复核；只读；**未跑 GPU、未训练、未启动 gate/full**）
- 时间：2026-12-03 02:19（Asia/Shanghai）
- 快照：`HEAD = 9f6dbf0`；**annotated tag `rl-v23.2` → 9f6dbf0**（`git cat-file -p rl-v23.2` 首行 object=9f6dbf0）；`rl-v23`→dc634ad、`rl-v23.1`→75f26da 均在。
- **工作树不 clean**：`M projects/project2-posttrain/reports/EXPERIMENT_PLAN_V2_3_REVISION.md`（+5 行 §13，mtime 02:14:04，未提交；tag 9f6dbf0 不含该改动）。若 task-65 已结束，请 commit 或 revert 后保证 gate 在 clean tag 上跑。
- 范围：diff `dc634ad..HEAD`（75f26da: collector fix/process cleanup；9f6dbf0: 15-unit/19-run economy freeze），逐项复核 lead 指定项；并按 lead 要求**不假设密码轮换已完成**。
- 方法：静态审阅 + CPU 运行 collector（git 与 non-git fallback 两路径）+ `bash -n` 5 runner + 62 个 py `ast.parse` + `check_links.py`。未跑 pytest（无 torch）。

---

## 0. 结论

> **通过（技术/流程快速复核）。**
> **gate/full 放行仍只差一项 P0：用户书面确认服务器密码轮换**（lead 已明确待用户确认，我不假设完成）。
> gate 执行前建议清理 2 个 P1：① 工作树未提交改动（确保 clean tag）；② BC 复用后 eval 仍双 seed 重复 + “19 runs”口径与冻结约束不一致（一行改动）。

| 维度 | 评分 | 理由 |
|---|---|---|
| 合理性 | **4.5/5** | 15 单元口径/控制 seed/BC 复用已写清；PREREG §10.4 冻结 estimand/方向/2seed。 |
| 完整性 | **4.0/5** | collector 已修并 CPU 冒烟通过；FROZEN/PREREG/current 主要 stale 已清；扣分在 run 数口径、VERSIONS 本地 sha 目标、current/FROZEN 少量 stale。 |
| 创新性 | **2.5/5** | 不变。 |
| 可行性 | **4.5/5** | 修 collector 后 gate 可执行；经济性约束（控制 1 seed、BC 复用）已落地。 |
| **综合** | **4.0/5** | **通过（技术/流程）；密码轮换为唯一外部放行条件。** |

---

## 1. 指定修复快速核验

| # | 项 | 结论 | 证据 |
|---|---|---|---|
| 1 | collector `_git_short` 修复 + CPU 冒烟 | ✅ **通过** | `collect_gate_artifacts.py:14-21` 新增 `_git_short()`（git rev-parse + try/except fallback "nogit"）；**CPU 实测**：repo cwd → `run_id=gate_gate_s42_9f6dbf0_<ts>`、rc=0；非 git cwd → `gate_gate_s42_nogit_<ts>`、rc=0，工件复制与 runs_index 均正常。run_id 结构符合 v2.3 §6:107（method/stage/seed/git7/ts）。 |
| 2 | FROZEN 更新 | ✅ **基本通过** | FROZEN:5 已写 v2.3 current candidate；§2:32 谱系改为 v2.3；§3.1:44 改为“current 文档（含 v2.3）”；§5 新增 2026-12-03 变更记录（:54-58）；:48 保持“四方一致 + 二次确认 + 密码轮换确认前不得运行 gate/full”。残留 P1/P2：§7:80 项目 2 入口仍写“v2.2 方案 + EXPERIMENT_PLAN_FINAL”；§1:20 仍用 v2.2 §3/§4 取代 v0.5.3。 |
| 3 | v2.3 current 清理 | ✅ **基本通过** | current v2.3 状态行已改“current candidate / 零实验”（:8）；新增 §13 设计经济性硬约束（:227-237）、§14 单元/seed/重复控制（:240-245）。残留 P2：§1:19 RQ3 仍“SFT/其他方法”（与 §14 “RQ3 仅 vs SFT”及 PREREG §10.3 不一致）；§5 旧预算表（77–106）与 §12（86–114→69–91）并存。 |
| 4 | PREREG 清理/冻结 | ✅ **通过** | PREREG:163-168 新增 §10.4：estimand=benchmark-macro（四 benchmark 等权，题级 paired bootstrap）、direction `a=DAPO,b=GRPO, Δ=mean(GRPO−DAPO)`（Δ<0=DAPO 更好）、2 seed per-seed Δ+mean/min/max（不做 2 seed 强显著）、业务 E_business=500 paired 10k。与 aggregate_primary/aggregate_primary_seeds 实现一致。 |
| 5 | 15 单元 / 19 runs | ⚠️ **单元口径 ✅；run 数 ❌ 不一致** | `EXPERIMENT_DESIGN_PRINCIPLES.md:105-109`：1 单元=方法行（6 主表+2 控制+4 LOO+3 abstention=15 ✅）；但“实际 run = 主方法训练 5×2 + 控制 2×1 + LOO 4 + abstention 3 = 19”与 **BC_REUSE=1 矛盾**：主方法 5 含 BC，而 BC 复用不训练（`run_rl_full.sh:62-64` 跳过 BC；SFT 也只评不训）→ 实际训练 runs = DPO/PPO/GRPO/DAPO×2（8）+ 控制 2 + LOO 4 + abstention 3 = **17**。P1：需改为 17，或把 BC 重训/或把“run”定义写清（若把 BC 复用计 2 个逻辑 run 也需说明）。 |
| 6 | 控制臂 1 seed | ✅ **通过** | `run_rl_full.sh:18,66-68` 控制臂 seed≠42 跳过；`run_rl_eval.sh:36,47-48` 控制臂 seed≠42 跳过；LOO 仍 1 seed（`run_rl_loo.sh:12`）；E/aggregate 需在报告标注 seed 数不一致（P1 报告项）。 |
| 7 | BC 复用 | ⚠️ **训练 ✅；eval 重复** | `run_rl_full.sh:19-20,62-64`：BC_REUSE=1 跳过重训、BC_ADAPTER 默认 `/workspace/outputs/p3_bc_06b` ✅；`run_rl_eval.sh:37-38,52-53` eval 用复用 adapter ✅。**但** `run_rl_eval.sh:44-48` 只对 sft/控制臂跳过 seed≠42，**bc 未跳过** → BC 同一 adapter 在 seed42/43 各评一遍（E/pass@8/PPL 重复），与“BC 复用/不重复/E 只评一次”精神及 19-run 口径冲突。P1：加 `[method=bc] && [BC_REUSE=1] && [seed!=42] → continue`。 |
| 8 | 预算表 | ⚠️ **P1（未随经济性约束重算）** | current §12（:205-224）仍按“8 个 E arm、SFT 双 seed 的旧假设”计 86–114→69–91；而 9f6dbf0 冻结的是 BC 复用、控制臂 1 seed、SFT 单次 → 预算应下调并重列；v2.2 旧表错误已在 v2.3 文档层面处理，但 §5/§12 两套表并存。 |
| 9 | VERSIONS provenance | ⚠️ **部分** | `VERSIONS_MANIFEST.json:46-48` `tag=rl-v23.2` ✅；但 `commit=""`（空串，非 null/非实际 SHA）、`:8` revision 仍是 repo 名（非不可变 revision）、`:11/:21/:32` sha_target 为本地 `D:/` 副本、`:31` `sft_commit=null`、`:36` `pairs sha=null`。gate `versions.json` 走 `fill_gate_versions.py` 会带 provenance（前轮 CPU 已验），但 base/tokenizer 服务器 sha 仍缺 → P1（gate 时记录服务器 sha 或明确“local 副本 provenance”）。 |
| 10 | tag / 工作树 | ⚠️ **tag ✅；工作树脏** | `rl-v23.2` annotated → 9f6dbf0 ✅；但工作树 `M reports/EXPERIMENT_PLAN_V2_3_REVISION.md`（未提交 +5 行 §13）→ 若直接在工作树跑 gate，`versions.json.git_dirty=1` 且与 tag 不一致。建议 commit/revert 后以 clean tag 跑。 |

---

## 2. 剩余 P0（仅为外部条件）

### P0（安全，唯一剩余）：服务器密码轮换需用户书面确认

- FROZEN:48 与 v2.3 §7 明确“密码轮换确认前不得运行 gate/full”；lead 明确“密码轮换待用户确认，不要假设已完成”。
- 仓库侧已清（`_venv_check.py` 删除且从未入库、`.gitignore` 覆盖、tracked 无明文凭据）✅；但轮换本身无法从仓库验证。
- 结论：**在用户书面确认前，gate/full 不放行**；确认后即可放行 gate。

（技术/统计/版本/流程侧上一轮 P0 均已核关闭或降级为 P1，见 §1/§3。）

---

## 3. 剩余 P1（不阻断 gate；建议 gate 前修 1–2 项，其余 full 前）

1. **BC eval 去重 + run 数口径**：`run_rl_eval.sh:44-48` 未跳过 bc seed43；`run_rl_full.sh` 已复用不训 → 实际训练 17 runs vs 文档 19；建议加一行 BC skip，并把 `EXPERIMENT_DESIGN_PRINCIPLES.md:109`/current §14 的 run 数改为 17（或明确“run”定义）。
2. **预算表重算**：current §12 仍按旧假设（8 E arm/SFT 双 seed）；按 BC 复用 + 控制 1 seed + SFT 单次重列（并保留 §5 旧表标注为历史）。
3. **工作树 clean / tag**：commit/revert 未提交 §13；gate 用 `rl-v23.2` clean checkout 或打 `rl-v23.3`。
4. **VERSIONS**：`commit=""` 改 null/实际 SHA；base revision 用不可变 revision；gate 时由 collector/fill 记录服务器 base/tokenizer sha、`sft_commit`、pairs sha。
5. **FROZEN/current 残留 stale**：FROZEN §7:80 与 §1:20；current §1:19 RQ3“其他方法”；§5/§12 双预算表；两处 H1/状态头可合并。
6. **pass@8 默认仍跳过**：`run_rl_eval.sh:15,60-62` 默认 hf 仅 WARN；v2.3:126 要求覆盖主方法+BC；LOO 可选 ✅。
7. **collector 后续**：full/LOO/abstention 尚未入 runs_index（gate 后补）；bench 的 run 数/seed 标注需在报告中体现。
8. **equal-token / E 只评一次**：offline 口径（chosen+rejected 文本 token vs k=8 采样成本）、DS control 无 token target、`run_rl_full.sh:65 || true`；aggregate 失败在 E marker 前会重评 E。
9. **secondary 对照**：DAPO vs PPO、DPO vs SFT 未在 runner 聚合。
10. **测试**：collector/fill_gate_versions/aggregate_primary 无单测（本机无 torch 无法跑 pytest）。
11. **joint review（auditor2 02:14 economy）P0 状态**：控制臂 2 seed ✅已改 1 seed；BC 重跑 ✅已改复用（残留 eval 重复）；“15 单元”口径 ✅已写死为方法行（残留 run 数算术）→ 其 P0 基本关闭。

---

## 4. CPU/静态验证证据

1) **collector 修复冒烟**：repo cwd → `{"copied":[4 工件],"gate_decision":"PASS"}`、run_id `gate_gate_s42_9f6dbf0_20261203-…`；非 git cwd → run_id `gate_gate_s42_nogit_…`，均 rc=0、index 正常。
2) **tag/HEAD**：`git cat-file -p rl-v23.2` object=9f6dbf0；HEAD=9f6dbf0；annotated tag 正确解引用。
3) **工作树**：`git status` → `M projects/project2-posttrain/reports/EXPERIMENT_PLAN_V2_3_REVISION.md`（+5 行，未提交）。
4) **静态**：62 个 py `ast.parse` 全过；5 个 runner `bash -n` 全 rc=0；`check_links.py` = **PASS**（MUST 0 失败）。
5) 快照 sha（`sha256[:16]`）：FROZEN `138fb81d2382df47`、current v2.3 `dadb54f0650385f1`、PRINCIPLES `e06d472edc2743fb`、PREREG `62b3267947c25413`、VERSIONS `981734eff70856cd`、collector `295ff2d9f6c7fa0b`、run_rl_eval `196e9dfe1e4a88e4`、run_rl_full `225c2e3f1d24c380`、reports/revision `09797d049619cd4d`（含未提交改动）。

---

## 5. gate / full 放行判定

- **技术/流程快速复核：通过。**
- **gate 放行条件**：
  1. **用户书面确认服务器密码轮换完成**（唯一剩余 P0；不假设）；
  2. 工作树 commit/revert 后 clean（建议直接在 `rl-v23.2` clean checkout / 或新 tag）；
  3. 建议同批修 P1-1（BC eval 去重 + run 数 17）与 P1-2（预算表重算），避免 gate 后报告口径争议。
- **full 放行条件**：gate PASS 后按 P1-3~10（VERSIONS 服务器 sha、pass@8 默认、collector full/LOO 索引、E marker、equal-token、secondary 对照等）完善；主方法 2 seed 不砍。
- 在用户密码轮换书面确认前：**维持零实验**（与 FROZEN:48 及用户要求一致）。

---

## 6. 限制

1. 只读快照（HEAD 9f6dbf0 / tag rl-v23.2，工作树含 1 个未提交改动）；未跑 GPU/训练/gate/full。
2. 未跑 pytest（本机 Python 无 torch）；新脚本仅做 CPU 合成/行为验证。
3. 服务器侧模型/adapter/E subsets/BC adapter 字节 sha 与 `/workspace/outputs/p3_bc_06b` 存在性不可验证，需服务器回传。
4. 密码轮换按 lead 指示**不假设完成**。
5. 本报告只新增本文件，不修改任何项目代码/配置/数据。
