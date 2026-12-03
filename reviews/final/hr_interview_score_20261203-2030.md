# 面试官百分制评估：大模型后训练 / RL 岗位（2026-12-03）

> 角色：大模型后训练 / RL 岗位面试官（只读评估；未跑 GPU / gate / full；未修改项目文件）
> 评估对象：项目 1 SFT/PEFT 消融、项目 2 SFT 多 seed、RL 方案 v2.3.7、gate PASS / C 14/14、DAPO 四机制实现、DPO/PPO/GRPO 设计审计、full 未启动
> 结论：**72/100（实习：推，偏上；初级正职：待定，偏不推）**。一句话：**“会做严谨实验的工程型候选人，还不是能交付 RL 结论的候选人”**。

## 0. 一句话判断

- 这份项目在**预注册、统计口径、审计闭环、数据/评测工程**上明显高于普通学生作品；但截至评估时 **full 未启动、没有任何 RL 主结果**，且**仓库状态自相矛盾**（preflight 写 READY，最新交叉审计写“不放行”）。按“研究型/RL 算法”候选人的标准面，会掉到 60 多分；按“RL 训练/评测/数据工程”实习面，72 分可推。
- 面试建议：**45 分钟技术面 + 15 分钟状态/诚信压力测试**；先问第 5 节 Q1–Q3，答不上就不用再问模型细节。

## 1. 我核到的当前真实状态（防止被“已完成”误导）

| 对象 | 真实状态 | 关键证据 |
|---|---|---|
| 项目 1 SFT/PEFT | 已完成、只读；A1 两 seed 53.68/52.54（均值 53.11）、全参 52.54、AdaLoRA 修正后 48.82%（Δ−4.28）、QLoRA 50.34%；12 组 eval+preds 全入库 | `projects/sft-peft-lab/reports/report_v2.md`、`results/*.preds.jsonl` |
| 项目 2 SFT 多 seed | **新增 2 个 seed（43/44）**；P5 宏平均 A2 39.32%、A3 39.06%（差 0.26pp）、D1 1.7B 53.13%；C dev 14/14（D1 C=13.33%）；A6 源对照 53.68/52.92%。注意：v2.3 设计写“SFT A2 3 seed 已有”，SFT_3SEED 报告写“严格 2 seed”（seed42 在旧目录）——口径待统一 | `projects/project2-posttrain/reports/SFT_3SEED_RESULTS.md`、`.../reports/figures/sft_3seed/sft_3seed_metrics.json` |
| RL 方案 v2.3.7 | RQ1–4、primary=DAPO vs GRPO（pass@1，MDE 1.5pp，paired 10k bootstrap，benchmark-macro）、业务 primary=DAPO vs SFT（K12 coverage，MDE 2pp，E_business=500）；2 seed；LOO 4 臂 + KL0/DS 控制 | `docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`、`projects/project2-posttrain/reports/PREREGISTRATION_RL_20261202.md` |
| gate PASS | **真实存在**：40 checks / 0 failed；D1 dev：SFT 0.1733、DPO 0.1933、GRPO 0.2133、PPO 0.2000、DAPO 0.1933；gate 只验证链路，不判方法优劣 | `projects/project2-posttrain/reports/gate/gate_decision.json`、`gate_summary.json` |
| gate FAIL 历史 | 首次 FAIL 已归档；根因是 DPO dev 256 token 截断 bug + KL/clipfrac 下限判据过严；修订冻结后只重跑一次 | `reviews/gate_fail_20261203/`、`projects/project2-posttrain/reports/GATE_CRITERIA_AMENDMENT_20261203.md` |
| C 14/14 | 完成：n=300，pass@1=0.1333，format=0.5267，verify_timeouts=0 | `projects/project2-posttrain/reports/evidence/d1_qwen17b_lora_r16_seed44_C.json` |
| DAPO 四机制 | **实现层面通过**：DS 继续采样填 batch、clip-higher 0.2/0.28、token-level total-token、overlong 软惩罚（含 EOS）；KL=0；但审计明确“**不得写四机制均有效**” | `projects/project2-posttrain/src/train_grpo.py:104-169/227-248`、`src/dapo.py`、`src/grpo.py:47-52`、`reviews/audit_20261203-1840_dapo_mechanisms.md` |
| DPO/PPO/GRPO 设计 | **有条件通过**：DPO 曾用 B 全量 pairs 而 PPO/GRPO 用 B_band（数据分布混杂），v2.3.6/2.3.7 已改为 band-pairs；DPO 30% replay/best 仍是配方差异 | `reviews/joint_review_20261203-1835_dpo_ppo_grpo_design.md` |
| **full** | **未启动**：本地无 `outputs/rl_full`，无 full marker；最新审计要求 v2.3.7 先重跑完整四方法 gate | `reviews/final_crosscheck_20261203-1845_v236_v237_auditor3.md`、`projects/project2-posttrain/outputs/` |

