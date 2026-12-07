# task-81 HR / 面试视角联合评审（2026-12-07）

- 评审人：HR / 面试官视角（`hr-interviewer`；**只读**，未跑 GPU，未改代码/数据/PPT）
- 对象：项目 2 最终交付（`FINAL_RESULTS_SUMMARY_20261207`、`FINAL_REPORT_20261207`、`DECISION_MEMO_20261207`、`TRANSFER_ANALYSIS_20261207`、`repro/`、`ppt_v2/`、`7DAY_IMPROVEMENT_PLAN`、`reviews/evidence/final_results_20261207/`）
- 独立核对：`aggregate_v23.json`、`primary_dapo_vs_grpo_*.json`、held-out/pass@k/k12 JSON、`repro/MANIFEST.json`（逐项 path/sha256 校验）、PPT v2（python-pptx 重新打开：18 页、notes 204–409 字）。
- 本报告只补充**招聘/面试视角**的增量发现；技术 P0 与 auditor/auditor2/architect 的报告并行，不替代其审计。

## 0. 总判断（先给 verdict）

| 维度 | 判断 | 一句话 |
|---|---|---|
| 工程架构（复现/模块化/可维护） | **有条件通过（B+）** | 模块化与可追踪性明显高于平均；但 server-only、repro 自校验失败、交付树未冻结拉低可维护性 |
| 实际结论（null + 分布内信号） | **有条件成立** | E primary null 方向正确；但 **1 个事实数字错误影响“容量”论证**、held-out 来源未闭环、LOO 未进最终报告 |
| PPT v2 | **A-（修后 A）** | 叙事/证据/边界强于 95% 学生 deck；但有 1 个事实错误、18/19 页错位、10 分钟讲 18 页偏密 |
| 简历/面试展示 | **材料强，需重包装** | 负结果叙事是稀缺优势；当前若直接投/上台，会被 P0 问题打穿“严谨”人设 |
| **最终 verdict** | **作为面试作品：有条件可推** | **修完 P0 可推（工程/评测/SFT 向可强推；纯 RL 研究岗仍不足）**；不修 P0 不建议投 |

## 1. 工程架构评审

### 1.1 做得好的

- **分层清楚**：`src/`（训练/评测/verifier/RL utils，17 个模块）↔ `configs/{local,server}`（55 个 YAML）↔ `scripts/`（66 个编排/评测）↔ `tests/`（6 文件 59 个 test 函数）↔ `data/manifests + data_aliases + check_data_naming.py` ↔ `repro/`；职责边界比多数学生项目清楚。
- **可追踪设计**：题级互斥数据 + canonical 命名/alias + DATA_CARD + manifests + gate contract + `versions/runs_index` + `repro/MANIFEST.json`（覆盖 44 个交付文件）；这是“给另一个工程师看”的思路。
- **可复现的生成物**：PPT v2 由 `build_ppt_v2.py` 生成并做数字断言/重新打开校验；figures 有独立生成脚本。
- **工程修复是真亮点**：`verify_one.py + eval_bench --verify-subprocess` 把 sympy 病态 LaTeX 卡死变成有界失败（204/204 完成，timeout 按错误计入）；full-run 的 hang→kill→resume 也留下了可追溯记录。

### 1.2 可维护性/复现性的硬伤

- **端到端不可复现**：数据（B_band/DPO pairs/held-out）与 adapter/ckpt 均 server-only；README 的“复现”实际只能定位文件、不能在新机器重跑出 E 表。**这不是造假，是“可追踪包”被叫作“复现包”**——面试官问“能复现 40.84 吗”时答“不能全量复现，但能给出 aggregate + 部分 preds”，比含糊要好。
- **repro 自校验失败（我实测）**：`repro/MANIFEST.json` 44 项 → **42 OK / 1 missing / 1 sha mismatch**。missing 是已删除的旧 PPT；mismatch 是 `7DAY_IMPROVEMENT_PLAN.md`（manifest 生成后又被编辑）。`repro/README.md:107` 仍指向旧 `reports/ppt/...20261206.pptx`。
- **交付树未冻结**：`git status` 有旧 PPT 删除（D）、`run_after_safe_holdout.sh` 修改未提交、`run_after_holdout.sh` untracked、PPT 的 `~$...pptx` 锁文件 untracked。**最终结果依赖未提交脚本**（architect P0-4），面试官若看 repo 会觉得“交付物没收口”。
- **文档/结果边界混乱**：核心结果 JSON 放在 `reviews/evidence/final_results_20261207/`（审计目录），`results/` 里不是 canonical 结果；E primary 原始 JSON 不在 repro 包（auditor/architect 已报 P0）。
- **体量失控**：601 tracked files、200 个 md、`reviews/final/` 68 个文件；两个 PPT 版本、多个 12-04 的旧状态文档并存。对面试官来说，“信息量大”会变成“找不到重点”。

