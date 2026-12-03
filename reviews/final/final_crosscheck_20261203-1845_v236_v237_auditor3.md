# task-72 最终交叉确认（v2.3.6 / v2.3.7，auditor3）

- 确认人：**auditor3**（只读；**未跑 GPU、未训练、未启动 full；未重跑 gate/C**）
- 时间：2026-12-03 18:45（Asia/Shanghai）
- 请求快照：**tag `rl-v23.6` / commit `cb91386`**（`git cat-file -p rl-v23.6` object=cb91386）。
- **评审期间树再次前进**：HEAD 已到 **`9d1bec6` / tag `rl-v23.7`**（`fix(rl): align gate DPO pairs with B_band for v2.3.7`，18:44:29），专门修“gate DPO pairs 仍是旧 B 全量”的问题。工作区仅 3 个 untracked 评审文件（joint_review 1843、audit 1845、architecture 1855）；代码/配置相对 HEAD clean。
- 已读：`reports/gate/*`（v2.3.6 的 PASS 工件）、`reports/evidence/*`、`VERSIONS_MANIFEST.json`、`results/runs/runs_index.json`、`FULL_PREFLIGHT_FINAL_20261203.md`、current v2.3/PREREG §10.6–10.8、9d1bec6 diff、三份同行会签；并独立核对配置/脚本/数据。
- **未启动 full**（本地无 `outputs/rl_full`），未跑 GPU。

---

## 0. 结论（直接回答）

> **不通过（当前，v2.3.6 与 v2.3.7 均不放行 full）**
> 关键原因不是工件缺失，而是 **gate PASS 的证据链与当前 full 配置不一致**：v2.3.6 的 gate PASS 用旧 **B 全量 DPO pairs（2655 对，sha 542b…）** 跑出；v2.3.6 full 已改为 **B_band DPO pairs（503 对，sha 0866…）**。**v2.3.7 已把 gate 配置/`run_rl_gate.sh` 改为 band pairs，但 gate PASS 工件仍是旧 run，尚未重跑** → 不能作为 v2.3.7 full 的放行依据。
> 其余：C 证据、GATE_DECISION 路径、无 vLLM/pass@8 已核过；VERSIONS/runs_index provenance 与预算表仍有缺口；final sign-off/用户授权仍未完成。

| 分项（task-72 指定） | 结论 |
|---|---|
| gate PASS 工件 | ⚠️ 工件 9 件齐全（decision PASS/40 checks/0 failed），**但 DPO pairs=2655 旧数据、config_sha 为旧配置**；与 v2.3.6 full 的 band pairs 不一致 → 不可作为放行证据。v2.3.7 需重跑 gate。 |
| C 证据 | ✅ `reports/evidence/`：C JSON n=300、pass@1=13.33%、format=52.67%、verify_timeouts=0；marker=OK；`C_after_gate.log` exit=0；metrics note 已修；SFT 表 C 14/14。 |
| GATE_DECISION 路径统一 | ✅ `run_rl_full/eval/loo/abstention.sh`、`eval_c_after_gate.sh`、`start_full_after_c.sh` 默认均 `/workspace/outputs/rl_fix/gate_decision.json`；无 `rl_fix_v235` 残留（v2.3.7 diff 也确认）。 |
| DPO band pairs | ⚠️ full 配置 ✅ `dpo_pairs_06b_band.jsonl`（503/sha 0866…，VERSIONS/PREREG §10.7/current §18 记录）；**v2.3.6 gate 配置仍是旧 pairs（v2.3.7 才改 band，但 gate 未重跑）**。 |
| VERSIONS / runs_index | ⚠️ VERSIONS status=ready_pending_signoff，B_band 481/sha 04c8…、DPO band 503/sha 0866…、A2/BC adapter sha 已回填；**但 `git.commit=ec555b8`、`git.tag=rl-v23.6` 与 tag target `cb91386` 不一致，且当前 HEAD 已到 rl-v23.7/9d1bec6**；gate `versions.json` 仍 `git_commit=unknown`，`runs_index` gate run_id 仍是 `2f416f4`（rl-v23.5）→ provenance 未对齐。 |
| 预算 | ⚠️ 文档统一口径为“不含 gate 61–79h / 含 gate 65–85h”（§18/§19/PREREG/preflight），但 **current §12 旧表仍 86–114→69–91**（pass@8=0 后未重算；分项实际 ~80–105/65–85）；两套表并存。 |
| 无 vLLM / pass@8 | ✅ `run_rl_eval.sh` 不再有 vLLM/pass@8 分支；`run_rl_loo.sh` 无 optional pass@8；PREREG §10.6/current §17 记录“pass@8 移出本次 full、后续补”；预算 pass@8=0；旧 vLLM 脚本仍在仓库但不在 full 路径。 |

---

## 1. 关键证据链问题（P0）

### P0-1 v2.3.6 gate PASS 与 full DPO 配置不一致；v2.3.7 未重跑 gate

