# v2.3.5 gate 判据修订二次确认 / 会签（auditor3，task-68）

- 评审人：**auditor3**（独立二次确认；只读；**未跑 GPU、未训练、未启动 gate/full**）
- 时间：2026-12-03 11:46（Asia/Shanghai）
- 快照：`HEAD = 2f416f4`（`docs(rl): v2.3.5 gate amendment final artifacts`）；**annotated tag `rl-v23.5` → 2f416f4**（`git cat-file -p rl-v23.5` 首行 object=2f416f4，已核）；`2f416f4` 含 amendment、check_gate/configs 修订、FAIL 归档。
- 工作树：代码/配置/文档相对 tag 无改动；仅有 2 个**其它评审会签文件** untracked（`reviews/architecture_countersign_20261203-1143_v235_gate_rerun_allow.md`、`reviews/audit_20261203-1150_v235_gate_final.md`）；服务端重跑应以 `rl-v23.5` clean checkout 为准。
- 依据：gate FAIL 原始归档 `reviews/gate_fail_20261203/`（decision/summary/versions/run log + 四方法 train_record）、`GATE_CRITERIA_AMENDMENT_20261203.md`、`PREREG §10.5/§4/§7`、`check_gate.py`、`dpo_06b_*` configs、`eval_c_after_gate.sh`、`run_rl_full.sh` C guard。

---

## 0. 结论

> **通过（会签：auditor3）。P0 = 0，允许按 v2.3.5 修订只重跑一次完整四方法 gate；gate PASS 后补 C（C 不参与 gate 判据）；当前未执行、不跑 GPU。**
> 附 P1/P2 执行纪律（不阻断本轮会签，full/报告前处理）见 §3。

| 维度 | 评分 | 理由 |
|---|---|---|
| 合理性 | **4.5/5** | DPO dev 是口径 bug 修复；KL/clipfrac 下限在 40 步/lr5e-6 下不是“未学习”的有效判据；PPO 只作 baseline；C 独立补测。 |
| 完整性 | **4.0/5** | 修订已代码化+文档化+tag 冻结；FAIL 原始证据归档；CLA 一致（上界/其他硬检查保留）。扣分在 PREREG §4/§7 残留旧表述与尾项记录。 |
| 创新性 | **2.5/5** | 不变。 |
| 可行性 | **4.5/5** | gate 重跑约 4–6h（DPO dev 512 略增）；C batch4/fallback2/7200 目标 2h；预算内。 |
| **综合** | **4.0/5** | **通过（会签）；gate 重跑纪律与 P1 记录见下。** |

---

## 1. 逐项独立核验（v2.3.5 实现，非仅看评审报告）

| # | 要求 | 结论 | 证据（已核当前树） |
|---|---|---|---|
| 1 | DPO dev 256→512 | ✅ | `dpo_06b_gate.yaml:22` `dev_max_new_tokens: 512`；`dpo_06b_full.yaml:22` 同为 512（full 同口径，合理）；gate DPO 检查用 `best_dev_acc`（`check_gate.py:48-52`），重跑会重选 best。 |
| 2 | KL/clipfrac 下限转诊断 | ✅ | `check_gate.py:62-65`：GRPO 硬检查只剩 `kl<=0.1`/`clipfrac<=0.5`，下限为 `*_lower_diagnostic`（pass=True）；`:73-76` PPO 同；reward>0.1/EOS>0.05/zero-var/NaN/DPO dev/DAPO 全部保留。 |
| 3 | PPO gate 不要求超 SFT | ✅ | `check_gate.py` PPO 检查无 SFT 比较（唯一 `a2_sft_D` 使用在 DPO `best_dev_acc>=sft-2pp:52`）；PPO 仅 reward/EOS/KL 上界/clipfrac 上界/value-loss-or-EV/NaN。 |
| 4 | C batch4/fallback2/timeout7200 | ✅ | `eval_c_after_gate.sh:20-34`：`run_c 4` → 失败重试 `run_c 2`；`:22` `timeout 7200`；`:27` 保留 `--verify-timeout 10`；脚本等待 `run_rl_gate.sh` 退出 +30s，不抢 gate GPU。 |
| 5 | FAIL 原始工件归档 | ✅ | `reviews/gate_fail_20261203/` 8 文件：`gate_decision.json`（decision=FAIL，保留 4 个失败 check）、`gate_summary.json`（含 5 个 eval pass@1）、`versions.json`、`run_rl_gate.log`（46KB）、四方法 `train_record.json`。 |
| 6 | 修订冻结 + clean tag | ✅ | amendment 在 `37a7875` 提交；`rl-v23.5` annotated → `2f416f4`（=HEAD）；`git status` 代码/文档 clean（仅 2 个他方会签 reviews untracked）；`check_links.py` PASS；63 py `ast.parse` 通过；5 runner `bash -n` 通过。 |
| 7 | 文档同步 | ⚠️ 基本 | FROZEN 2026-12-03 变更记录含 v2.3.5（`:62`）；current v2.3 §16；PREREG §10.5。**残留 P1**：PREREG §4 gate 表仍写旧区间 `[0.001,0.1]/[0.02,0.5]`（`:64,66`），与 §10.5 冲突；§7 `D1<SFT−3` 未与 PPO D1=0.12 说明关系。 |
| 8 | 重跑/ full 顺序 | ✅ | `run_rl_full.sh:27-28` C guard（C 文件非空才允许 full）；`start_full_after_c.sh` 同时检查 C marker 与 `gate_decision=PASS`；amendment §3 规定全四方法一次重跑。 |