**必须知道的两处状态矛盾（面试官一翻就中）：**
1. v2.3.6 的 gate PASS 用的是**旧 B 全量 DPO pairs（2655 对，sha 542b…）**；full 已改成 **B_band 的 503 对（sha 0866…）**。v2.3.7 已修配置，但**gate PASS 还没重跑**——最新 auditor3 交叉确认（18:45）明确“v2.3.6/v2.3.7 均不放行 full”。`FULL_PREFLIGHT_FINAL_20261203.md` 却写 READY，`VERSIONS_MANIFEST.json` 的 commit=ec555b8 与 tag `rl-v23.6` 目标 cb91386 不一致，`runs_index` 的 gate run_id 仍指向 v2.3.5 的 2f416f4。
2. 根 README / 项目 2 README / reports INDEX / TEAM / docs/00_index 都停在 2026-11-30，公开页面给人“实验全部结束”的印象；而实际 12-02/03 是新的 v2.3 RL 阶段。面试官从 GitHub 首页看不到这条主线。

## 2. 分项评分（权重按后训练/RL 岗位需要）

| 维度 | 权重 | 得分 | 一句话理由 |
|---|---:|---:|---|
| 问题定义与业务价值 | 10 | **6.0** | RQ1–4、primary/secondary、K12 业务代理清楚；但 0.6B + 模拟业务指标，真实价值未验证 |
| 数据与评测严谨性 | 15 | **12.0** | DATA_CARD/hash/13-gram/双 verifier/E only once/equal-token 接近工业规范；但关键数据 server-only、无人工/独立评测 |
| SFT/PEFT 工程 | 10 | **7.5** | 项目 1 消融+A4 调试+负结果扎实；项目 2 SFT 2 seed 多 benchmark；但新 seed 覆盖不全、选择逻辑仍有噪声 |
| RL 算法理解 | 15 | **11.0** | 手写 DPO/PPO/GRPO/DAPO 并修掉旧 P0（token 重编码、dropout、无 KL/G=1）；DAPO 四机制真代码；但无 full 结果、无 RM/人类偏好 |
| 实验设计与归因 | 15 | **11.0** | 预注册、等 token、LOO/KL0/DS 控制、15 单元/17 runs、砍序与停止条件都是真设计；但全部未执行，归因尚未产生 |
| 统计与结论边界 | 10 | **8.0** | MDE/CI/benchmark-macro/2 seed/“未观察到显著差异”写得很规范；但 2 seed 无法做强统计，多个 secondary |
| 工程/复现 | 10 | **7.0** | gate 40 检查、versions/runs_index/collector、E-once、17-run runner、按版本打 tag；但 provenance 未闭环、公开入口过期、full 未 dry-run |
| 创新性 | 5 | **2.0** | DAPO 四机制是复现；LOO+业务 abstention 是较好的工程化包装，但不是方法贡献 |
| 表达与面试防御 | 10 | **7.0** | 边界写得很诚实、负结果不粉饰；但文档/审计体量过大、状态口径不统一，容易被判“流程包装 > 结果” |
| **总分** | **100** | **71.5 → 72** | **实习：推（偏上）；初级正职：待定（偏不推）** |