- v2.3.6 gate 工件：
  - `reports/gate/gate_summary.json` 的 dpo record：`pairs: 2655`；`reports/gate/versions.json` 的 `pairs` 指向 `dpo_pairs_06b.jsonl`、`pairs_sha256=542b3131…`；`config_sha256=30da5340…`（旧配置）。
  - 但 v2.3.6 full：`dpo_06b_full.yaml:4` pairs=`dpo_pairs_06b_band.jsonl`（503 对，sha 0866…）。
  - 结论：**v2.3.6 的 gate PASS 只验证了旧 B 全量 DPO，没有验证 full 实际使用的 band-pair DPO**；不能作为 v2.3.6 full 的 DPO 放行证据。
- 评审期间出现的 v2.3.7（9d1bec6）已做正确修复：`dpo_06b_gate.yaml` pairs 改为 band、`run_rl_gate.sh` 的 `PAIRS` 默认改 band，并新增 `GATE_COMMIT`/`GATE_TAG`/B_band sha 写入 gate versions（current §19/PREREG §10.8 明确“v2.3.6 gate PASS 不能放行 v2.3.7 full；需 clean rl-v23.7 上一次完整四方法 gate 重跑”）。
- **但当前 gate PASS 工件未重跑/未替换**：仍是 v2.3.6 的 2655-pair run；gate versions `git_commit=unknown`，`runs_index` run_id 仍是 `gate_gate_s42_2f416f4_…`（rl-v23.5）。→ 在 clean `rl-v23.7` 上完成一次**全四方法（DPO/PPO/GRPO/DAPO）** gate 重跑、归档新 PASS 前，不放行。

### P0-2 provenance 未对齐

- `VERSIONS_MANIFEST.json`：`git={commit:ec555b8, tag:rl-v23.6}` ≠ tag target `cb91386`；当前 HEAD 已是 `rl-v23.7/9d1bec6`，VERSIONS 未更新 → 无法证明 full 从哪个 commit/tag 启动。
- gate `reports/gate/versions.json`：`git_commit="unknown"`、`git_dirty=0`；`runs_index` gate run_id 仍是 2f416f4（rl-v23.5）→ gate PASS 不能对应 v2.3.7 tag。
- 期望：gate 重跑时设置 `GATE_COMMIT=9d1bec6 GATE_TAG=rl-v23.7`（或重跑后的新 tag），gate versions 写入实际 commit/tag、band pairs 503/sha 0866…、B_band sha、四方法 records；`runs_index` 同一 run_id 对齐；VERSIONS 同步更新 commit/tag/status。
  
### P0-3 预算表未冻结为唯一口径

- current §12 旧表：合计 **86–114 / 69–91**（pass@8 行已 0，表未重算；按分项实为约 80–105 / 65–85）；
- current §18/§19、PREREG §10.6/10.8、`FULL_PREFLIGHT_FINAL:155-159`：**61–79（不含 gate）/65–85（含 gate）**。
- 需在 gate 重跑/最终报告前把旧表标注“历史/未砍上界”或重算，确保只有一套 ≤100h 口径（与砍序一致）。

### P0-4 final sign-off / 用户 full 启动授权缺失

- `FULL_PREFLIGHT_FINAL` 自述 final sign-off PENDING；无用户启动 full 的授权记录。按用户要求当前不启动 full。

### P0-5（流程）clean tag 与工作区

- v2.3.6 tag `cb91386`、v2.3.7 tag `9d1bec6` 均 annotated→HEAD，代码/配置 clean；但工作区仍有 3 个 untracked 同行评审文件；正式 final sign-off 前应提交或明确忽略，full 必须从 clean tag 启动（gate 重跑后再 tag）。

---

## 2. 交叉核对三份同行会签

- **auditor2（joint_review_20261203-1843）**：**不通过**，核心 P0 = “gate PASS 不是当前 DPO band 配置跑出的”+ provenance；**与我的独立结论一致**（其 P0-1/P0-2 均确认）。
- **architect（architecture_audit_20261203-1855）**：基于 v2.3.6/cb91386 快照判“通过（技术/工件侧），唯一 P0=final sign-off”；其核了 gate 工件/C/路径/DPO full config，但**未发现 gate DPO pairs 仍是旧 2655**（其证据表把“DPO band pairs”标 ✅ 只看了 full config 与 VERSIONS），因此其“唯一 P0”结论不充分；v2.3.7 的出现说明团队已识别该缺口。
- **auditor（audit_20261203-1845）**：**有条件通过**，唯一 P0=VERSIONS commit/tag 不一致；该 P0 属实，但同样**漏了 gate DPO pairs 旧数据**；其“技术侧 READY”应降级为“需 gate 重跑”。
- **我的独立结论**：以 auditor2 的 gate 数据链 P0 为关键，合并 provenance、预算、final sign-off；当前不放行。

---

## 3. 已核通过项（本轮修复确认）

