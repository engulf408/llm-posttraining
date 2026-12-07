# task-81 工程架构联合评审（架构视角，2026-12-07）

- 评审人：项目架构师 / architect（task-77 持续工件职责；**只读**、未跑 GPU、未改代码/数据/PPT）
- 快照：`HEAD=b15e865`；worktree **dirty**（旧 PPT 删除、`run_after_safe_holdout.sh` 修改、`run_after_holdout.sh` untracked、PPT v2 临时锁文件 untracked）。
- 评审对象：目录/模块化、scripts 可复现性、repro 包、data/results/PPT 工件边界、旧/新命名、monitoring/恢复、verifier 修复的工程价值；结论有效性参考 `FINAL_RESULTS_SUMMARY_20261207`、`FINAL_REPORT`、`DECISION_MEMO`、`TRANSFER_ANALYSIS`、`repro/`、`ppt_v2/`、`reviews/evidence/final_results_20261207/`。

## 结论：**有条件通过（工程方向/结论可用；交付冻结与 repro 一致性还有 P0）**

实际实验结论（E primary null、B_band 内描述性提升、pass@k/abstention/1.7B 边界、PPO invalid）方向成立；verifier 修复和 full-run 恢复是真实工程亮点。但**最终交付树不干净、repro 包自校验失败、E primary 原始 JSON 缺失、final pass@k 由未提交脚本产生**，因此不能按“最终可复现包”签收；修 P0 后可给最终通过。

## P0（交付前必须）

1. **最终树未冻结/不干净**
   - `git status`：旧 PPT 被删除（tracked D）；`run_after_safe_holdout.sh` 修改未提交；`run_after_holdout.sh` 未跟踪；`reports/interview/ppt_v2/~$...pptx` 临时锁文件未跟踪。
   - 影响：final 结果用的 pass@k/heldout 逻辑可能来自未提交脚本；交付压缩包/commit 与本地结果不一致。
   - 要求：提交/清理所有 final 脚本与 PPT 变更；删除/忽略 Office 锁文件；重新出 clean tree，记录 final commit。

2. **repro 包自校验失败**
   - `repro/MANIFEST.json` 实测 44 项：42 OK，**1 missing（旧 PPT `reports/ppt/项目2_..._20261206.pptx`）**，**1 hash mismatch（`7DAY_IMPROVEMENT_PLAN.md`：5566 vs 实 5572 bytes）**。
   - `repro/README.md:107` 仍指向已删除的旧 PPT；`PPT_V2_PLAN.md:4` 仍写“旧版 v1 保留在 reports/ppt”，与实际不一致。
   - 要求：统一 PPT 边界（保留旧版→恢复并 commit；否则删除引用并归档）；最终用脚本重新生成 MANIFEST（不能手工过期）；README 加 `repro/MANIFEST` 校验命令。

3. **E primary 原始结果 JSON 不在 repro/最终 results 目录**
   - `FINAL_REPORT_20261207.md` §8 写“结果 JSON 见 `reviews/evidence/final_results_20261207/`”；但该目录只有 held-out/pass@k/abstention/1.7B 等 19 个文件，**没有 E 四 benchmark 各 arm 的逐样本/逐 benchmark JSON**；E macro 39.65/40.84 只能追到 `FULL_RESULTS_TABLE_20261206.md`/PPT，无法按 JSON 独立复算。
   - 要求：把 E primary 原始 eval JSON（或至少 per-benchmark per-arm JSON + aggregate）纳入 results/repro 并在 FINAL_REPORT 指向；否则 E primary 的“结果 JSON 可核”不成立。

4. **final pass@k/held-out 与 committed 脚本不一致**
   - 最终 `passk_e_math500_*.json` 的 `rows=250`；但 committed `run_final_secondary.sh` 的 pass@k **没有 `--limit 250`**；实际带 `--limit 250` 的是**未提交修改**的 `run_after_safe_holdout.sh`（timeout 7200→5400 也改了）。
   - 影响：按 repro 包/已提交脚本重跑会跑 500 条，得到不同 pass@k，不能复现最终表。
   - 要求：固定一个 canonical final-secondary runner（含 limit/timeout/verifier-subprocess），提交并纳入 MANIFEST；旧的 `run_after_holdout.sh` 归档/删除。