**说明**：分项加总 71.5，取整 72；其中 RL 阶段（设计+实现+gate，无 full 结果）在面试官眼里约 68/100，拖累主要来自“无最终结果”，而非实现或设计能力。

## 3. 优势（5 条，按面试加分排序）

1. **预注册与统计纪律是真的**：RQ→primary/secondary→MDE 1.5/2.0pp→paired 10k bootstrap→benchmark-macro→2 seed mean/range→“未观察到显著差异”的判定模板，且明令禁止“2 seed 写显著 / LOO 写机制显著 / E 多次挑最好”。这比多数实习生的“跑完写个表”高一个层级。
2. **gate FAIL 的处理方式专业**：不是改 PASS，而是先修 DPO dev 256 token 截断这个实现 bug、把 KL/clipfrac 过严下限改诊断、冻结修订后只重跑一次，并归档原始 FAIL。面试官问“你改过判据吗”，这有完整答案。
3. **DAPO 四机制是真实代码路径，不是 flag**：DS 循环+`batch_filled/dropped/attempts`、clip-higher 0.2/0.28、token-level total-token 归一化、overlong 含 EOS 软惩罚、KL=0；且审计自己指出 token-level 可能 no-op、clip-higher gate 低触发——说明理解“实现≠有效”。
4. **数据/评测工程接近工业规范**：DATA_CARD（repo/license/revision/sha）、13-gram 污染、题级互斥、两套独立 verifier、E 只评一次、D1/D2/K12/E_business 角色分离、equal-token ledger、C 证据可点开。
5. **诚实与自我纠错**：旧版 PPO 全 0/DPO 崩掉没有被包装成“方法结论”，而是写进 `RL_FIX_PLAN` 定位为“旧结果降级为待验证”，并修掉 re-tokenize/假 EOS/dropout/无 KL 等 P0——这在实习生里少见。

## 4. 致命短板（面试前必须准备，不然会被打穿）

1. **没有 RL 最终结果，项目最核心的 RQ 还没被回答**：full 未启动，gate 只是 40–50 步链路验证（DAPO 0.1933 vs GRPO 0.2133，D1 dev n=150，不能用于方法结论）。面试官问“所以 DAPO 到底比 GRPO 好吗？”，目前唯一诚实答案是“还不知道，full 未跑”。这意味着项目现在证明的是**实验设计/实现/审计能力**，不是**后训练结果交付能力**。
2. **状态管理会毁掉可信度**：v2.3.6 gate PASS 是旧 DPO pairs，v2.3.7 需重跑；`FULL_PREFLIGHT_FINAL` 说 READY、FROZEN 说“二次确认通过”、最新 auditor3 说“不放行”，VERSIONS commit 与 tag 不一致，runs_index 还停在 v2.3.5，公开 README 说“实验结束”。这不是造假，但只要面试官顺着 repo 点两下就会看到自相矛盾；对“严谨/可靠”人设是致命伤。
3. **创新性天花板低**：DAPO 四机制是论文复现，0.6B + 规则 reward + GSM8K/MATH，无 RM、无人类偏好、无 LLM judge、无真实业务数据。用“复现+工程化”能过实习，但研究岗会被问“你的贡献是什么”。
4. **关键混杂仍在，方法对比的解释力有限**：DPO 有 30% SFT replay 与 best-checkpoint（vs PPO/GRPO final）、PPO 500 步只是“近似等 token”、四方法统一 lr=5e-6 没有 per-method 调参；即使 full 跑完，也可能被质疑“差异来自配方而不是方法”。这些已写进 P1，但面试时必须有量化回答。
5. **过程远重于结果 + 作者身份风险**：仓库 136 个 md、50+ 份 `reviews/` 报告、10 个 `rl-*` tag、15+ 设计/报告版本，明显是多智能体/审计流水线产出；面试官会本能问“哪些是你亲手做的、现场能推导 GRPO loss 吗”。答不出细节，“严谨”会瞬间变成“包装”。