**架构 verdict**：方向 B+/A-，当前交付收口 B-；修 P0-3/P0-4 后可给 A-。

## 2. 实际结论评审（null + 分布内信号）

### 2.1 成立、可以写的

- **E primary null 成立**：我核了 `aggregate_v23.json` 与 `primary_dapo_vs_grpo_s42/s43.json`：DAPO macro 40.84 / GRPO 40.62；Δ = GRPO−DAPO = −0.22pp，s42 CI [−1.84,+1.33]、s43 [−1.85,+1.42] 均跨 0；DAPO vs SFT +1.28pp、CI [−0.32,+2.88]，< MDE 1.5pp。**“未观察到显著差异 / bounded null”表述正确**。
- **pass@k**：250 条 secondary，DAPO pass@8 59.2% < GRPO 60.0%，不构成 DAPO 优势——正确。
- **abstention**：DAPO coverage 52.0% / wrong-accept 8.5%，GRPO 55.4% / 6.5%；DAPO 风险—覆盖更差；且校准集 4.4–4.9% → 评测 6.4–8.5% 的偏移被诚实写出——这是加分项。
- **PPO invalid**：不作方法结论、标 protocol deviation——正确。**但**“stop rule 写了却没被 full 编排执行”是工程 P1（见 Q4）。
- **verifier 修复**：定位、修复、边界（不是模型提升）完整——这是简历上最硬的一条。

### 2.2 必须修的结论问题（P0 级）

**（A）57.6% 是一个列错位导致的错误数字，且它支撑的“容量”论证反了。**
- `FULL_RESULTS_TABLE_20261206.md:9-20` 与 `FULL_RESULTS_AND_DATASETS_20261206.md:67-78` 的表头是 `GSM8K | MATH-500 | GSM-Symbolic | LiveMathBench`，但每行值实际顺序是 `GSM8K | GSM-Symbolic | LiveMathBench | MATH-500`。验证：`aggregate_v23.py` 按文件名字典序读取（`..._E_gsm8k` → `..._E_gsmsymbolic` → `..._E_livemathbench` → `..._E_math500`），其 values 顺序与表内每行数字逐项一致；且用已知 A2 P5 per-benchmark（MATH-500≈34.8、GSM-Sym≈57.8、LiveMath≈8.0）与 `SFT_3SEED_RESULTS` 的 seed43/44 值（GSM-Sym≈57.5、LiveMath 6.5、MATH 32.1）对齐，只有把 55.0/6.5/35.0 分别读作 GSM-Sym/LiveMath/MATH-500 才自洽。
- 后果 1：DAPO s42 的 **MATH-500 实际是 34.8%**（s43 36.6%），不是 57.6%（57.6% 是 GSM-Symbolic）。
- 后果 2：`FINAL_RESULTS_SUMMARY:107`、`DECISION_MEMO:116`、`INTERVIEW_QA Q2`、`PPT S14`/`PPT_V2_PLAN:209-213`/`PPT_V2_FIGURE_PLAN:18,106-108` 都用 “0.6B DAPO E_math500 57.6% > 1.7B 52.4%” 来反驳“容量”。**按正确数字，0.6B DAPO E_math500≈34.8%，1.7B DAPO 52.4% 反而更高，方向是支持“容量”的**；正确写法只能是“1.7B 只有方向性（单 seed/100 步），不能证明容量是唯一原因”，不能用 0.6B 反例。
- 这是**面试官最容易一击致命**的地方：一旦他打开你的数据表对照，57.6 对不上，“严谨”人设就没了。