- gate PASS 工件完整：`reports/gate/` 9 文件（decision/summary/versions/B_band_manifest/4 records/run log）；decision PASS、40 checks、0 failed；D1 pass@1：SFT 0.1733/DPO 0.1933/GRPO 0.2133/PPO 0.2000/DAPO 0.1933；DPO best_dev_acc 0.22；DAPO 机制字段齐。
- C evidence：JSON n=300/pass@1=0.1333/format=0.5267/verify_timeouts=0；marker=OK；log exit=0；metrics note 已改；SFT C 14/14。
- 路径统一：所有 full-stage 脚本默认 `/workspace/outputs/rl_fix/gate_decision.json`（eval_c 同），无 v235 混用。
- no vLLM/pass@8：runner 删除；PREREG/current/budget 记录“本次 full 不跑 pass@8，不写成已完成”。
- 数据本地计数：D1/D2 150、K12 200、E_business 500、E_gsm8k 1319/E_math500 500/E_gsmsymbolic 500/E_livemathbench 200、F 2000；evidence C JSON 300 preds 可核。
- full 未启动；本地无 rl_full 输出；tag/HEAD 对应；静态检查 PASS（check_links；py/runner 语法）。

---

## 4. 剩余 P1（不阻断 gate 重跑，但 full 前/full 报告）

1. DPO band pairs 文件为 server-only（本地 data/processed 无该文件），且**仓库无生成脚本**；仅 VERSIONS rows/sha + 来源说明。gate 重跑前/服务器 preflight 需断言 rows=503、sha=0866…（B_band 481/sha 04c8…已与 gate manifest 对齐）。
2. `FULL_PREFLIGHT_FINAL` 自身仍写 “VERSIONS PARTIAL(commit pending)/clean tag PENDING”，需在 gate 重跑+tag 后更新为实际状态；gate PASS 描述也应注明是 v2.3.7 重跑结果，不是 v2.3.6 旧 PASS。
3. gate 旧 versions/runs_index provenance（git_commit unknown；run_id 2f416f4）需由 v2.3.7 重跑替换；`reports/gate` 旧 v2.3.6 工件建议标注历史/不覆盖 FAIL 归档。
4. PREREG §7:104 的“D1<SFT−3”停止条件未逐字说明 gate/PPO baseline 适用性；新 gate PPO D1=0.2000 > SFT 0.1733（数值上不再触发），报告中仍建议单列 PPO D1。
5. DAPO 四机制 P1 边界（DS shaped-reward 过滤、batch_prompts=1 使 fill 退化为单 group、max_attempts=4 underfill、token-level 可能 no-op、clip-higher gate 低触发、gate record 缺 attempts/dropped 汇总）仍按 task-69 报告执行。
6. DPO/PPO/GRPO P1：DPO 30% replay/best vs PPO/GRPO final；PPO 500 近似等 token；old/new logprob dropout 状态不一致（adapter dropout 0.05，建议统一 eval / dropout=0）；equal-token ledger 口径；B_band 范围限定。
7. C 脚本头注释仍写 batch=1（实际 batch4→2）；`run_rl_full` temp config/save_dir 未 dry-run；`sft_commit` 仍 null；base/tokenizer sha 仍是 local sha_target。
8. 工作区 untracked 3 份同行评审；v2.3.6 tag 之后已出 v2.3.7，final sign-off 以哪个 tag 为准需 lead 明确并让 VERSIONS/gate 工件一致。

---

## 5. 放行判定

- **v2.3.6（cb91386）：不通过**——gate PASS 只验证旧 2655 DPO pairs，与 v2.3.6 full band-pair DPO 不一致；provenance/预算/授权未闭环。
- **v2.3.7（9d1bec6）：修复方向正确，但当前仍不通过**——gate 配置/PAIRS 已对齐 band，但**gate PASS 工件未重跑**；需在 clean `rl-v23.7` 上一次完整四方法 gate（DPO pairs=band 503/sha 0866…）→ 新 PASS 归档（GATE_COMMIT=9d1bec6、GATE_TAG=rl-v23.7、B_band sha）→ runs_index/VERSIONS 对齐 → 预算单表冻结 → final sign-off + 用户授权。
- **full：不放行（未启动）**。在 P0-1~P0-4 关闭前，`run_rl_full.sh` 不应执行；用户明确“不要启动 full”。
- task-69 实现层通过（四机制已实现，不等于均有效）；task-70 有条件通过（DPO 分布已改 band，跨方法报告口径/replay/best/PPO500 等 P1 仍在）；task-71 Full Preflight 当前 NOT READY（需 v2.3.7 gate 重跑与 provenance/授权闭环）。

---

## 6. 限制

1. 只读评审；未跑 GPU/训练/gate/C；**未启动 full**。
2. 评审期间仓库 HEAD 从 cb91386 前进到 9d1bec6（v2.3.7），本报告同时覆盖两个快照；后续若继续前进，以新快照为准。
3. 服务器 `/workspace` 不可达：gate PASS 原始 run、C 产物、server B_band 481/DPO band 503 文件、GPU 空闲等只能通过入库工件/文档核对；本地无法独立重算 server-only data sha。
4. 未独立运行 pytest（本机无 torch）；静态检查（check_links、py/runner 语法）通过，pytest 结果引用同行记录。
5. 本报告只新增本文件，不修改项目代码/配置/数据。