## 5. 五个面试追问（按杀伤力排序，含过线标准）

**Q1｜你的 full 还没跑，那 DAPO vs GRPO 到底有没有结论？gate 数据能说明什么、不能说明什么？MDE 1.5pp 在 0.6B、2 seed 下现实吗？**
- 考察：是否把 gate 当结论、是否真懂 MDE/CI/功效。
- 过线：明确说“没有方法结论”；gate 只证明 reward/EOS/KL 链路可训练；MDE 由业务/成本容忍度定，2 seed 只能报 mean/range，不能做“显著”断言；预期 full 即使 DAPO 占优也可能在 1–2pp 内需大样本。
- 红线：说“gate 显示 GRPO 0.2133 > DAPO 0.1933 所以 GRPO 更好”或“full 跑完就一定显著”。

**Q2｜我在 repo 里看到 preflight 写 READY，但最新审计写 v2.3.6/v2.3.7 都不放行；VERSIONS 的 commit 和 tag 对不上；README 还说实验结束。你的项目现在到底处在哪一步？**
- 考察：诚信、状态管理、能否给出“单一事实源”。
- 过线：直接给权威状态：“SFT 已完成；RL 设计/实现/gate 链路已验；v2.3.7 因 DPO pairs 口径变化需在 clean tag 上重跑一次四方法 gate；full 未启动、无结果；README/VERSIONS 是待更新的旧物。”并说清 gate PASS 是 v2.3.6 旧 pairs 的，不能放行 v2.3.7。
- 红线：背“全部完成/全部 PASS”；或反过来说“审计说不行所以项目没价值”（把可修流程问题说成硬伤）。

**Q3｜DAPO 四机制里 token-level 相对你的 GRPO 可能 no-op、clip-higher 在 gate 上几乎不触发、DS 在 B_band 上可丢样本很少；如果 LOO 四个臂都是 null，你会怎么解释？这消融是不是注定测不出？**
- 考察：机制边界、是否预设“机制有效”、会不会 cherry-pick。
- 过线：承认 no-op/低触发/band 内 DS 空间小是**预先写明的风险**；LOO null 也是有效结果，会写“未观察到贡献”；真正的贡献可能来自 overlong/KL=0/组合，或来自“小模型上 DAPO 不稳”的失败分析；并给出为什么仍值得跑（power/成本/预期效应）。
- 红线：坚持“四机制都有效”；或 LOO null 后改口径、只报有利臂。

**Q4｜为什么是 0.6B + 规则 reward + GSM8K/MATH？没有 RM、没有人类偏好、没有 LLM judge，这和真正的 RLHF/对齐岗位差距在哪？K12 业务代理是不是自说自话？**
- 考察：定位诚实度、迁移能力、business sense。
- 过线：承认 0.6B/规则 reward 是“可验证奖励 + 低成本”的取舍；RLHF 核心（偏好数据、RM、judge、reward hacking、人类标注）只覆盖了“可验证 RL”这一半；K12 是 GSM8K train 上的代理指标，不是真实业务，结论只限“band 内 + 数学 + 0.6B”。
- 红线：把 0.6B 数学 RL 说成“对齐/RLHF 全流程经验”。

**Q5｜你的 gate 判据在 FAIL 后改过（KL/clipfrac 下限转诊断、DPO dev 256→512）。怎么证明不是看到结果放宽标准？如果重跑又 FAIL 你怎么办？**
- 考察：预注册纪律、科研诚信。
- 过线：区分“实现 bug（dev 截断）”与“判据过严（低 KL/clipfrac 不等于没学）”；修订在重跑前冻结、团队会签、原始 FAIL 归档、只重跑一次、上界不放松；再 FAIL 就不进 full，写失败分析。
- 红线：“为了通过 gate 调低阈值”；或说不清改了哪几项、为什么。

## 6. 60 / 70 / 80 / 90 分各差什么