5. **PPT 旧/新边界与 repro 引用冲突**
   - 旧 deck 被删除但 `repro/README`、`repro/MANIFEST`、`PPT_V2_PLAN` 均引用旧路径；新 `ppt_v2/...v2_20261207.pptx` 已 tracked。
   - 要求：二选一——旧版恢复并标 archive（repro 可保留 hash），或删除旧引用并更新 README/MANIFEST/PLAN/INDEX；PPT 只保留一个“final”入口。

## P1（应在 final 前或面试前）

1. **scripts 可复现性尚非一键**：全链路脚本多为 `/workspace` 服务器路径；repro README 混用 Windows 绝对路径 + 服务器 `/workspace`；无 `pyproject.toml`/`requirements`/conda lock；无环境版本清单。建议加 `repro/ENV.md`/lock + 变量化路径 + 一条“server full chain”命令。
2. **repro 包缺少 full 训练入口**：README 只有单模型 eval/pass@k/1.7B，未列 gate/full 训练 runner（`run_rl_gate.sh`/`run_rl_full.sh`/resume）与 gate contract；复现包只能复现 supplement，不能复现 E primary 生成过程。
3. **verifier 修复的测试/覆盖不足**：`eval_bench.py --verify-subprocess` 是好工程，但 `tests/` 没有针对 subprocess 隔离/超时/病态样本的回归测试；`eval_passk.py` 仍只用 SIGALRM，没有使用 subprocess 隔离（pass@k 仍有 sympy 卡死面）。建议补单测/集成测试，并把 passk 也切到 safe verifier。
4. **results 目录边界**：核心原始结果放在 `reviews/final/...`（审计目录），而 `results/aggregated` 只部分使用；建议明确“raw results → results/；final audit → reviews/final”边界，并在 INDEX 写清。
5. **1.7B 证据命名/日志**：`dapo_E_math500.json`/`grpo_E_math500.json` 实际是 1.7B，但文件名不带 scale；`run_scale17b.log` 为 0 字节。建议改 `*_17b_*` 命名并保留 non-empty run log。
6. **历史报告状态冲突**：`FULL_RESULTS_AND_DATASETS_20261206` 仍写“abstention未完成/B_band运行中/pass@k排队”，与 12/07 final 矛盾；应标 superseded 或移 archive，避免面试官看到旧状态。
7. **监控/恢复脚本是 ad hoc**：full hang→kill→resume、holdout→passk 链条由多个 untracked/modified 脚本拼接；虽然恢复成功，但应固化为 `scripts/recover/` 并纳入 MANIFEST（这也是工程亮点，需可复现）。
8. **PPT 锁文件/生成脚本**：`~$*.pptx` untracked 未 ignore；`build_ppt_v2.py` 120KB tracked 但缺“渲染检查”自动命令/依赖说明。

## P2

1. 根目录 `PROJECT_STRUCTURE.md`/README 未把 `repro/`、`ppt_v2/`、`final_results_20261207/` 作为交付入口列在一级索引；面试前应更新 README 的“先看什么”。
2. 66 个 scripts 中若干一次性脚本（`run_after_holdout`、`diagnose_*`、`run_extra_resume`）缺 `scripts/README` 状态标签（current/legacy/archive）；建议归档旧脚本。
3. 命名仍有 `E`/`B_band` 简写在最终报告中；数据命名 v3 已通过，但 final report 可统一加 canonical 括号，避免新老读者混淆。
4. `.idea/.run/.pytest_cache` 等本地目录存在（已 ignored）；打包交付前确认未带。
5. PPT 页数/数字一致性已有 `PPT_V2_RENDER_CHECK`，建议把该检查脚本化（自动比对 final JSON 数字）。
6. 报告/JSON 的 E primary 聚合函数应放 `scripts/aggregate_*` 并可一键复算，避免只靠手工表格。

## 结论有效性抽查

