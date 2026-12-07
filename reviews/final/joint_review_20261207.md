# 项目 2 最终联合评审（task-81，2026-12-07 23:30）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：`reports/final/FINAL_RESULTS_SUMMARY_20261207.md`、`FINAL_REPORT_20261207.md`、`DECISION_MEMO_20261207.md`、`TRANSFER_ANALYSIS_20261207.md`、`repro/README.md`、`repro/MANIFEST.json`、`ppt_v2/`、`reviews/evidence/final_results_20261207/`、`docs/plan/7DAY_IMPROVEMENT_PLAN.md`
- 结论：**不通过（当前交付不能签为“结论可复现”）**。结论方向（E null、B_band 描述性提升、DAPO 不显著、no-go）**表述诚实且边界清楚**，但核心 E primary 与 1.7B 的数字缺少可核对 JSON/日志，repro 包指向缺失文件；修完 P0 后可转有条件通过。

## 0. 已核通过/合理项

- **E primary 结论边界**：`FINAL_REPORT`/`DECISION_MEMO` 明确“DAPO 未显著优于 GRPO；DAPO vs SFT +1.28pp 不显著；不建议上线”，没有把 null 写成 success，✅。
- **B_band held-out 边界**：`FINAL_RESULTS_SUMMARY`/`TRANSFER_ANALYSIS` 明确“训练分布内描述性提升，未迁移到 E”，✅。
- **PPO invalid**：`FINAL_REPORT:116-118` 标 PPO s42/s43 invalid、protocol deviation、不进方法结论；不写“PPO 方法失败”，方向正确（但细节见 P1）。
- **1.7B 边界**：`FINAL_RESULTS_SUMMARY:102-112` 明确 100 步/单 seed/E_math500 only/不能证明容量，✅。
- **pass@k**：`passk_*.json` rows=250、n=8、k=[1,4,8]，与“E_math500 前250条”一致；报告数值可复算（SFT 58.0 / GRPO (59.2+60.8)/2=60.0 / DAPO (60.0+58.4)/2=59.2），✅。
- **abstention**：K12/E_business 边界报告已写；`*_k12.json` 含 calib/eval curve、target_risk=.05，✅（但顶层指标需从嵌套 eval 读）。
- **verifier 修复/工程说明**：`VERIFIER_SUBPROCESS_FIX.md` 有现象/根因/修复/边界，✅。
- **面试叙事**：PPT v2 计划/讲稿明确“负结果、不 overclaim、E once、PPO invalid”，叙事优于普通涨点 deck，✅。
- **运行状态**：文档明确服务器是容器、无 systemd、内部 shutdown 失败，需控制台停止；GPU 空闲声明，✅（操作项见 P1）。

## 1. P0（不通过原因）

### P0-1 E primary 宏平均/CI 无可核对证据
- `FINAL_RESULTS_SUMMARY:8-28` 和 `FINAL_REPORT:43-57` 给出 E macro：SFT 39.65 / GRPO 40.62 / DAPO 40.84，以及 DAPO vs GRPO -0.22pp、DAPO vs SFT +1.28pp/CI、GRPO vs SFT +1.01pp/CI。
- 但 `reviews/evidence/final_results_20261207/` 只有：
  - `dapo_E_math500.json`、`grpo_E_math500.json`（仅 E_math500）；
  - 无 SFT/BC/DPO/KL0/DS/DAPO 的 E_gsm8k/E_gsmsym/E_livemath 全量 JSON，也无 E macro/CI 计算文件。
- 结论：**核心 E primary 数字不能从 repro 包复算**；`FINAL_REPORT` 写“结果 JSON 见 final_results”与目录内容不一致。期望：归档每臂 4 benchmark 的 eval JSON + 汇总/CI 脚本输出，或明确 E macro 由哪个 server artifact 生成并入库。

### P0-2 1.7B scale 数字无证据
- `FINAL_RESULTS_SUMMARY:87-108`/`FINAL_REPORT:94-102`/`TRANSFER_ANALYSIS:61-74` 给 1.7B SFT 49.80 / GRPO 51.00 / DAPO 52.40。
- `final_results_20261207/` 只有 `sft17_E_math500.json`；**没有 1.7B GRPO/DAPO E_math500 结果**；`run_scale17b.log` 0 bytes。`results/aggregated/a100` 的旧 1.7B 数据不是本轮 100-step scale check。
- 结论：1.7B 方向性数字无法核验；PPT/讲稿中的 F8 scale 图同样缺证据。期望：归档 1.7B GRPO/DAPO E_math500 JSON+run record/log；若未保留，改为“未归档，不作数字结论”。

### P0-3 repro 包链接/清单与实际文件不一致
- `repro/README.md:107` 指向已删除的 `reports/ppt/项目2_后训练实验_面试汇报_20261206.pptx`；实际交付是 `reports/interview/ppt_v2/...v2_20261207.pptx`。
- `repro/MANIFEST.json` 同时包含旧 `reports/ppt/...20261206.pptx`（已删除）和 `ppt_v2`；E primary/1.7B 文件未列入。
- `repro/README` 称“结果 JSON 见 final_results”，但缺 E macro/1.7B；快速校验命令 `check_data_naming.py --data-root data\processed` 在当前 server-only 数据上可能失败（本地无 B_band/dpo pairs）。
- 结论：repro 包当前不能“新机器按 README 定位/复算所有结论”；修清单/路径后才满足交付。