**（B）B_band held-out 204 的 provenance 未闭环（auditor2 P0）。**
`data_aliases.json` 的 `D-RL-EVAL-BHOLDOUT` 仍是 `rows: null / status: planned/not_used_yet / server_only`，`RL_DATA_SPLIT_MANIFEST.md:81-86` 明确“使用前必须补与 B/B_band 的题级重叠（目标 0），否则不得用于 held-out 结论”。**面试被问“这 204 条和训练集 overlap 是多少、怎么保证没训过”时，当前答不实**。修：补 canonical manifest（rows/sha/derived_from/overlap=0/split seed/status），或统一改名 “B_band-distribution diagnostic” 并降级，不要把 +5.63pp 当泛化证据。

**（C）LOO 结果已跑但没进最终报告，且“MATH-500 差距异常大”的 caveat 同样来自列错位。**
`reviews/evidence/full_monitoring/20261206_loo/` 有 4 个 LOO 臂（GSM8K/MATH-500）结果：no_ds 61.71/32.2、no_clip 62.32/34.4、no_token 58.61/36.2、no_overlong 63.99/35.2；对照应是 DAPO s42 的 63.31/**34.8**。按正确基线，**MATH-500 差异并不大**（32.2~36.2 vs 34.8），“异常大所以不解释”不成立；GSM8K 上 no_token −4.7pp、no_ds −1.6pp 是单 seed 方向性信号，其余接近 no-op（与审计预判一致）。**当前 final report 完全没写 LOO ⇒ RQ2（机制归因）在最终交付里等于未回答**；面试官问“DAPO 四机制到底哪个有用”时，你其实有数据但没写。

**（D）E primary 原始 JSON 缺失（auditor/architect P0）。**
`reviews/evidence/final_results_20261207/` 只有部分 E_math500、held-out、passk、k12；没有 7 臂 × 4 benchmark 的 E 原始 JSON，E macro 只能追到表格/PPT。**面试官说“打开 JSON 给我看 40.84”时，当前只能打开 aggregate + 部分文件**——需要补档或明确“server-only，已归档 aggregate”。

**（E）符号/estimand 必须写清（auditor P1）。**
`FINAL_RESULTS_SUMMARY:21` 写 “DAPO vs GRPO -0.22pp”，但表里 DAPO 40.84 > GRPO 40.62；这是 `Δ=GRPO−DAPO`（负值= DAPO 更好），报告必须显式写方向。同理 DAPO vs SFT 表差 1.19 vs paired +1.28（paired benchmark-macro 与表差不同），面试会问“到底哪个数对”——要写清 estimand/聚合公式。

### 2.3 结论收窄建议

把“5 个证据”收成 **“1 个 primary null + 2 个描述性诊断 + 1 个工程修复”**：
- 主：E primary DAPO vs GRPO 不显著；DAPO vs SFT +1.28pp 未达 MDE；no-go。
- 诊断：B_band 分布内 +5.63pp（provenance 修好前只能写 “diagnostic”）；abstention 风险—覆盖更差；pass@k 无优势；1.7B 仅方向性（**去掉 57.6 反例**）。
- 工程：verifier 子进程硬超时 + full 恢复。
- **不要写**：DAPO 显著/泛化/容量是唯一原因/held-out 提升 = E 提升。

**结论 verdict**：方向成立、表述克制，但需 2.2（A）（B）（C）（D）修完才能签“最终交付”；主结论不因修数字而翻转。

## 3. PPT v2 评审

### 3.1 强项（明显高于平均）

- 18 页、16:9；**每页有标题 + 一句话结论 + speaker notes（204–409 字）**；共 9 张图/15 个表；`PPT_V2_RENDER_CHECK` 有 18/18 PNG 导出与 11 项排版修复记录——不是“生成完就交”。
- 叙事是“问题 → 设计 → 证据 → 归因 → 边界 → 决策”，每页有“这张图说明/不能说明”；S2 结论卡、S5 证据地图、S17 归因总表、S18 决策与“不接受方案”都适合面试。
- 明确“不能写”清单（S2/S17），比普通学生 deck 的“只报涨点”更成熟；对后训练/RL 岗是加分。

### 3.2 问题

- **事实错误**：S14 “0.6B DAPO E_math500 57.6% 仍高于 1.7B 52.4%” → 按上述列错位应改为 34.8/36.6；这一页的“容量”归因要重写（正确方向是 1.7B 更高但证据弱，不能证明也不能反驳容量）。
- **讲稿与 deck 不同步**：deck 18 页，`PPT_TALK_SCRIPT.md` 按 19 页写（最后引用 Slide 19），`7DAY_IMPROVEMENT_PLAN.md:17/192` 也写 19 页；讲稿 6:10–7:00 讲 LOO（“Slide 12–13”），但 deck S12/S13 是 pass@k/abstention，**LOO 没有对应页**。现场会“讲稿说第 13 页，屏幕在第 12 页”。
- **10 分钟讲 18 页偏密**（平均 33 秒/页，S9 表格 11 行 8.7pt）；投影/共享屏幕时小字不可读，面试官会走神。
- **个人贡献页太虚**：S18 只有一行“我负责……”，没有文件/commit/可现场演示的证据；repo 里 `TEAM.md`、`docs/agents/PPT_AGENT_PROMPT.md`、50+ 审计会触发“哪些是你亲手做的”追问。

### 3.3 修改建议（面试前）

1. 修 S14 数字与“容量”表述（与 P0-A 同步）。
2. 讲稿对齐 18 页；要么补 S12.5 LOO 页（推荐，RQ2 需要），要么把 LOO 从讲稿删掉；把 `7DAY_IMPROVEMENT_PLAN` 的 19 页改 18/19 一致。
3. 做 **12 页 live cut**（S1/S2/S3/S4/S8/S9/S10/S11/S15/S16/S17/S18），其余放 appendix；10 分钟只讲 live cut，30 分钟再用全量。
4. S18 加“个人贡献证据”：文件/commit/verifier 修复前后 96→204 的日志、gate 46/0 工件；准备 30 秒 live walkthrough（打开 `verify_one.py` 或 `gate_decision.json`）。
5. 讲稿中“−0.22pp”必须带方向：`Δ = GRPO − DAPO`（负值 = DAPO 略高，不显著）；S2 的“95% CI 跨 0”改成“两 seed 各自 95% CI 均跨 0”。

**PPT verdict**：A-；修 3.2 的 1/2/3 后 A。

## 4. 简历 / 面试展示（HR 视角）

### 4.1 90 秒 pitch（可直接背）

> “我在 Qwen3-0.6B/1.7B 上完整跑了一条后训练实验链：数据题级互斥、SFT 选型、DPO/PPO/GRPO/DAPO 同分布比较、E 四个 benchmark 只评一次；预注册 MDE 1.5pp + paired bootstrap，主方法 2 seed。
> 主结论是**负结果**：DAPO vs GRPO 2-seed 均值 −0.22pp，两个 seed 的 95% CI 都跨 0；DAPO vs SFT +1.28pp，未达 MDE；训练分布内 held-out 有 +5.63pp 的描述性提升，但在 E 上没有观察到可检测迁移；PPO 因协议偏离标 invalid，不写“PPO 方法失败”。
> 我交付的是三样东西：一个**不上线 DAPO 的 no-go 决策**、一套可核对的评测/数据证据包、以及一个**工程修复**——定位 sympy/math_verify 对病态 LaTeX 无硬超时导致评测卡死，改成子进程硬超时，204 条 held-out 从 96/204 卡死跑到 204/204，timeout 按错误计入。
> 一句话：这个项目证明我能把 RL 实验做严谨、把 null 讲清楚，而不是只报一个涨点。”

（30 秒版：删掉 held-out/PPO 细节，只留 E null + no-go + verifier 修复。）

### 4.2 三条简历 bullet（已按可防守口径）

1. **后训练全链路（0.6B/1.7B 数学）**：完成 SFT 选型 → DPO/PPO/GRPO/DAPO → E 四 benchmark 一次性评测（7 arms；DPO/GRPO/DAPO 2 seed；E 2,519 题；预注册 MDE 1.5pp + paired bootstrap）；主结论 DAPO vs GRPO 2-seed −0.22pp（两 seed CI 跨 0），DAPO vs SFT +1.28pp 未达 MDE，交付有边界的 null 与 no-go 决策。
2. **评测与数据基础设施**：设计题级互斥数据切分与防泄漏（A/B_band/C/D1/E once；K12/E_business 边界）；两套独立 verifier（训练 reward / 评测 math_verify）；定位 sympy/math_verify 病态输入卡死并落地 `verify_one.py` 子进程硬超时，204 条 held-out 从 96/204 卡死到 204/204 完成（1 条 timeout 按错误计入）。
3. **RL 实现与归因**：实现并审计标准 DPO/PPO/GRPO 与 DAPO 四机制（dynamic sampling / clip-higher / token-level / overlong，KL=0），通过 46-check gate 后完成 full；用 held-out / pass@k / abstention / 1.7B scale check 做边界分析，结论为 DAPO 无稳定优势（不写 SOTA/显著）；保留 PPO invalid 与失败分析。

**简历不要写**：DAPO 涨点/显著；RL 提升泛化；held-out 提升（未修 provenance 前）；“完成 RLHF 全流程/对齐”（无 RM、无人类偏好）；PPO 失败证明方法；1.7B 100 步证明容量；SOTA/首次。

### 4.3 最容易被问倒的 5 个问题（含过线答案）

**Q1｜“你写 0.6B DAPO E_math500 57.6%，高于 1.7B 的 52.4%，所以不是容量问题——但你的表头是不是 MATH-500 和 GSM-Sym 写反了？0.6B 的 math500 到底多少？”**
- 考察：数据核对能力、是否自己看过原始数字。
- 过线：“对，57.6 是 GSM-Symbolic 的列错位；DAPO 0.6B E_math500 是 34.8/36.6。1.7B 52.4 确实更高，但 100 步/单 seed/单 benchmark，只能写方向性，不能证明容量是唯一原因，也不能用 0.6B 反例。”
- 红线：坚持 57.6；或改口“反正结论不变”——结论不变不等于数字可以错。

**Q2｜“B_band held-out 204 条和训练集 overlap 是多少？B_band 481 都训了，怎么保证这 204 条没训过？”**
- 考察：是否真做过防泄漏，还是把“挑出来的子集”叫 held-out。
- 过线：能指出 `RL_DATA_SPLIT_MANIFEST`/aliases 的 `derived_from`、overlap=0 的证据、split seed；若没有，就承认“当前是诊断集，provenance 待补，不能当 held-out/泛化证据”。
- 红线：含糊说“同分布所以没问题”；或拿 +5.63 当独立 test 结果。

**Q3｜“你写 DAPO vs GRPO −0.22pp，但表里 DAPO 40.84 > GRPO 40.62；到底谁高？2-seed 的 CI 怎么算的？DAPO vs SFT 表差 1.19 为什么写 1.28？”**
- 考察：统计口径是否真懂，还是照抄脚本输出。
- 过线：`Δ=GRPO−DAPO`（负值= DAPO 略高，不显著）；2-seed 是 per-seed paired bootstrap（两个 seed CI 均跨 0），不是“2 seed 合并 CI”；1.28 是 benchmark-macro paired，表差是聚合后差值。
- 红线：说不清符号；把“两 seed 均跨 0”说成“2-seed 95% CI”。

**Q4｜“PPO 的 stop rule 写了 10 步 reward=0/EOS=0 就停，为什么 full 跑到 500 步、trunc=1 才标 invalid？编排没执行 stop，其他 arm 怎么保证没同样问题？”**
- 考察：工程执行与故障隔离，而不是只会写 config。
- 过线：承认 full orchestrator 没把 stop rule 做成 per-arm watchdog，是 protocol deviation；PPO 标 invalid 不进结论；已定位 KL step64 首超、reward/EOS 159/161 连续 0；resume 只跑缺失 arm，证据保留。若重做会把 stop hook 做进 runner。
- 红线：说“PPO 就是不行/PPO 方法失败”；或说 stop 已执行（日志会打脸）。

**Q5｜“你的 DAPO 四机制到底哪个有用？LOO 跑了吗？为什么最终报告里没有 RQ2？”**
- 考察：是否有机制归因，还是只跑 full。
- 过线：LOO 4 臂已跑（GSM8K/MATH-500，单 seed）：去掉 token-level 在 GSM8K 约 −4.7pp、去掉 DS 约 −1.6pp，其余接近 no-op；单 seed 只能写方向性，不能写机制显著；这也是“DAPO 没有稳定优势”的证据之一。承认最终报告漏写，会补 appendix。
- 红线：说“四机制都有效”；或说 LOO 没跑（数据在 `reviews/evidence/full_monitoring/20261206_loo/`）。

**（附加，HR 必问）**：“这个 repo 有 TEAM.md、审计流水线、PPT agent，项目到底哪些是你亲手做的？能现场讲一段代码吗？”
- 过线：给“个人贡献地图”（预注册/数据切分/gate+full 编排/E once/verifier 修复/最终报告），并现场打开 `verify_one.py` 或 `gate_decision.json` 讲 2 分钟；AI 用于流程加速与审计，关键判断自己负责。
- 红线：背“全是我做的”但讲不出实现；或全推给 AI（面试官会判没有 ownership）。

### 4.4 面试结构建议

- 3 分钟：S1–S2 + 一句 no-go + verifier 修复。
- 10 分钟：S1–S4（问题/数据）→ S8–S9（E null）→ S10–S11（held-out/迁移）→ S16（工程）→ S17–S18（归因/决策）；跳过 LOO（除非修好页）与 1.7B 细节。
- 30 分钟：加 S5 证据地图、S12 pass@k、S13 abstention、S14 1.7B（修数字后）、S15 PPO 失败归因、LOO appendix。
- 开场先声明“这是负结果项目，我讲的是如何把 null 做严谨”，避免面试官期待涨点故事。

## 5. P0 / P1 / P2（面试交付优先级）

### P0（不改不建议投/上台）

| # | 事项 | 证据/位置 | 为什么是 P0 |
|---|---|---|---|
| P0-1 | **修 57.6/E_math500 列错位**，同步 `FINAL_RESULTS_SUMMARY`、`DECISION_MEMO`、`INTERVIEW_QA`、PPT S14、`PPT_V2_PLAN/FIGURE_PLAN`；重写“容量”表述为“1.7B 方向性、不能证明也不能用 0.6B 反例” | `FULL_RESULTS_TABLE_20261206.md:9-20`、`FINAL_RESULTS_SUMMARY:105-108`、`DECISION_MEMO:112-116`、`INTERVIEW_QA:9`、PPT S14 | 事实错误，一被核对就击穿“严谨”人设；且论证方向反了 |
| P0-2 | **B_band held-out provenance 闭环**（rows=204/sha/derived_from/overlap=0/split seed/status），或改名 diagnostic 并降级 | `data/data_aliases.json`（rows null/planned）、`RL_DATA_SPLIT_MANIFEST.md:81-86` | 最强正向信号无法防守；面试必问 overlap |
| P0-3 | **公开入口更新到 12-07 最终状态**：README、project2 README、`reports/INDEX`、`CURRENT_STATUS`、`docs/00_index` 指向 final report/decision/PPT/repro，删除“full 运行中”旧口径 | `README.md:5-17`、`projects/project2-posttrain/README.md`、`reports/INDEX.md:3-25`、`CURRENT_STATUS.md` | 面试官从 GitHub 首页看到的是“结果未出”，根本找不到 final 交付 |
| P0-4 | **交付冻结 + repro 自校验**：提交/清理（旧 PPT、未提交 runner、`~$` 锁文件）；重生成 `repro/MANIFEST`（当前 42 OK/1 missing/1 mismatch）；修 `repro/README:107`；补 E primary 原始 JSON/1.7B JSON 或明确标注“未归档、不作数字结论” | `git status`；`repro/MANIFEST.json`；`repro/README:107`；auditor/architect P0 | 面试官要求“打开 JSON/仓库干净”时当前会失败 |
| P0-5 | **PPT/讲稿一致性**：18 vs 19 页、LOO 段无对应页、S2 “95% CI”措辞；至少修讲稿与事实错误 | `PPT_TALK_SCRIPT.md`、`7DAY_IMPROVEMENT_PLAN.md:17,192`、`PPT_V2_RENDER_CHECK.md:11` | 现场“讲稿第 19 页”不存在 = 直接减分 |

### P1（面试前，最好修）

1. **LOO 进 appendix/报告**：修正基线后作为 RQ2 diagnostic（单 seed/方向性）；删除“MATH-500 差距异常大”的错误 caveat。
2. **符号/estimand 表**：`Δ=GRPO−DAPO` 与 `DAPO vs SFT` 的 paired/macro 口径写清；PPT/报告统一。
3. **E primary 原始 JSON 归档**（每臂 4 benchmark），或 FINAL_REPORT 不再写“结果 JSON 见 final_results”以免误导。
4. **per-arm seed 标注 + PPO invalid 行**：SFT/BC/KL0/DS 1 seed、DPO/GRPO/DAPO 2 seed；E 表明确 PPO 不评。
5. **final secondary runner canonical 化**：pass@k `--limit 250` 由 committed 脚本产生（architect P0-4），否则重跑结果不同。
6. **verifier 回归测试 + passk 接入 safe verifier**：`tests/` 没有 subprocess/timeout 测试；`eval_passk.py` 仍用 SIGALRM，有卡死面。
7. **仓内旧状态文档标 superseded/archive**：`FULL_RESULTS_AND_DATASETS_20261206`（仍是 12-06 运行中状态）、旧 PPT/旧 INDEX；避免面试官看到矛盾状态。

### P2（打磨）

1. PPT 12 页 live cut + appendix；S9 表格字号放大；S18 个人贡献证据化。
2. repro 包加 `repro/validate.py`（path+sha+页数+数字断言）与 `repro/ENV.md`；README 区分“traceability”与“full re-run”。
3. 目录边界：raw results → `results/`；`reviews/final` 只放 audit；`ppt/` 旧版归档，只留一个 final deck 入口。
4. `docs/00_index` / `PROJECT_STRUCTURE` 一级索引加 `repro/`、`ppt_v2/`、`final_results`。
5. 数据命名 final report 统一 canonical 名（E 与 E_gsm8k/E_math500 区分），`DATA_NAMING` 的 “E_math500 test once” 措辞修正。
6. 简历/QA 与最终 PPT 数字同步；QA 补 Q1/Q3 的正确版本。
7. 可选：1.7B 250 步 × 2 seed × full E（只在有资源且需要 positive 结论时；不预注册不混入主结论）。

## 6. 7 天计划优先级（我的调整）

- **P0（Day1–3）**：P0-1 数字修正、P0-2 held-out provenance、P0-3 公开入口、P0-4 冻结/repro、P0-5 PPT/讲稿；这些不需要 GPU，2–3 天可完成。
- **P1（Day4–5）**：LOO appendix/报告、符号口径、E 原始 JSON、seed 标注、secondary runner 固化、verifier 测试。
- **P2（Day6–7）**：12 页 live cut + 个人贡献页、repro validate/ENV、目录收口、简历/QA 同步。
- **不建议**：为了“positive 结果”临时加 1.7B/7B；当前最有价值的是把 null 与证据链做扎实。

## 7. 最终 verdict（HR/面试官口径）

- **作为面试作品：有条件可推（当前 72–75/100；修 P0 后 78–82）**。适合：SFT/PEFT 工程、评测/数据基础设施、RL 训练工程实习；对纯 RLHF/对齐算法研究岗，仍缺“机制归因 + 更大规模 + 人类偏好/RM”三块。
- **工程架构：有条件通过（B+）**；方向对、清单化强，但当前 repro/交付树不满足“可复现签收”；修 P0-4 后 B+/A-。
- **实际结论：方向成立，主结论不用改**；但 57.6 错误、held-out provenance、LOO 缺失是“可防守性”P0；修完再对外说“结论可复现”。
- **PPT v2：A-**；叙事/证据/边界强，修事实错误与页数错位后 A。
- **简历/面试：材料强于 95% 学生项目**，但必须按“负结果 + no-go + 可核对证据 + 个人贡献”包装；**在 P0 修完前不要投/不要公开讲 57.6 / held-out +5.63 / 2-seed CI 这三个点**。

---
*本报告为招聘/面试视角意见，不是替代 auditor/auditor2/architect 的技术审计；所有数字核对基于仓库内 aggregate/primary/LOO JSON 与 repro manifest 实测，未跑 GPU、未修改项目文件。*