| 档位 | 面试官眼里的含义 | 需要什么（硬门槛） | 本项目差距 |
|---|---|---|---|
| **60** | 简历可过，技术面难有亮点：单项目/单 seed/无预注册/无 gate，或结果不能自证 | 至少 1 个真实可复现项目；负结果诚实；会读代码 | 已超过：两个 SFT 项目 + 预注册 + gate + DAPO 真实现 |
| **70** | **当前 72**：值得面（实习），有真实实验+诚实负结果+严谨设计，但结论/规模/创新有限 | 2+ 真实项目；预注册/统计口径；gate 或等价链路验证；DAPO/RL 实现能力；边界诚实 | 卡在：**full 未跑、无 RL 结果**；状态口径不一致；0.6B/复现型创新 |
| **80** | 强推（实习）/可进正职面：能交付一个**自洽、可归因**的 RL 结论 | full 按预注册跑完：DAPO vs GRPO 2 seed + paired CI/MDE；LOO 至少一个机制非 no-op 或明确 null；K12 业务表；v2.3.7 gate 重跑 + provenance 闭环；公开入口一页状态一致；一个可迁移 finding（如小模型上 DAPO 何时不值得） | 还差：**一次成功的 full + 完整结果报告 + 状态收口**；预期 full 完成并如实报告可到 78–82 |
| **90** | 顶级实习/研究潜质：有方法级或外部认可的增量 | 80 + 新贡献/洞见（如 DAPO 机制在 0.6B 的定量边界、verifier/数据筛选方法论）；第二模型/第二任务验证；技术博客/开源复现/社区或论文级认可；现场可推导 loss/优势/统计并主动暴露边界 | 还差：**创新性与外部验证**；即使 full 跑完也需额外 1–2 个月做“可迁移结论” |

**当前最现实的路径**：full 跑完 + 如实报负结果/混合结果 + 把 gate/provenance/README 收口 → **78 左右**；若再补 1.7B Tier-2 或“机制 no-op 的定量解释” → **80+**；没有 full 结果，无论设计多漂亮，上限约 **75**。

## 7. 录用建议（面试官口径）

- **实习：推（72/100，偏上）**。最适合：SFT/PEFT 工程、RL 训练/评测工程、数据与评测 infra；对纯 RLHF/对齐算法研究团队，需 Q1–Q5 过线才推。
- **初级正职：待定（约 55–60/100）**。目前更像“能执行严谨流程的实习生”，还不是“能独立交付 RL 结论的初级算法工程师”；若岗位偏 RL 训练工程且接受 hand-off，可推；偏研究/方法岗不推。
- **投递前最低动作（按收益排序）**：跑完 full（或至少 1 个主方法 2 seed + 主对比）、写一页“当前状态/未完成项/为什么”（统一 README+VERSIONS）、准备 Q2 的标准答案（gate v2.3.6 vs v2.3.7 的差别）。

## 8. 关键证据路径（便于复核）

- `projects/project2-posttrain/reports/SFT_3SEED_RESULTS.md`
- `docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`
- `projects/project2-posttrain/reports/PREREGISTRATION_RL_20261202.md`
- `projects/project2-posttrain/reports/gate/gate_decision.json`（PASS，40 checks）
- `reviews/gate_fail_20261203/gate_decision.json`（FAIL 原始件）
- `reviews/audit_20261203-1840_dapo_mechanisms.md`、`reviews/joint_review_20261203-1835_dpo_ppo_grpo_design.md`
- `reviews/final_crosscheck_20261203-1845_v236_v237_auditor3.md`（最新放行判定：不放行）
- `projects/project2-posttrain/reports/FULL_PREFLIGHT_FINAL_20261203.md`（READY，但与上条矛盾）
- `projects/sft-peft-lab/reports/report_v2.md`、`projects/sft-peft-lab/results/*.preds.jsonl`

---
*本报告为招聘筛选意见，不是项目审计；不虚构任何未执行结果：RL full 未启动，gate/C 只是链路/评测证据，不能当作 DAPO vs GRPO 的方法结论。*