## 2. P1

1. **符号/差值口径**：`FINAL_RESULTS_SUMMARY:21` 写 “DAPO vs GRPO -0.22pp”，但表 DAPO 40.84 > GRPO 40.62（+0.22）。若按 PREREG `Δ=GRPO−DAPO`，-0.22 是正确方向，但必须写清 estimand；`DAPO vs SFT +1.28` 与表差 40.84−39.65=1.19 也不一致；需在报告中给 estimand/聚合公式（2seed macro/pooled），并统一标签。
2. **PPO invalid 细节**：`FINAL_REPORT:116` 只写“s42 早停后继续到500”，而 FULL_LAUNCH 的 raw evidence 已定位 KL 首触发 step64、reward/EOS 168/170；最终报告应引用精确触发点，避免“早停后”被误读为已正确 stop。
3. **1.7B/PPT 展示**：PPT v2/讲稿中的 1.7B 52.4/51.0 和 E macro 数字需在补证据后再上 deck；当前只能写“方向性、未归档”或删除数字。
4. **B_band held-out 204**：DAPO s42 有 1 条 verifier timeout 按错误计入，报告已写；PPT/图注需同样标注，不能只写 24.26 不写 1 timeout。
5. **abstention**：报告顶层 coverage/selective/wrong-accept 来自 K12 JSON 的 eval 嵌套字段，repro 包应给一个汇总脚本/命令，避免读者手工解析。
6. **server 容器**：由于无 systemd，内部 shutdown 失败；交付说明需明确“在 Compshare 控制台停止实例”，这是操作 P1；不能把“GPU 空闲”当“实例已关”。
7. **旧 PPT 文件**：git status 显示旧 `reports/ppt/...20261206.pptx` 被删除；`repro/MANIFEST`/README 仍引用旧路径；更新到 `ppt_v2` 并重算 manifest sha。
8. **数据命名本地检查**：`check_data_naming.py` schema-only 通过；带 `--data-root data/processed` 在本地会因 server-only/B_band/dpo pairs 缺失/旧 E hash 失败；repro README 应区分“server canonical root”和“本地 schema-only”。

## 3. P2

- `FINAL_RESULTS_SUMMARY` 没有列 E 四 benchmark 分项（只 macro），面试可解释性弱；补分项表。
- `pass@k` 只有 250 条、`n=8`，报告已标 secondary；deck 不要与 E primary 混在同一显著结论。
- 7-day 计划已全部标“提前完成”，但“实际练习讲稿”仍待本人过一遍（计划中已注明），保持诚实。
- `DECISION_MEMO`/`FINAL_REPORT` 的 no-go 结论方向正确；不要为了面试把 held-out 提升写成 E 提升。
- 服务器实例需用户在控制台停止；文档已记，交付时口头提醒。
- `repro/MANIFEST` 增加 E/1.7B 文件后需重算 sha；旧 PPT 条目删除。

## 4. 实际结论是否成立

**方向性成立、可签条件不足**：
- `E primary null / B_band 描述性 / pass@k 无优势 / abstention 更差 / 1.7B 只有方向性 / PPO invalid` 与现有文档/部分 JSON 一致，叙事诚实，未见“DAPO 显著”类 overclaim。
- 但 **E macro 与 1.7B 核心数字没有可核对 JSON/日志**、repro 路径引用已删除 PPT，因此当前不能签“结论可复现”。补齐 P0 后可给有条件通过。

## 5. 面试展示

- **强项**：负结果叙事完整（问题→预注册→gate→E once→失败隔离→no-go 决策），比“只报涨点”更适合后训练岗位；PPT v2/讲稿已把“不能写”列清楚；PPO invalid、held-out/E 边界、1.7B 限制都有说明。
- **风险**：面试官若要求 `reviews/final/final_results` 复核 E macro/1.7B，当前会找不到；PPT 的 1.7B 柱状图与 E macro 缺少可点开的 JSON。补证据前，deck 上的 1.7B 数字应标“未归档/方向性”。
- **建议展示顺序**：先讲 E null + B_band 描述性 + no-go；再讲 PPO invalid/协议偏离；最后讲 pass@k/abstention/1.7B 作为边界；不要用 1.7B 方向性反推容量。

## 6. 7 天计划优先级

1. **P0**：归档 E primary 每臂四 benchmark JSON + CI/macro 脚本输出；归档 1.7B GRPO/DAPO JSON+log；更新 `repro/README`/`MANIFEST`（删旧 PPT，加 E/1.7B）。
2. **P1**：统一 DAPO vs GRPO/SFT 的 estimand/符号；修正 PPO invalid 表述；PPT 数字与证据对齐；补 abstention 汇总脚本；server 控制台停止说明。
3. **P2**：补 E 分项表/图注；复查 PPT 页数与讲稿；可选 1.7B 250×2 seed（只有资源/业务明确要求时）。

## 7. Verdict

**不通过（当前交付）**：结论方向可信、文档诚实、面试叙事强，但 **E primary macro/CI 与 1.7B scale 数字缺少可核对证据，repro 包引用删除文件**；不能签“可复现最终交付”。补齐 P0-1/2/3 后可复审转**有条件通过**，再谈 final sign-off。
