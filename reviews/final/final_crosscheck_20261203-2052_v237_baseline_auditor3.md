# task-78 基线接管与即时 P0 报告（v2.3.7 gate 重跑中）

- 角色：**auditor3 / task-78（持续角色）** — 每个重大版本/gate/full 结果做独立二次确认：核 P0、实现真实性、结论边界；只读、不跑 GPU、不启动 full、不改实验逻辑。
- 时间：2026-12-03 20:52（Asia/Shanghai）
- 快照：`HEAD = bbfcac9`（`docs: make audit roles continuous tasks`）；tag **`rl-v23.7` = `9d1bec6`**（annotated）；工作区 clean（仅 auditor 的 `reviews/final/audit_20261203-2050_v237_baseline.md` untracked）；`check_links.py` PASS。
- 当前真实状态（与 `reports/CURRENT_STATUS.md` 一致）：**v2.3.7 gate 重跑中；full 未启动、未放行；C 14/14 已完成；`reports/gate/` 现存 v2.3.6 旧 PASS（DPO pairs=2655 旧 B 全量）已作废。**
- 本报告为 task-78 的**基线接管 + 即时 P0**；后续每个 milestone 继续写 `reviews/final/`。

---

## 0. 结论

> **基线接管完成。当前存在 2 个必须立即处理的 P0（stale PASS 放行风险 / gate 重跑证据与 provenance 未闭环）+ 1 个外部 P0（final sign-off/用户授权）。full 仍不得启动。**
> v2.3.7 的修复方向正确（gate DPO pairs 已对齐 B_band，VERSIONS 已 pin 到 rl-v23.7/9d1bec6，status=gate_rerun_in_progress），但**重跑结果尚未产生**；在下方清单核验通过前，不确认 gate PASS、不 final sign-off。

---

## 1. 即时 P0（独立确认）

### P0-1（新增，独立确认）：full guard 只认 “PASS” 文本，旧 v2.3.6 PASS 可能放行 full

- `run_rl_full.sh:5-7`：
  ```text
  GATE_DECISION=${GATE_DECISION:-/workspace/outputs/rl_fix/gate_decision.json}
  [ -f "$GATE_DECISION" ] || fail
  grep -q '"gate_decision": "PASS"' "$GATE_DECISION" || fail
  ```
  只检查文件存在 + PASS 文本；**不校验 gate run 版本/tag、DPO pairs、run_id/时间**。
- 现状：v2.3.6 旧 gate PASS 在 canonical `/workspace/outputs/rl_fix/gate_decision.json`（`CURRENT_STATUS` 明确“已作废”）。若 v2.3.7 gate 重跑：
  - 若重跑正常走到 `check_gate`，会覆盖为 PASS/FAIL（FAIL 则 full 被挡）；
  - 但若重跑**失败/被杀/未执行完成**（未覆盖 canonical 文件），旧 PASS 仍存 → **full guard 会放行**；这不是理论风险，guard 没有任何版本判别。
- 期望（gate 重跑前/同时）：
  1. 把旧 `/workspace/outputs/rl_fix/gate_decision.json`（及旧 reports/gate 工件）**移出 canonical 路径归档**（如 `reviews/gate_pass_20261203_v236/` 或 `archive/`），重跑前 canonical 为空；
  2. **强化 `run_rl_full.sh`/`run_rl_eval/loo/abstention/start_full_after_c` 的 guard**：至少校验 `gate_decision=PASS` + `gate_run_id`/`versions.git_commit`/`GATE_TAG=rl-v23.7` + `pairs_sha256=0866…`（DPO band 503）+ `B_band sha=04c8…`；不匹配即 fail；
  3. 重跑后在 preflight 记录“canonical PASS 来自 v2.3.7 重跑（run_id 含 9d1bec6/rl-v23.7）”。

### P0-2（独立确认）：gate 重跑证据/provenance 尚未闭环（进行中）

