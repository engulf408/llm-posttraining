# FACT_LEDGER — 项目 2 完整故事版 PPT

- 生成日期：2026-12-08
- 数字口径：`reports/final/FINAL_RESULTS_SUMMARY_20261207.md` 优先；其余文件只用于补充过程/工程事实。
- 页数：18 页（1–18）。

| # | 数字或结论 | 出处文件（含章节） | 用在哪一页 |
|---:|---|---|---|
| 1 | 项目对象：Qwen3-0.6B / 1.7B 数学推理后训练 | `README.md` 标题；`FINAL_REPORT_20261207.md` §0 | 1, 3 |
| 2 | 7 arms：SFT、BC、DPO、GRPO、KL0、DS control、DAPO | `FINAL_RESULTS_SUMMARY_20261207.md` §1 | 1, 2, 10, 18 |
| 3 | 2 seed（关键 RL 方法；SFT/BC/控制臂为 1 seed） | `FINAL_RESULTS_SUMMARY_20261207.md` §1 主比较；`PREREGISTRATION_RL_20261202.md` §3、§10.4 | 1, 2, 9, 10 |
| 4 | E = 2,519 题，四 benchmark | `DATA_SPLIT_USAGE.md` §1 | 1, 6, 18 |
| 5 | GPU·h 硬上限 100；full 61–79；含 gate 65–85 | `BUDGET_FREEZE.md` §1 | 1, 3, 15 |
| 6 | E macro：SFT 39.65 / BC 39.69 / DPO 40.26 / GRPO 40.62 / KL0 40.63 / DS control 40.69 / DAPO 40.84 | `FINAL_RESULTS_SUMMARY_20261207.md` §1 | 2, 10 |
| 7 | Δ = GRPO − DAPO，2seed = −0.22pp（DAPO 点估计高 0.22pp），CI 跨 0，不显著 | `FINAL_RESULTS_SUMMARY_20261207.md` §1 | 2, 4, 9, 10, 11, 12 |
| 8 | DAPO vs SFT = +1.28pp，95% CI [−0.32, +2.88]，不显著 | `FINAL_RESULTS_SUMMARY_20261207.md` §1 | 4, 10, 12 |
| 9 | GRPO vs SFT = +1.01pp，95% CI [−0.60, +2.65]，不显著 | `FINAL_RESULTS_SUMMARY_20261207.md` §1 | 10, 12 |
| 10 | MDE = 1.5pp（pass@1）；coverage MDE = 2.0pp | `PREREGISTRATION_RL_20261202.md` §3、§6 | 4, 9, 11 |
| 11 | 题级 paired bootstrap 10,000 次，95% CI | `PREREGISTRATION_RL_20261202.md` §3 | 9 |
| 12 | 判定规则：|Δ|<MDE 或 CI 跨 0 → 写“未观察到显著差异” | `PREREGISTRATION_RL_20261202.md` §3、§6 | 9, 11 |
| 13 | E 只评一次；E 不参与训练/选型/阈值 | `FINAL_RESULTS_SUMMARY_20261207.md` 文件头；`PREREGISTRATION_RL_20261202.md` §1；`DATA_SPLIT_USAGE.md` §5 | 5, 6, 9 |
| 14 | `D-SFT-TRAIN-A` = 10,900，OT3 math，SFT 主训练 | `DATA_SPLIT_USAGE.md` §1 | 6 |
| 15 | `D-RL-TRAIN-B` = 5,000，DeepMath，BBAND 候选池 | `DATA_SPLIT_USAGE.md` §1 | 6 |
| 16 | `D-RL-TRAIN-BBAND` = 481，B 过滤，A2 pass_rate 0.2–0.8 | `DATA_SPLIT_USAGE.md` §1 | 5, 6, 8 |
| 17 | `D-RL-PAIRS-BBAND` = 503，DPO 离线偏好对 | `DATA_SPLIT_USAGE.md` §1、§2 | 5, 6, 8 |
| 18 | `D-SFT-DEV-C` = 300，DeepMath held-out，SFT selection dev | `DATA_SPLIT_USAGE.md` §1 | 6, 7 |
| 19 | `D-RL-DEV-D1` = 150，RL dev / gate | `DATA_SPLIT_USAGE.md` §1 | 6 |
| 20 | `D-BIZ-CAL-K12` = 200；`D-BIZ-TEST-EBUSINESS` = 500 | `DATA_SPLIT_USAGE.md` §1；`FINAL_RESULTS_SUMMARY_20261207.md` §4 | 6, 13 |
| 21 | `D-RL-EVAL-BHOLDOUT` = 204，held-out 难度带诊断 | `DATA_SPLIT_USAGE.md` §6；`FINAL_RESULTS_SUMMARY_20261207.md` §2 | 5, 12 |
| 22 | SFT 起点选 A2；A2/A3 的 P5 宏平均 39.32 / 39.06，差 0.26pp | `reports/evidence/SFT_3SEED_RESULTS.md` §1、§4 | 4, 7 |
| 23 | A2 在 GSM-Symbolic +2.2pp、GSM8K +0.6pp；A3 在 MATH-500 +0.5pp、LiveMathBench +1.25pp | `reports/evidence/SFT_3SEED_RESULTS.md` §1 | 7 |
| 24 | P5 为 2 seed（43/44）；A2/A3 差异小于 2 seed 可分辨范围 | `reports/evidence/SFT_3SEED_RESULTS.md` 文件头、§4 | 7 |
| 25 | C dev 仅 300 题、pass@1 7–13%、format 47–69%；A1 在 C 上反而最高 | `reports/evidence/SFT_3SEED_RESULTS.md` §2、§5 | 7 |
| 26 | 四方法：DPO / PPO / GRPO / DAPO；PPO G=4，GRPO/DAPO G=8 | `FINAL_REPORT_20261207.md` §0、§3；`PREREGISTRATION_RL_20261202.md` §5 | 3, 5, 8 |
| 27 | DPO 离线 503 pairs；PPO/GRPO/DAPO 在线用同一 RL-BBAND 481 | `DATA_SPLIT_USAGE.md` §4；`PREREGISTRATION_RL_20261202.md` §10.7 | 8 |
| 28 | DAPO 四机制：dynamic sampling、clip-higher、token-level loss、overlong shaping；KL=0 | `PREREGISTRATION_RL_20261202.md` §5、§10.1；`INTERVIEW_QA.md` Q9 | 8 |
| 29 | GRPO KL=0.02；DAPO KL=0；主比较含 recipe 差异，只写方法级结论 | `INTERVIEW_QA.md` Q9；`PREREGISTRATION_RL_20261202.md` §10.1 | 8, 11 |
| 30 | B_band held-out 204：SFT 18.63 / GRPO 21.81 / DAPO 24.26 | `FINAL_RESULTS_SUMMARY_20261207.md` §2 | 2, 12 |
| 31 | held-out 差值：GRPO−SFT +3.18pp；DAPO−SFT +5.63pp；DAPO−GRPO +2.45pp | `TRANSFER_ANALYSIS_20261207.md` §1 | 2, 12 |
| 32 | DAPO s42 held-out 1 条 verify_timeout，按错误计入 | `FINAL_RESULTS_SUMMARY_20261207.md` §2；`VERIFIER_SUBPROCESS_FIX.md` §4 | 12, 14 |
| 33 | pass@k（E_math500 前 250）：SFT 28.25/49.50/58.00；GRPO 30.30/50.95/60.00；DAPO 29.53/50.55/59.20 | `FINAL_RESULTS_SUMMARY_20261207.md` §3 | 13 |
| 34 | pass@8：DAPO 59.2 < GRPO 60.0，无稳定采样优势 | `FINAL_RESULTS_SUMMARY_20261207.md` §3 | 13 |
| 35 | abstention：SFT coverage 50.0 / wrong-accept 6.4；GRPO 55.4 / 6.5；DAPO 52.0 / 8.5 | `FINAL_RESULTS_SUMMARY_20261207.md` §4 | 13 |
| 36 | 1.7B：SFT 49.8 / GRPO 51.0 / DAPO 52.4（E_math500） | `FINAL_RESULTS_SUMMARY_20261207.md` §5 | 13 |
| 37 | 1.7B：100 步 / group_size 4 / 单 seed / E_math500 only；DAPO vs GRPO +1.4pp、vs SFT +2.6pp | `FINAL_RESULTS_SUMMARY_20261207.md` §5 | 13, 15, 17 |
| 38 | 0.6B DAPO 的 E_math500 = 34.8%，不是 57.6% | `FINAL_RESULTS_SUMMARY_20261207.md` §5；`README.md` 不可写清单 | 13, 16 |
| 39 | verifier 原实现 96/204 后卡死；修复后 204/204 | `VERIFIER_SUBPROCESS_FIX.md` §1、§4 | 14 |
| 40 | 根因：sympy/math_verify 对病态 LaTeX 无硬超时；修复：`verify_one.py` + `--verify-subprocess` | `VERIFIER_SUBPROCESS_FIX.md` §2、§3 | 14 |
| 41 | PPO s42 EOS=0/trunc=1、早停后继续到 500；s43 step 312 后挂死；标记 invalid，不进方法结论 | `FINAL_REPORT_20261207.md` §6 | 8, 14 |
| 42 | 决策：不上线 DAPO；保留 SFT/GRPO 基线；不基于本轮结果替换线上模型 | `DECISION_MEMO_20261207.md` §3、§6；`README.md` | 2, 15, 18 |
| 43 | 下一步 1.7B 250 步 × 2 seed × full E，约 30–50 GPU·h | `DECISION_MEMO_20261207.md` §4 | 15, 17 |
| 44 | 7B 仅在 1.7B 稳定正向后再考虑；不接受直接 7B / held-out 替代 E / gate +2pp 写 full | `DECISION_MEMO_20261207.md` §4 | 17 |
| 45 | 正确写法：RL 在训练分布内有适配收益，但未迁移到 E；DAPO 不是稳定优于 GRPO | `FINAL_RESULTS_SUMMARY_20261207.md` §6；`TRANSFER_ANALYSIS_20261207.md` §5 | 11, 12, 16 |
| 46 | 不能写：DAPO 显著优于 GRPO；RL 无效；容量是唯一原因；held-out 提升=E 提升；0.6B DAPO E_math500=57.6% | `FINAL_RESULTS_SUMMARY_20261207.md` §6；`README.md` 不可写清单；`INTERVIEW_QA.md` 末尾 | 16 |
| 47 | 业务 RQ3：K12 校准目标 wrong-accept ≤5%；业务 MDE 2.0pp；DAPO vs SFT coverage | `PREREGISTRATION_RL_20261202.md` §2、§6、§10.1、§10.3 | 4, 13 |
| 48 | E_business ⊂ E_GSM8K，K12 ⊂ A6；业务表排除 A6 | `DATA_SPLIT_USAGE.md` §3；`FINAL_RESULTS_SUMMARY_20261207.md` §4 | 6, 13 |
| 49 | held-out 提升不是 E 提升；1.7B 100 步不能证明容量 | `TRANSFER_ANALYSIS_20261207.md` §5；`FINAL_RESULTS_SUMMARY_20261207.md` §5 | 12, 13, 16 |
| 50 | LOO 修正后：MATH-500 32.2–36.2 vs full 34.8，无“异常大”差异；单 seed 不写机制显著 | `FINAL_RESULTS_SUMMARY_20261207.md` §5b | 11（备注） |
| 51 | P5 四 benchmark 分项：A2 61.18 / 32.10 / 57.50 / 6.50，macro 39.32；A3 60.58 / 32.60 / 55.30 / 7.75，macro 39.06 | `reports/evidence/SFT_3SEED_RESULTS.md` §1 | 7 |
| 52 | 旧 DPO pairs 2,655 对已弃用；full 使用 503 对 | `DATA_SPLIT_USAGE.md` §6；`PREREGISTRATION_RL_20261202.md` §10.7 | 6 |