**FAIL 原始结论（已归档、与诊断一致）**：`dpo:best_dev_acc` 0.0867 < 0.1533；`grpo:kl` 0.000819；`grpo:clipfrac` 0.00179；`ppo:clipfrac` 0.00172；D1：SFT 0.1733 / DPO 0.2133 / GRPO 0.2200 / PPO 0.1200 / DAPO 0.1933。DAPO 全项通过（reward 0.335/zero_var 0.0125/batch_filled 1.0/overlong_eos 146/KL=0）。

---

## 2. 修订本身是否合规（独立判断）

- **DPO dev 256→512**：口径 bug 修复，非放宽模型能力。证据：dev EOS 仅 0.0867、avg_len≈250.7（≈256 cap）；同一 best adapter 在 512 D1 eval=0.2133。重选 best 并重跑 gate 合理。✅
- **KL/clipfrac 下限→诊断**：低 KL/clipfrac 表示“更新小/未大量越界”，不等于“没学到”；上界（KL≤0.1/clipfrac≤0.5）、reward>0.1、EOS>0.05、zero-var、NaN 全保留；GRPO D1 0.22>SFT 0.173、reward 0.319、EOS 1.0 支持“在学”。作为 gate-only 修订可接受。✅（附后文 P1 记录要求）
- **PPO gate 不要求超 SFT**：gate 目的=链路/稳定性（PREREG §4:68“不判断方法优于 SFT”）；PPO 作为 full baseline，D1 0.12<SFT 只作诊断，不能写成“学会/优于 SFT”。✅（与 §7 的措辞关系见 P1-2）
- **C batch4/fallback2/7200**：独立补测、不参与 gate；batch4（OOM→2）+7200 可覆盖 300 题（诊断实测 batch1 约 25s/题；batch2 预计 <7200s），失败则 full 保持阻断，合理。✅
- **防止“看结果放宽阈值”的流程保障**：FAIL 已归档 → 修订写入 amendment/PREREG §10.5/FROZEN/current → clean tag rl-v23.5 → 只重跑一次 → 报告须列原始 FAIL→修订→新结果。满足程序性要求；**但重跑后不得再改判据**（除实现 bug+新会签）。

---

## 3. 剩余 P1/P2（不阻断本次会签；gate 执行前/ full 前处理）