- VERSIONS 已改进：`status=gate_rerun_in_progress`、`git.commit=9d1bec6`、`tag=rl-v23.7`、DPO band pairs rows=503/sha=0866… ✅（task-72 的 tag/commit 不一致已部分修）。
- 但 gate 工件仍是 v2.3.6 旧 run（decision PASS、DPO pairs=2655、config_sha 旧、gate versions `git_commit=unknown`、runs_index run_id=`…2f416f4_…`/rl-v23.5）→ **不能作为 v2.3.7 full 放行依据**。
- 期望重跑产出后核验：
  1. 新 `gate_decision=PASS` 且 **四方法全部是本次新 run**（records/log 时间、DPO record `pairs=503`、dpo dev 512、DAPO 机制字段）；
  2. 新 `gate/versions.json`：`GATE_COMMIT=9d1bec6`、`GATE_TAG=rl-v23.7`、`pairs_sha256=0866…`、`B_band=04c8…`、`git_dirty=0`、`config_sha256` 对应当前 rl-v23.7 配置；
  3. `runs_index` run_id 与同一 commit/tag 对齐；`reports/gate/` 新工件覆盖旧 v2.3.6 PASS，旧件归档不入 canonical；首次 FAIL 原始证据保留；
  4. `VERSIONS.status`/git 字段、`CURRENT_STATUS`/`FULL_PREFLIGHT_FINAL` 同步到“v2.3.7 gate PASS + full 待授权”。

### P0-3（外部流程，已知）：final sign-off / 用户 full 启动授权

- 仓库无 final sign-off 记录、无用户启动 full 授权；`CURRENT_STATUS` 写 full 未放行。技术侧即使 gate PASS，也必须四方 final sign-off + 用户明确授权后才能启动；本角色不代签、不启动。

---

## 2. 基线核验（当前已成立项）

| 项 | 状态 |
|---|---|
| 角色持续化 | ✅ `TEAM.md` 持续角色：auditor `task-75`、auditor2 `task-76`、architect `task-77`、**auditor3 `task-78`**、doc-maintainer `task-74`；只读/不跑 GPU；每 milestone 写 `reviews/final/`；最终 sign-off 才 complete。 |
| 当前状态文档 | ✅ `reports/CURRENT_STATUS.md`：v2.3.7 gate 重跑中、full 未启动未放行、旧 v2.3.6 PASS 已作废、C 14/14；`reviews/INDEX.md` 已把最终审计放 `reviews/final/`、过程审计放 `reviews/archive/`、FAIL 证据保留。 |
| tag/HEAD | ✅ `rl-v23.7` annotated → `9d1bec6`；HEAD 为 docs-only `bbfcac9`（不改实验逻辑）；工作区 clean（仅他方 baseline review untracked）。 |
| v2.3.7 修复方向 | ✅ `dpo_06b_gate.yaml` pairs→band 503；`run_rl_gate.sh PAIRS`→band；gate versions 新增 `GATE_COMMIT/GATE_TAG/B_band sha`；current §19/PREREG §10.8 明确 v2.3.6 PASS 不得放行 v2.3.7 full。 |
| C 证据 | ✅ `reports/evidence/`：C JSON n=300/pass@1=0.1333/format=0.5267/verify_timeouts=0；marker+log；SFT 3seed metrics note 已修；C 14/14。 |
| GATE_DECISION 路径 | ✅ full/eval/loo/abstention/start_full/eval_c 默认均为 `/workspace/outputs/rl_fix/gate_decision.json`（与 gate OUT 一致）。 |
| no vLLM/pass@8 | ✅ runner 已删；PREREG §10.6/current §17/§19、预算 pass@8=0；full 报告不得写 pass@8 已完成。 |
| 文档整理 | ✅ `039c964/5c8f674` 归档旧报告、更新索引；`check_links.py` PASS；旧 gate FAIL 证据保留；未发现审计/证据被删除（仅 `*.log` 未入库，见 P1）。 |
| full 未启动 | ✅ 本地无 `outputs/rl_full`；CURRENT_STATUS/full preflight 均 NOT STARTED；本角色未启动 full。 |

---

## 3. P1（不阻断当前接管；gate 重跑后/full 前处理）