## 文档冲突与取舍

| 冲突 | 两处说法 | 本 PPT 采用 | 说明 |
|---|---|---|---|
| LOO 的 MATH-500 解释 | `INTERVIEW_QA.md` Q10 说“MATH 差距异常大，先怀疑 config/run 混杂”；`FINAL_RESULTS_SUMMARY_20261207.md` §5b 修正为“32.2–36.2 vs 34.8，同量级，不存在异常大差异” | 采用 `FINAL_RESULTS_SUMMARY` §5b | 按用户规则以 FINAL_RESULTS_SUMMARY 为准；第 11 页备注注明该冲突，不使用“异常大差距”说法 |
| SFT seed 数 | `SFT_3SEED_RESULTS.md` 标题/正文说项目曾有 3 seed 计划；文件头明确实际落盘只有 seed43/44 | 采用“2 seed” | 不写 3 seed；第 7 页写“2 seed” |
| E 的访问边界 | `FINAL_RESULTS_SUMMARY` 说 E 只评一次；但 `run_p5_only.py` 的 P5 评测实际读取 `E.jsonl`（SFT 四 benchmark） | 主叙事采用官方“E primary 只评一次”；本 PPT 不展开 P5/E 访问问题 | 这是过程性风险，不改变 E primary 数字；若对外审计，应把“P5 曾在 E 上评 SFT 臂”写入 limitations（本版不新增未在 FINAL_RESULTS_SUMMARY 中出现的结论） |