| 结论 | 证据 | 判断 |
|---|---|---|
| E primary：DAPO vs GRPO -0.22pp，不显著 | `FULL_RESULTS_TABLE_20261206`/FINAL_REPORT/PPT 数字一致；**无 E primary 原始 JSON** | 方向可信，traceability P0 |
| DAPO vs SFT +1.28pp，CI [-0.32,+2.88] | 同上 | 数字一致；未超 MDE 1.5pp，边界正确 |
| B_band held-out：SFT18.63/GRPO21.81/DAPO24.26 | `band_holdout_*_safe.json`/grpo42/43/sft tracked；DAPO s42 1 timeout 按错误 | 可复算，描述性结论成立 |
| pass@k 无优势 | `passk_e_math500_*.json` tracked，rows=250 | 数据可核；但 final limit 由未提交脚本产生（P0） |
| abstention：DAPO wrong-accept 8.5% 更差 | `*_k12.json` tracked；K12⊂A6、E_business⊂E 边界已在数据文档声明 | 结论边界正确 |
| 1.7B：DAPO+1.4pp 单 seed/100步 | `sft17_E_math500`/`dapo_E_math500`/`grpo_E_math500`（实际 1.7B）tracked | 数字可核；文件名歧义 P1 |
| PPO invalid | full alert/resume/partial logs；PPO 不进结论 | 处理正确、未 overclaim |
| verifier 修复不是模型提升 | `VERIFIER_SUBPROCESS_FIX` 明确边界；timeout 计数不隐藏 | 工程价值成立 |

## Monitoring / 恢复

- 优点：PPO s42 退化/SOP、s43 step312 挂死检测（3h+ 无进展/GPU0）、partial log 保存、kill 后 resume 只跑缺失 arm、保留 launch tag/PID/incident 记录；这是真实可讲的生产级排障流程。
- 不足：恢复脚本未提交/未纳入 repro；holdout/passk 链条用 `pgrep` 等 ad hoc 编排；最终结果依赖这些脚本（见 P0-4）。

## Verifier 修复的工程价值

- **定位**：不是模型慢，是 sympy/math_verify 对病态 LaTeX 无硬超时；SIGALRM 无法打断。
- **修复**：per-pred `verify_one.py` 子进程 + `timeout` kill，返回 `verify_timeout=True`；主评测不卡死；204/204 完成；timeout 样本按错误计入、不隐藏。
- **价值**：可复现地隔离病态输入，评测基础设施从“会永久卡死”变为“有界失败”；这是比涨点更硬的工程能力证明。
- **缺口**：无专门回归测试；pass@k 仍用 SIGALRM 未接 subprocess；5s timeout 是经验值，需在 repro/env 中固定并说明。

## 面试时最能证明工程能力的 3 个点

1. **病态 verifier 的根因定位 + 子进程硬超时隔离**  
   讲清 faulthandler 定位 sympy 卡死、SIGALRM 无效、subprocess per-pred kill、timeout 计错、204 条完整重跑；强调“修的是评测基础设施，不是模型效果”。

2. **full-run 监控、kill/resume 与证据保全**  
   PPO s43 step312 无进展/GPU0 的发现、partial log 落盘、kill 原 full、resume 只跑 GRPO/KL0/DAPO s43、保留 launch tag/PID/incident 与 server-only 数据根；说明有 observability、故障隔离、可恢复性。

3. **“可复现评测 + no-go 决策”闭环**  
   gate contract/clean tag、E once、primary 2seed CI/MDE、held-out/pass@k/abstention/1.7B 边界、PPO invalid、最终“不建议上线”的 decision memo；用负结果证明实验纪律而非只讲涨点。  
   **面试前需先修 P0-2/P0-3/P0-4**，否则“可复现”会被 repro/JSON 缺口反噬。

## Verdict

**有条件通过。** 工程架构方向正确，verifier/恢复/结论边界是强项；但 final 交付当前有 5 个 P0（树未冻结、repro 自校验失败、E primary 原始 JSON 缺失、final secondary 脚本未提交、PPT 旧/新引用冲突）。修完后可给最终通过；实验结论本身不需要改。本轮只读、未跑 GPU、未改代码/数据/PPT。