1. **gate 原始 log 未入库**：`reviews/gate_fail_20261203/run_rl_gate.log` 与 `reports/gate/run_rl_gate.log` 被 `*.log` ignore，`git ls-files` 未包含；`reviews/INDEX.md` 已注明“待 Lead 决定是否 force-add”。审计需要：对这两份小型日志做 force-add 或明确 ignore 决策；v2.3.7 重跑 log 同理。
2. **预算表仍两套**：current §12 旧表 合计 86–114/69–91（pass@8=0 后未重算；分项实际约 80–105/65–85），§18/§19/PREREG/Full Preflight 统一为 61–79（不含 gate）/65–85（含 gate）。full 报告/final sign-off 必须只引用后者，并标注 §12 为历史/未砍上界。
3. **FULL_PREFLIGHT_FINAL 文案**：仍写 `VERSIONS: PARTIAL(commit pending)`/`clean tag: PENDING` 等旧状态（实际 VERSIONS 已 pin rl-v23.7、tag 已打）；gate 重跑 PASS 后需同步更新为 v2.3.7 实际状态，且不得沿用 v2.3.6 gate 证据句。
4. **DPO band pairs 文件为 server-only**：本地 `data/processed` 无 `dpo_pairs_06b_band.jsonl`，VERSIONS 记 rows=503/sha=0866…；gate 重跑会使用该文件，重跑后 gate versions 必须记录同一 sha；full 启动前 server `sha256sum` 核对。
5. **DAPO/DPO/PPO/GRPO 的结论边界**（task-69/70 已出报告，持续引用）：DAPO 四机制“已实现”≠“均有效”（DS shaped-reward/ batch=1/ max_attempts 边界；token-level 可能 no-op；clip-higher gate 低触发）；DPO replay/best vs PPO/GRPO final；PPO 500 近似 equal-token、D1 弱时只作 baseline；B_band 结论限 band 内；pass@8 本次不做。
6. **DAPO gate 判据/证据**：gate 重跑后需保留 `dapo:token_level/overlong_shaping/batch_filled/KL=0` 检查，并确认 DAPO record 的 overlong/EOS 计数与新 run 一致；不得仅凭 config flag。
7. **E-once / E marker**：full 后 E 只能评一次；当前 E marker 未触发；gate PASS 后 full 前确认 marker 路径/空目录。

---

## 4. task-78 后续触发清单（每个 milestone 重复）

| 触发 | 二次确认内容 |
|---|---|
| v2.3.7 gate 重跑 PASS/FAIL | 新 decision 40 checks、四方法新鲜 records、DPO pairs=503/sha0866、DPO dev 512、DAPO 机制字段；gate versions GATE_COMMIT=9d1bec6/GATE_TAG=rl-v23.7/pairs sha/B_band sha/config_sha/git_dirty=0；runs_index 对齐；旧 v2.3.6 PASS 已移出 canonical 并归档；FAIL 证据保留；full guard 强化可拒绝 stale PASS；FAIL 则 full 继续不放行。 |
| final sign-off / v2.3.7 tag 更新 | VERSIONS/CURRENT_STATUS/FULL_PREFLIGHT_FINAL 与真实状态一致；预算单表 ≤100h；final sign-off 记录 + 用户 full 授权；工作区 clean/tag。 |
| full 启动 | 从 clean tag、只跑 gate PASS 方法；E 只评一次；主方法 2 seed、控制 1 seed、LOO 1 seed；17 runs；equal-token ledger；HF-only/no-pass@8；记录 actual tokens/steps/wall-clock。 |
| full 结果 | primary=DAPO vs GRPO 的 E pass@1（benchmark-macro、4 bench、paired 10k CI、2 seed mean/min/max、MDE 1.5pp）；业务=DAPO vs SFT K12 coverage（E_business 500、paired CI/MDE 2pp）；E 只评一次；技术/业务冲突并列；negative/no-op 如实；四机制不写“均有效”；PPO baseline、DPO replay/best、B_band、K12 proxy、2seed/1seed 边界写清。 |
| 新重大版本 | FROZEN/current/PREREG/预算/工件/证据/结论边界/clean tag 全套。 |

---

## 5. 限制

1. 只读评审；未跑 GPU/训练/gate/C；未启动 full。
2. 服务器 `/workspace` 不可达：gate 重跑实时状态、server 数据 sha、GPU 空闲等依赖 Lead/工件回传；本地只核仓库工件与代码/文档。
3. 未独立运行 pytest（本机无 torch）；`check_links.py` PASS、静态语法已核。
4. 本报告只新增本文件；task-78 保持 in_progress，直至项目最终 sign-off。