1. **PREREG §4 gate 表与 §10.5 并存旧判据**：§4:64/66 仍写 KL∈[0.001,0.1]、clipfrac∈[0.02,0.5]；建议把 §4 表标注“由 §10.5 v2.3.5 更新”或直接更新表格（防重跑后被指“判据不一致”）。
2. **PREREG §7 停止条件与 PPO D1 的关系**：§7:104 仍写“D1 dev pass@1 低于 SFT 基线−3”为停止条件；PPO gate D1=0.12 < SFT−3=0.1433。§10.5 已写“PPO 不在 gate 要求超过 SFT”，但未逐字澄清 §7 在 gate 阶段对 PPO baseline 的适用性。建议 gate 报告/full 前补一句（“gate 的 PPO D1 仅诊断；§7 的 D1−3 停止条件适用于 full/主方法训练或需专门评估”），并在报告中单列 PPO D1。
3. **重跑 provenance**：FAIL 归档 `versions.json.git_commit="unknown"`（服务器树可能无 .git）→ 重跑后 gate versions 仍可能 unknown。建议重跑时通过 env/文件记录 `rl-v23.5 / 2f416f4`（如 `GATE_COMMIT=2f416f4` 或先 checkout tag 再跑），并在 gate_decision/报告注明。
4. **PPO-D1 诊断字段**：`check_gate` 已加 KL/clipfrac 诊断，但未加 PPO-D1 diagnostic（PPO D1 仅在 `gate_summary.evals.ppo_D`）；建议加一条 `ppo:d1_vs_sft_diagnostic`（pass=True）或在 gate 报告中固定单列。
5. **一次重跑的执行纪律**：无代码级 attempt guard；建议使用新的 `RL_GATE_OUT`（如 `/workspace/outputs/rl_fix_v235`）避免旧 artifacts 混入，并记录“时间/tag/命令/全四方法/是否已存在旧 FAIL”；
6. **C 脚本小问题**：`eval_c_after_gate.sh:3` 注释仍写“batch=1 降低再次卡住概率”（实现已是 batch4）；脚本在 gate 进程结束即运行（gate FAIL 时也会跑，浪费 ~1–2h），可在开头加 gate_decision=PASS 检查（非必须）。
7. **FAIL 归档完整性（P2）**：已归档 decision/summary/versions/log/4 records；`band_stats.json` 与 D eval JSON 未归档（summary 已含 eval pass@1），如需完整重算可补。
8. **四方会签记录（流程）**：仓库已有 auditor（`audit_20261203-1150`）与 architect（`architecture_countersign_20261203-1143`）会签；auditor2 的 v2.3.5 专项会签未在仓库出现，若流程要求“四方”，请 lead 补齐/记录。
9. **本快照 2 个 untracked 评审会签文件**：不影响服务器 clean tag 重跑；如需本地 clean，提交或忽略。
10. **gate 重跑预算**：DPO dev 512 增加 dev 评测时长（5×150×~512 tokens×4 次 dev），仍在 gate 4–6h 量级；重跑后按实测更新。

---

## 4. 是否允许重跑 gate / C

- **允许按 v2.3.5 只重跑一次完整四方法 gate（DPO/GRPO/PPO/DAPO）**：必须以 `rl-v23.5` clean checkout/新 `RL_GATE_OUT` 运行；禁止只重跑 DPO/拼接旧结果/多次重跑挑结果；重跑后报告同时列原始 FAIL 与修订后结果。
- **允许 gate PASS 后补 C**：`eval_c_after_gate.sh`（batch4→fallback2，7200s，verify-timeout 10）；C 不参与 gate 判据，但 C 失败会由 `run_rl_full.sh` C guard 阻断 full。
- **full**：仍需 gate PASS + C 文件非空 + final sign-off；full 前 P1 清单（pass@8 强制、预算/17 runs 文档、VERSIONS 服务器 sha、collector full/LOO 索引、E marker、equal-token 等）按既有记录推进。
- 当前**未执行**任何 gate/C/GPU 操作；本报告仅为会签。

---

## 5. 限制

1. 只读本地快照（HEAD 2f416f4 / tag rl-v23.5）；未跑 GPU/训练/gate/C；服务器 `/workspace` 不可达。
2. **未运行 pytest**（本机可用 Python 无 torch）；以 63 py `ast.parse`、5 runner `bash -n`、`check_links.py PASS`、静态 diff 核验替代；architect 记录 212 tests 通过（未独立复跑）。
3. FAIL 归档 `versions.json.git_commit=unknown`，无法从证据判定 gate FAIL 实际运行 commit；建议重跑补 provenance（P1-3）。
4. 本报告只新增本文件，不修改项目代码/配置/数据。
