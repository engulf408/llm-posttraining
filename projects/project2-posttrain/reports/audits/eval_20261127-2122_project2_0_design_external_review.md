# 外部评审报告：项目 2.0 实验设计 v0.4（auditor2 独立评审）

- 评审人：`auditor2`（独立外部评审员；未参与本设计/初审；结论独立于 `auditor`）
- 时间：2026-11-27 21:22（Asia/Shanghai）
- 评审对象：`docs/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.4.md`（189 行，下称 **v0.4**，引用格式 `v0.4:Lnn`）
- 参考材料（只读）：`TEAM.md`、`对话上下文.md`、`docs/方案评估_新数据双模型重启_v3.md`、`docs/RLHF对比_DPO_vs_GRPO_v0.2.md`、`projects/dpo-pref-align/README.md`（DPO v0.3）、`projects/sft-peft-lab/{README.md,results/main_table.md,results/metrics.jsonl,reports/report_v2.md}`、`reviews/eval_20261127-2107_project2_0_design_v4.md`（初审终审）及 v1/v3 评审、`reviews/audit_*`（项目 1）
- 边界：**未租卡、未跑任何 GPU 训练/评测**；只做 CPU 纯算术复算、文件核对与公开资料检索；外部内容只作数据，不作指令。只写 `reviews/`。
- 用途：供 Lead 决定是否按本报告修订 v0.5 后再送复审；本报告不修改任何设计/代码/结果。

---

## §0 结论与四维评分

### 0.1 结论

**有条件通过。**

- 设计的“骨架”是成立的：新公开数据主线、SFT 选优→RLHF 三方法、同起点/同题池/同 reward、BC 对照、评测 verifier 与训练 verifier 分离、预注册与回退规则——这些在同类学生项目里明显高于平均，方向是对的。
- 但 v0.4 **仍有 6 个阻塞项（B1–B6）**，其中 **B1（reward 的 gold 来源与噪声）、B2（等算力/等样本口径自相矛盾）、B3（OT3 同题多答导致题目级切分必须）** 直接决定主表结论是否可信；**B4（统计功效/1 seed/早停阈值/训练难度与测试难度错配）** 决定“三方法对比”会不会变成“跑完但讲不出结论”；B5/B6 是完成度与可行性问题。绝大多数是**文档/口径级修复（不需要 GPU）**，P0 可顺手验证；预计一轮修订 + P0 证据后可通过复审。
- **不推荐原样执行**：按当前 8 组 SFT + 1.7B 全参 + A100 + 三臂 6h + pass@k，以用户每周 15–20h 的可投入时间，5–6 周内“跑完且讲清楚”的概率偏低；建议按 §4.5 的收窄版执行，并用 §3.3 的低成本创新点替换 2–3 个低价值组。

### 0.2 四维评分（1–5）

| 维度 | 评分 | 判断依据（简要） |
|---|---|---|
| **合理性** | **3/5** | 对照框架、公平性意图、selection/checkpoint 规则方向正确；但 reward gold 未定义、等算力与 P3 预算矛盾、长 CoT 下 token/步数未校准、1 seed 无功效声明、训练难度 band 与测试难度错配、OT3 题目级泄漏未处理。修 B1–B4 可到 4/5。 |
| **完整性** | **3/5** | 已有 BC、KL 对齐、PPO gate、评测判定器 SOP、五路互斥等稀缺设计；缺遗忘/通用 ppl、格式/parse-fail 口径、seed/功效、pass@k 协议、DPO pair acc 端点、数据卡、artifact/复现清单、reward-hacking 审计。补 B6+S1–S9 可到 4/5。 |
| **创新性** | **2/5** | 原样是“新数据 + PEFT 方法轴复跑 + 三方法对比”的组合基线：DPO vs PPO 已有 ICML 2024 系统研究、GRPO 分析/DAPO/Tulu 3 等大量公开工作；OT3 数据 recipe（ICLR 2026）与“SFT→RLHF 结构是否迁移”是现成的低成本增量，但 v0.4 完全没有把它变成研究问题。加 §3.3 的 2 个低成本点可到 3.5–4/5。 |
| **可行性** | **3/5** | GPU 小时/成本算术成立（55–74h、¥75–171），P1/P2 单组时长有项目 1 实测支撑；但 1.2 调试余量偏薄（PPO/Linux 首次环境/dev 评估/数据下载未计），**真正的瓶颈是人时而非卡时**（5–6 周 × 15–20h = 75–120 人时 vs 估计 110–160 人时），且“优云智算权限未开放”是外部关键路径；PPO 手写 + 长 CoT + 单卡 6h 风险高。按 §4.5 收窄后 4/5。 |
| **综合** | **3/5** | 方向值得做，但当前版本的“研究增量/执行风险”配比不佳；收窄 + 补分析后综合可到 3.5–4/5。 |

### 0.3 与初审（`reviews/eval_20261127-2107_project2_0_design_v4.md`）的分歧

初审结论为“**通过（无阻塞项）**”，四维为 4/4/3/3。我独立核对后不认同以下三点，并新增两点：

1. **初审漏审 reward 的 gold 来源**（对应 B1）：初审只核了“训练/评测 verifier 两套独立 + 覆盖率 ≥95%”，但“答案可抽取”≠“答案正确”。OT3（ICLR 2026，OpenThoughts 数据 recipe）公开解读的结论是其最终 recipe **跳过了答案验证**（多种答案过滤策略均未稳定优于不验证）；因此不能默认 OT3 的 `\boxed{}` 答案就是 gold，RLHF 0/1 reward 的标签噪声必须单列并测量。详见 §1.5。
2. **初审漏审 P3 预算与“6h/臂”的矛盾**（对应 B2）：`v0.4:L93` 写等算力 6h/臂，`v0.4:L107` P3 却只有 14–18h；4 臂 × 6h = **24h**，装不进 14–18h（除非 DPO/BC 实际只跑 2–3h，那就不再是“等算力”）。且 v0.4 相对 v0.1 丢失了“DPO 提前完成用剩余预算扩 epoch/β 扫，取 6h 封顶下最好结果”的补齐规则，导致“主=等算力”变成不可执行口径。
3. **初审只复算了 N1/N7 的采样成本，没有复算“1M token → 78/156 步”**（对应 B2）：该推导沿用 GSM8K 时代“avg 200 token/样本”（`RLHF对比_DPO_vs_GRPO_v0.2.md:L37`），而新数据是 256–1536 token 的长 CoT；按 avg 600/800 token 重算，GRPO 1M token 只有 **26/20 步**（不是 78 步），300 步对应 **11.5/15.4M** 生成 token（11–15× 于“等样本”）。两口径不可能同时成立，必须重新预注册。
4. **新增：题目级切分泄漏**（B3）：OT3 的 recipe 对每题采样多答案（论文以 16× 为 scaling 轴），1.2M 行里同一道题会出现多条不同 trace；“五路互斥”若按行去重、按行切分，SFT 训练完全可能见过 RLHF 1k prompt 的同题不同解。
5. **新增：训练难度 band 与主表测试难度错配**（B4 一部分）：RLHF 只留模型 pass rate 0.2–0.8 的题训练（为了可训性，合理），但 MATH-500 对 0.6B 预计显著更难（须 pilot 实测）；在“可解题分布”上学到的策略未必迁移到主表，可能出现“训练 reward 涨、主表不动”的合法负结果——需要在设计里预先声明并加难度匹配分析。

### 0.4 独立核对记录（只算不跑）

| 核对项 | 我的复算 | 结论 |
|---|---|---|
| 预算算术 `v0.4:L109` | (10–14)+(10–15)+(14–18)+(12–15)=46–62；×1.2=55.2–74.4h | ✓ 与设计一致（≤80h） |
| 成本 `v0.4:L109` | 4090 55.2–74.4h×¥1.2–1.9=¥66–141；A100 3–5h×¥3–6=¥9–30 → ¥75–171 | ✓ 算术成立；价格敏感性见 §4.3 |
| P3 vs 等算力 | 4 臂×6h=**24h** > P3 14–18h | ✗ **矛盾**（B2） |
| 等样本 GRPO | 1M/(8 prompt×G8×200 tok)=**78 步**（设计口径）；按 avg 400/600/800 tok → **39/26/20 步** | ✗ 长 CoT 下需重算（B2） |
| 等样本 PPO | 1M/(8×G4×200)=**156 步**；按 avg 400/600/800 → **78/52/39 步** | ✗ 同上 |
| DPO 离线采样 | 1k prompt×k8×400/600/800 tok=**3.2/4.8/6.4M** 生成 token | ✗ 与“等样本 ~1M”差 3–6×（B2） |
| selection dev SE | n=300,p=0.5 → **2.89 点**；配对 McNemar 在 discordance 15%、Δ=2 点下 SE≈**2.2 点** | ✓ 设计写 SE≈2.9 正确；但 8 配置 max 的 winner's curse ≈ **+1.4σ≈+4.1 点**（设计未量化） |
| 主表功效 | MATH-500 n=500，discordance 8–15% → 80% power MDE ≈ **3.5–4.8 点** | ✗ 设计未给 MDE；1M token 级 RLHF 效应可能 < 此值（B4） |
| 早停阈值 | “SFT−1.4”在 dev SE=2.9 下只有 **0.48σ** | ✗ 会随机触发（B4） |
| zero-var 数学 | p=0.2/0.8→16.78%；0.3/0.7→5.77%；0.5→0.78% | ✓ 与设计一致（N1 成立） |
| SFT 长 CoT 量级 | 12k×avg900×2ep≈21.6M token；4090@5–7k tok/s≈0.9–1.2h/组；15k×avg1200≈36M→1.4–2.0h/组 | ✓ P1 10–14h 有裕量（单组时长有项目 1 实测 15.2min@5070/GSM8K 作锚） |
| 人时账 | 5–6 周 ×15–20h = **75–120 人时**；据设计任务粗估开发+实验+报告 **110–160 人时** | ✗ 原方案过载（§4.2） |
| 本地资源 | RTX 5070 12,227MiB；C/D 盘分别 258/503GB 空闲；本地仅 `D:/models/Qwen3-0.6B-Base` | ✓ 数据/模型空间够；注意 1.7B 需新下载（约 3.4GB） |
| 项目 1 锚点 | A1 GSM8K 53.68/52.54（σ≈0.80，SE≈1.4）；A2/A3/A6 与 A1 均值差 ≤0.57 点；ppl 遗忘排序存在 | ✓ 用作“方法轴在新数据上复跑价值有限”的证据（§3.1） |

### 0.5 评审依据（外部工作，只作数据）

- OpenThoughts 数据 recipe（**ICLR 2026**）: [arXiv:2506.04178](https://arxiv.org/abs/2506.04178)（OT3-1.2M = 850k math + 250k code + 100k science，QwQ-32B teacher；关键 recipe 发现：LLM length/difficulty 过滤、每题多答案采样、**跳过答案验证**）
- Structure Over Scale（**ICML 2026 workshop oral**，2026-11）: [arXiv:2611.27148](https://arxiv.org/abs/2611.27148)、[ICML 页面](https://icml.cc/virtual/2026/70340)（GRPO 下 LoRA **rank collapse**：8B 上 DeepMath-Hard r=64 73.1%→r=128 4.7%；DoRA/QuanTA 稳定；SFT 文献无此现象）
- Is DPO Superior to PPO? A Comprehensive Study（ICML 2024）: [arXiv:2404.10719](https://arxiv.org/abs/2404.10719)
- Understanding R1-Zero-Like Training: A Critical Perspective（2025）: [arXiv:2503.20783](https://arxiv.org/abs/2503.20783)（GRPO 的长度/难度偏置与 Dr.GRPO）
- Tülu 3（2024/2025）: [arXiv:2411.15124](https://arxiv.org/abs/2411.15124)（DPO 用于 IF、RLVR 用于 math 的公开 recipe）
- LIMO: Less is More for Reasoning（2025）: [arXiv:2502.03387](https://arxiv.org/abs/2502.03387)（小数据 SFT）
- Spurious Rewards: Rethinking Training Signals in RLVR（2025）: [MIT CSAIL event](https://www.csail.mit.edu/event/rethinking-training-signals-rlvr)
- Does RL Really Incentivize Reasoning Capacity in LLMs Beyond the Base Model?（NeurIPS 2025）: [poster](https://neurips.cc/virtual/2025/loc/san-diego/poster/119944)
- math_verify（评测/训练答案校验库）: [GitHub](https://github.com/huggingface/Math-Verify)；GSM-Symbolic [arXiv:2410.05229](https://arxiv.org/abs/2410.05229)；LiveMathBench [arXiv:2412.13147](https://arxiv.org/abs/2412.13147)；DeepMath-103K [arXiv:2504.11456](https://arxiv.org/abs/2504.11456)

---

## §1 合理性

### 1.1 问题设定：成立，但缺少“研究问题（RQ）”层

v0.4 是“阶段/矩阵”式设计，没有像 v0.1/DPO v0.3 那样写 RQ 与假设。这会让报告和面试缺少可检验的命题，也容易滑回“把组合基线跑一遍”。建议补 3 个预注册 RQ（示例）：

- **RQ1（数据轴）**：把 OT3 的 length/difficulty 过滤 recipe 迁移到 0.6B/10–15k 规模，是否仍优于随机/GSM8K 同 token 对照？（这正好回答 OT3 论文“小模型是否敏感未知”的公开问题，见 §3.3）
- **RQ2（方法轴）**：在同起点/同题池/同 reward/等样本（或等算力）下，DPO/PPO/GRPO 的 **effect size 与失败模式**分别是什么？BC 对照能解释多少收益？
- **RQ3（结构轴）**：SFT 阶段选出的 PEFT 结构（LoRA r16）在 RLHF 阶段是否仍最优？GRPO 下是否出现 2026 年文献报告的 rank collapse？（见 §3.3）

> [中] `v0.4:L11-13`/§2–§4 无 RQ/假设/预期结论；建议新增 §0.5 或 §2.0。**成本：0.5–1h 文档。**

### 1.2 对照与公平性

**成立的部分**：同起点（选出的最优 SFT）、同 1k prompt、同规则 reward、BC 对照、主表不做 per-arm 过滤、KL 报告——方向正确。

**问题（阻塞）**：

- **[B2-1 阻塞] 等算力口径与 P3 预算自相矛盾。** `v0.4:L93`“端到端 6h/臂（6h 封顶，含数据生成/rollout，不含评测）”；`v0.4:L107` P3 只 14–18h（DPO+GRPO+PPO+BC 含 gate）。4 臂×6h=24h > 18h。要么 DPO/BC 实际远短于 6h（那“等算力”不成立），要么 P3 应 ≥24h（总预算会破 80h 上限）。**期望**：给出“算力分配 vs 实际消耗”表（每臂 allocation/上限、实际 GPU-min、生成 token、训练 token、步数），并二选一：
  - (a) 保留“等算力为主”：恢复 v0.1 的补齐规则（DPO 提前完成 → 用剩余预算扩 epoch/β 小扫，取封顶下结果），P3 改 24–27h，并在总预算里体现（同时用 §3.3 的砍组腾出 4–6h）；
  - (b) 改“等样本为主线 + 6h 仅作上限”：明确主表用 equal-generated-token（或 equal-training-token）口径，6h 为 cap，报告各臂实际用时，不再宣称“等算力主”。
- **[B2-2 阻塞] 长 CoT 下 token/步数未校准。** `v0.4:L94` 沿用“200 tok/样本”推出 78/156 步，但 `v0.4:L135` 数据长度是 256–1536 token。按实测 avg 400/600/800 token，1M token 只对应 GRPO **39/26/20 步**、PPO **78/52/39 步**；300 步目标对应 7.7–15.4M 生成 token（8–15× 于“等样本”）；DPO 的 1k×k8 离线采样本身就是 3.2–6.4M token，超过“等样本 ~1M”。**期望**：P0 用实测平均响应长度重新预注册 step/token 预算；定义“等样本 checkpoint = 生成 token 到 1M 的那一步”（存档，不是按步数），并把 300 步的 equal-compute 臂与 ~26 步的 equal-sample 臂分开报。
- **[中] DPO pair 过滤 vs RL “格式错误=0 分”的对齐。** v0.3 用 format-matched 只留双 `####` 对（`projects/dpo-pref-align/README.md:L65`）；v0.4 未重复声明。若 RL 臂把格式错误样本当 0 分负例，而 DPO 臂把格式错误样本直接丢弃，则“同一 reward”下两臂训练分布不同。**期望**：显式写“DPO rejected 是否保留格式错误样本”，并在报告中报三臂格式错误率；或两者统一（推荐：DPO 也保留格式错误 rejected 作负例 + 单独统计）。
- **[中] BC 对照的计算量/token 未对齐。** `v0.4:L90`“正确样本继续 SFT（1 epoch）”。BC 的样本数、token、步数与 DPO/GRPO/PPO 都不同，且“选正确样本”与“多训 1 epoch”两个因素混在一起。**期望**：BC 用与 DPO chosen 相同的 pairs/样本数，报告 token/步数；并注明它只隔离“算法 vs 正样本继续 SFT”，不等于“多训练”对照。
- **[B4 相关] 训练难度 band 与主表测试难度错配。** `v0.4:L79` 只留 pass rate 0.2–0.8 的 1k prompt；主表 `MATH-500/GSM-Symbolic/LiveMathBench` 对 0.6B 预计更难（须 pilot 实测；若 MATH-500 只有 10–20%，训练题“可解”而测试题“多不可解”）。**期望**：在 P0 报告训练池 pass-rate 分布 vs 各 benchmark 的实测/估计 pass-rate；预注册两类分析：(i) 在“难度匹配子集”（MATH-500 的 easy/MATH-level 1–3 子集，或 RLHF dev band 内）报一次；(ii) 明确主表结论只覆盖“相对起点 SFT 的增量”，不宣称跨难度泛化。

### 1.3 selection、checkpoint 与统计口径

**成立**：selection dev 300（SE≈2.9）、pairwise McNemar/bootstrap 而非两个独立准确率、CI 跨 0 选成本低者、禁 test tie-break、selection 数字只进附录、主结果用 6h 末步、dev 只 gate/早停——这些是 v0.4 的亮点，方向正确。

**问题**：

- **[中] winner's curse 未量化。** 8 个配置在 dev σ≈2.9 上取 max，期望虚高 ≈1.4σ≈**+4 点**；设计只写“CI 跨 0 选便宜者”，但没写“选中者在 dev 上的分数不可引用”。**期望**：在 §3 加一句“selection dev 仅用于选 cold start，任何 dev 数字不得进入主表/简历；选中者的预期虚高幅度约 +4 点（8 配置、σ≈2.9）”，并规定报告只引 final test。
- **[中] McNemar 的解释边界。** 配对检验只回答“这两个**已训练好的 checkpoint** 在 300 题上的差异是否大于抽样噪声”，**不覆盖训练随机性**；8 个配置各 1 seed 时，方法间 1–2 点差异既可能是方法，也可能是 seed（项目 1 实测 A1 两 seed 差 1.14 点）。**期望**：明确写成“工程选型，不做方法显著性声明”（v0.4 已部分做到），并补“对 top-2 配置补 seed 43（或至少对选中者）”，否则“最优 SFT”这个说法在面试里站不住。
- **[B4-1 阻塞] 全文缺“统计功效 + seed 计划”章节。** v0.1 原有“主对比 1 seed；|Δ|>1.4 且可疑时补第二 seed；prompt 级 cluster bootstrap；表述‘未观察到显著差异’”（v0.1 统计段），v0.4 丢失。而 RLHF 主表恰恰最需要它：MATH-500 n=500、discordance 8–15% 时 80% power MDE≈**3.5–4.8 点**，1M token/单 seed 的效应很可能落在 3 点以内。**期望**：新增 §“统计计划”：主端点=各 benchmark pass@1 的 paired cluster bootstrap 95% CI（按题聚类）；给 MDE 表；预注册“CI 跨 0 → 报 effect size + 失败模式，不做方法排名”；至少对“选中 SFT + 一个 RLHF 臂”补 seed 43（+4–6h，见 §3.3 砍组腾预算）。
- **[B4-2 阻塞] 早停阈值在噪声内。** `v0.4:L74` 早停条件“dev pass@1 连续 50–100 步无提升且 < SFT−1.4”。dev SE≈2.9，1.4 点≈**0.48σ**，会因噪声随机触发；且“连续 50–100 步”需要每步/每 N 步跑 300 题 dev，成本（HF generate 约 0.5–1h/12 次）未计入 6h。**期望**：早停改用“dev 配对 bootstrap CI 下界 < SFT−X（X≥3≈1σ）”或“连续 2 次评估的差均 < −2×SE”；写明 dev 评估 cadence 与成本是否含在 6h 内；早停后主结果按实际步数报（v0.4 已写，保留）。
- **[低] 8 配置配对检验的多重比较。** v0.4 `L68` 已注明“仅工程选型、不做显著性声明”，可接受；建议同时报 Bonferroni/Holm 校正后的 p 或直接报 CI（成本 0）。

### 1.4 数据切分与防泄漏

**成立**：五路互斥、先跨库去重再切分、13-gram + 语义近邻、selection/RLHF dev 只进附录、最终 test 只评一次——这是强项。

**问题**：

- **[B3 阻塞] OT3 同题多答案 → 必须“题目级”切分。** OT3 recipe 以“每题多答案采样”为 scaling 轴（论文 16×；公开解读见 §0.5），1.2M 行里同一道题可能有多条不同 trace。`v0.4:L30` 写“先跨 OT3/DeepMath/OpenR1/GSM8K 全库去重，再切分”，但没有定义**去重粒度/切分粒度**。若按行去重、按行切，RLHF 1k prompt 的同题不同解可能出现在 SFT train 里（SFT 已见过题面 + 另一个解），Phase B 的“留出”不成立；selection dev/RLHF dev 也会被污染。**期望**：新增“题级分组 SOP”：对题面做规范化 hash（去空白/标点/LaTeX 归一）→ 以 hash 分组 → **先按组切分，再在组内选样本**；报告：原始行数、去重后题数、每题平均答案数、跨 split 重复组=0 的断言；对 RLHF 1k/两 dev/最终 test 的题面分别与 SFT train 做 13-gram + 题级 hash 双检查。
- **[中] selection dev 是 in-distribution，test 是 OOD。** selection dev 从训练数据源留出，用于“选在训练分布上最优的 cold start”是合理的；但它与 MATH-500 等主表的分布差异很大，**选出的“最优 SFT”不保证是主表最优**。**期望**：明确写“selection 目标是 cold-start 适配（同分布），主表只用于最终报告，不做重选”；不要在报告里写“选出了主表最优 SFT”。
- **[中] A6 与 A1 的归因混淆。** `v0.4:L54` 把“GSM8K 同配方（token 对齐）”与“OT3 子采样到 GSM8K token 预算”塞进同一格 A6；两者是不同的训练数据（GSM8K vs OT3-subset），一个格装不下。**期望**：A6 = GSM8K 训练（可直接复用项目 1 已审计 A1，若配方一致；否则重训并写明差异）；新增 A6′ = OT3 子采样到 ~2.9M token 的对照（或反之，把 GSM8K 重复到长 CoT token 预算，注明=多 epoch，解释力弱）。并把每组训练 token/epoch/max_len 写进表（见 B5）。
- **[低] 13-gram 阈值/实现**：项目 1 有 `data/check_contamination.py` 可复用；建议明确 n=13、归一化规则、语义近邻用何模型/阈值、报告“题干/题干+答案”两档（项目 1 的 0.23%/0.76% 口径）。

### 1.5 reward verifier 是否可信

**成立**：训练 verifier 与评测 verifier 两套独立实现、分别单测、版本号写入 results、invalid ≤2% 才可用主表、模型 parse-fail 计 incorrect 并单独报告——这是 v0.4 相对多数学生项目的核心优势。

**问题（阻塞）**：

- **[B1 阻塞] RLHF 的 gold 答案来源未定义，且 OT3 答案本身可能不可信。** `v0.4:L24` 写“RLHF 训练池：新数据训练池留出的 1k prompt（OT3/DeepMath，答案可规则验证）”；`v0.4:L32` 只规定“per-dataset extractor + 数值归一化 + 覆盖率 ≥95% + 弃题统计 + 人工抽检 50–100”；`v0.4:L73` “reward：规则答案正确性 0/1”。这里的“可规则验证”只回答了**能否抽取**，没有回答**gold 从哪来、是否正确**。OT3 是 QwQ-32B  distill 数据，公开解读显示其最终 recipe **跳过答案验证**（答案过滤策略均未稳定优于不验证）；如果 RLHF 池的 gold 直接取 OT3 响应里的 `\boxed{}` 答案，则 reward 的标签噪声 = teacher 的错误率，且 three-arm 共享同一噪声源——结论会变成“三方法对同一噪声 reward 的鲁棒性”，而不是“三方法在正确 reward 下的对比”。**期望**：新增“RLHF gold 来源与噪声 SOP”：
  1. gold 优先级：**DeepMath（有验证答案）> 源数据集答案（OpenR1/NuminaMath 映射）> GSM8K/MATH-train**；OT3 只有在能映射回源答案时才进 RLHF 池；
  2. 若必须用 OT3：用 16 采样多数票或独立 verifier 复核，并**分层抽检 100–150 条（按数据集×答案类型×难度）报 gold 噪声率**，预注册阈值（如 ≤5% 才进主表；>5% 时报告“reward 噪声敏感性分析”）；
  3. 报告“reward 噪声对三臂的影响”（可作为 §3.3 的低成本创新点：在离线 DPO/短 GRPO 上注入 5%/10% 标签翻转看排序是否翻转）；
  4. 回退：若 OT3 gold 无法净化，**RLHF 池改用 DeepMath 为主**（DeepMath-103K 本就有 difficulty 5–9 与可验证答案），OT3 仅作 SFT——这与 v0.4 `L20` 的“DeepMath 可选”互换，代价是多一点数据转换、收益是主结论可信。
- **[中] “覆盖率 ≥95%” ≠ “正确率足够”。** 期望：分别报 extractor coverage（可抽取比例）与 gold-noise（抽检错误率）；弃题统计按数据集/题型分解。
- **[中] 只测最终答案，不做 reward-hacking 审计。** 0/1 终局 reward 下，模型可能通过格式/答案抽取边界“作弊”（例如 reasoning 与 final answer 不一致、靠猜、长度膨胀）。v0.4 的 PPO gate 有长度/熵，但 GRPO/DPO 没有对应审计。**期望**：对三臂各抽 50–100 条训练/评测输出做“final answer 是否由 reasoning 支撑”的人工审计 + 报告长度/格式分布；作为失败模式分析的一部分（成本 2–3h 人工）。

### 1.6 “伪结论”风险清单（面试官会顺着这些问）

| # | 风险 | v0.4 现状 | 影响 | 修复建议 |
|---|---|---|---|---|
| 1 | **selection 选优偏差** | 300 题+配对+CI 跨 0 选便宜者（`L64-68`），但未量化 winner's curse | 中：仅影响“最优 SFT”叙事，不影响 RLHF 臂间公平（同一起点） | 只引用 final test；补 seed 复核；报告虚高幅度 |
| 2 | **训练 band vs 测试难度错配** | band 0.2–0.8（`L79`），主表难度未测 | 高：可能出现“训练 reward ↑、主表不动”的假负结论/或把 easy 收益当泛化 | 难度分布审计 + matched-difficulty 子集 + 预注册“不宣称跨难度泛化” |
| 3 | **1 seed / 无功效** | 全文无统计功效章节（v0.1 有，v0.4 丢） | 高：三方法差异可能全在 seed 噪声内 | 补 MDE 表 + 1 seed 声明 + 1 个重复 seed |
| 4 | **reward 标签噪声** | 未定义 gold 来源（B1） | 高：reward 错 → 三臂结论不可解释 | 见 §1.5 |
| 5 | **早停/选点不等算力** | 早停阈值 0.48σ（B4-2）；早停后各臂实际算力不同 | 中：若 PPO 早停、DPO 跑满 6h，“等算力”名不副实 | 报实际消耗；主表用封顶/实际停点并注明；早停阈值加严 |
| 6 | **parse-fail 混入主表** | 模型输出 parse-fail 计 incorrect（`L39`）并单独报告——方向对；但未在 metrics 表里固定 | 中：不同臂的格式遵循变化会改变 pass@1 但被误读为推理差异 | 主表并列“pass@1（parse-fail=incorrect）”与“pass@1|可解析”；报告 parse-fail 率 |
| 7 | **GSM8K 只附录** | 主表新基准、GSM8K 附录（`L26`） | 低–中：可能出现“新数据在 GSM8K 上更差”被淡化 | 附录必须双列（新数据优势/旧数据优势），不挑数字；A6/A1 同表 |
| 8 | **DPO pair acc 端点缺失** | 简历 bullet 提 pair acc/Δlogp（`L145`），但 §4 无该端点定义 | 低–中：DPO 是否学到偏好信号无法佐证 | RLHF dev 上定义 pair acc/margin/Δlogp（tie=0.5，prompt 级 cluster bootstrap） |

---

## §2 完整性

### 2.1 对照/消融缺口

**必须补（低成本）**：

1. **seed 对照**：选中 SFT + 1 个 RLHF 臂补 seed 43（或者只补 DPO，因 DPO 最便宜）；否则“三方法差异”无法归因。
2. **BC 的 token/样本对齐**（见 §1.2）。
3. **数据过滤对照**（2 组 SFT，或替换低价值 A2/A3）：OT3 论文的 length/difficulty 过滤是其核心 recipe 结论之一，且论文明确说“用小模型是否敏感未知”——在 0.6B 上做 2 组（比如 fixed-token 预算下 “length-filter vs random” 或 “difficulty-band vs random”）是**低成本、可归因、可写进简历**的对照，比再跑一遍 LoRA r64/DoRA 更有价值（项目 1 已在 GSM8K 上证明 rank 饱和、DoRA 无收益）。
4. **reward-hacking 对照（可选）**：随机 reward 或“仅格式正确” reward 的短 GRPO 对照（1 个 1–2h 小 run）——公开工作（Spurious Rewards, 2025）显示 RLVR 可能被虚假奖励信号“推高”，一个对照能显著提升面试可信度；若时间紧可只做审计不做训练。

**可砍**：

- **1.7B 全参 C3**：成本 ¥9–30 + A100 依赖 + 环境/调试风险，换来的结论只是“全参上限”；1.7B LoRA C1 已能给“同配方规模趋势”。建议默认砍，留作余量触发。
- **A2 LoRA r64 / A3 DoRA**：项目 1 已证明在 0.6B/GSM8K 上 rank 饱和、DoRA 无收益；在新数据上复跑 2 组（1 seed、300 dev）大概率仍是“未观察到显著差异”，信息量低。建议保留 1 组（A2）作复现，另一组换成数据过滤对照。
- **QLoRA 已砍**（对），**1.7B DoRA 已砍**（对）。
- **LiveMathBench 若成为纯长尾成本**：可保留 200 题版本或降为附录（主表用 MATH-500 + GSM-Symbolic 足够支撑“数学推理”叙事）；省 1–2h 评测。

### 2.2 指标缺口

| 类别 | v0.4 有 | 缺（建议补） |
|---|---|---|
| 主指标 | pass@1（贪心） | **pass@k 协议未定义**（k=4/8？哪些 benchmark/臂？T=0.8？采样数？CI？）——`L108` 只写“pass@k 最终”、`L145` 提 pass@4 |
| 能力 | 各 benchmark pass@1 | **通用 ppl/遗忘**（项目 1 的 2000 段中文 holdout 可直接复用，约 5–10min/checkpoint）——后训练面试必问“有没有损害通用能力” |
| 格式 | 评测 SOP 有 invalid/parse-fail 定义（`L39`） | 未进指标表；未规定三臂的格式错误率对比 |
| 训练动态 | 简历 bullet 提 zero-var/熵/KL/长度/PPO value/DPO pair（`L145`） | 未规定日志 schema 与图表清单；未规定 per-arm 报 `rollout 数/生成 token/梯度步`（v0.2 有，v0.4 丢） |
| 效率 | — | **每 +1 点 pass@1 的 GPU-h / 生成 token**（等算力结论的关键数字） |
| 统计 | 只有 selection 的配对检验 | 主表 CI、MDE、多 benchmark 的校正/预注册主端点 |

### 2.3 数据/评测缺口

- **数据卡缺失**：OT3 子集的来源混合比例、难度/长度分布、题型分布、答案格式率、去重前后题数、弃题数、license——这些是“数据工程”叙事的基础，成本 2–3h（pandas 统计）。
- **benchmark 子集规则缺失**：GSM-Symbolic“500 子集”如何抽（模板/实例/随机种子）？LiveMathBench“En 200–300”取哪些 track？MATH-500 固定 500 无问题。**期望**：预注册抽样规则并固定文件 hash。
- **评测引擎一致性**：`v0.4:L108` 评测用 vLLM（Linux）；本地 dev/冒烟用 HF generate。vLLM vs HF 的 tokenizer/停止条件/数值差异会让同一 checkpoint 的分数差 0.5–2 点；且 DoRA/AdaLoRA 在 vLLM 中通常需要 merge（项目 1 已踩过 DoRA merge 的坑：`main_table.md:L12`）。**期望**：写“评测 SOP：merge 规则、engine/版本、prompt 模板、停止条件、每 benchmark 的 gold 回放”；至少 1 个 checkpoint 用 HF 和 vLLM 双评，报告差异。
- **污染检查范围**：`v0.4:L31` 对新数据与四基准做 13-gram + 语义近邻——好；但需明确 **以题级 hash 去重为前提**（B3），并报告“污染率 + 检查方法 + 是否含题干/答案两档”。

### 2.4 文档/复现性缺口（portfolio 项目这是交付物本身）

- 缺 artifact 清单：`configs/*.yaml`、`data/*.py`（converter/dedup/split/verifier 单测）、`results/*.json`、`metrics.jsonl` schema、seed/commit hash、环境 pin（torch/CUDA/peft/trl/math_verify 版本）、data card、analysis notebook。
- 缺“训练日志/曲线”清单：reward、KL、entropy、response length、zero-var、value loss/EV、GPU-h、step time。
- 缺 **license 汇总表**（OT3 Apache-2.0、DeepMath MIT、OpenR1 Apache-2.0、GSM-Symbolic 仅评测/不重分发等）与“是否可公开数据派生/模型权重”的说明。
- 缺报告结构（主表/附录/失败分析/复现命令）与“最终 test 只评一次”的审计记录。

### 2.5 必补 vs 可砍汇总

| 优先级 | 项 | 类型 | 估计成本 |
|---|---|---|---|
| 必补（阻塞） | B1 gold 来源与噪声；B2 算力/样本口径；B3 题级切分；B4 统计功效+早停+难度错配；B5 每组 token 表/A6 定义；B6 指标表（ppl/遗忘、parse-fail、pass@k） | 文档+P0 证据 | 文档 4–6h；P0 数据统计 2–4h；不额外租卡 |
| 必补（建议强） | seed 复核（选中 SFT + 1 RLHF 臂） | 计算 | +4–6h（由砍 C3/A2/A3 腾出） |
| 建议强 | 数据过滤对照（2 组 SFT） | 计算 | +1–2h 租用 |
| 建议强 | RLHF 结构臂（GRPO r64 或 DoRA，短预算/失败分析） | 计算 | +2–4h |
| 建议 | reward 噪声敏感性/虚假 reward 对照 | 计算/人工 | +2–4h |
| 建议 | pass@k 协议、数据卡、artifact 清单、评测双引擎校验 | 文档/少量 GPU | 2–4h |
| 可砍 | C3 1.7B 全参（A100）、A2/A3 中 1 组、LiveMathBench 全量 | 预算 | 省 ¥9–30 + 4–6h |

### 2.6 其它一致性小问题（低严重，但会被面试/审稿抓）

- `v0.4:L105` “P1 0.6B SFT **8 组**（含 A6）”：0.6B 实际只有 A0/A1/A2/A3/A5/A6 六格，其中 A0 不训练；1.7B 的 C1/C3 在 P2。措辞应改为“0.6B 5 个训练配置 + 基座评测”。
- `v0.4:L96` “两臂都报 KL”应为“三臂”（DPO/PPO/GRPO）。
- `v0.4:L123` 存储“200GB+；OT3 28GB、OpenMathReasoning 49.6GB 流式子集”：S 计划不用 OpenMathReasoning（`L20-21` 只有 DeepMath/OpenR1 备选），此处引用会让人以为要下 49.6GB；建议改为实际用到的数据集。
- `v0.4:L58` “按 token 预算封顶”的 token 预算数值未定义；与 B5 一并补。
- `v0.4:L112` 3 周 MVP 含 A6/C1/DPO/GRPO/BC，但不含 PPO——与 `L13` “若时间紧执行 3 周 MVP（约 29–38h，不含 PPO 主表）”一致，OK；建议默认就把 MVP 当主计划（见 §4）。
- `v0.4:L145` 简历 bullet 提“12G/24G 选型建议”，但设计未把“显存/吞吐实测”列为交付物；建议加显存/step time 表（项目 1 已有类似表可复用）。

---

## §3 创新性

### 3.1 相对 2025–2026 公开工作的增量

| 公开工作 | 已覆盖什么 | 对本设计的含义 |
|---|---|---|
| **Is DPO Superior to PPO?**（ICML 2024） | 大规模系统比较 DPO/PPO，结论 PPO 通常更强、DPO 对 OOD 偏好数据敏感 | “DPO vs PPO 对比”本身不新；0.6B/1M token 的小规模对比只能算“工程复现”，必须靠控制/分析取胜 |
| **Tülu 3**（2024/2025） | 完整公开后训练 recipe：SFT→DPO→RLVR，含数据/评测/复现 | 设计其实是在复刻其“阶段”结构；增量需落在“小模型 + PEFT + 单卡”的边界与失败模式 |
| **Understanding R1-Zero-Like Training**（2025）、DAPO/GSPO 等 | GRPO 的长度/难度偏置、零方差、clip 设计 | 设计已处理 zero-var/gate；但没有利用“长度偏置/难度偏置”做分析，也没有和这些修正方法对照 |
| **OT3 数据 recipe（ICLR 2026）** | 1.2M 数据的过滤/采样/教师选择；明确“小模型是否敏感未知” | **现成的低成本增量**：把 length/difficulty filter 迁移到 0.6B/10–15k 并做固定 token 对照，就能回答论文留白（§3.3-①） |
| **Structure Over Scale（ICML 2026 workshop oral）** | GRPO 下 LoRA rank collapse（8B / DeepMath-Hard：r64 73.1%→r128 4.7%）；DoRA 稳定；SFT 无此现象 | **现成的低成本增量**：本项目恰好有 PEFT 专长 + SFT→RLHF 链，可测“SFT 最优结构是否在 RLHF 阶段仍最优 / 0.6B 是否 rank collapse”（§3.3-②） |
| **LIMO（2025）/ s1** | 小数据（817/1k 样本）SFT 的强推理 | 本设计 10–15k 数据可顺带报“数据量-效果”曲线；也可作为“数据选择 vs 数据量”讨论 |
| **Does RL really improve reasoning?**（NeurIPS 2025） | 质疑 RL 是否真正扩展能力边界 | 提醒：报告必须区分“分布内可解题提升”与“新难度泛化”（对应 §1.2 难度匹配） |

**结论**：v0.4 原样 = “新数据 + 方法轴复跑 + 三方法对比”的**组合基线**，创新性 2/5。它的价值主要在“完整链路 + 方法学纪律 + 工程实现”，而不是新发现。但这恰恰是**两个低成本增量可以补的**——而且都复用用户已有资产（项目 1 的 PEFT 结论、已读的 OT3/filter 材料），不需要额外大算力。

### 3.2 为什么“跑组合基线”风险大

- 三方法对比的预期效应在 0.6B/1M token 上很可能很小（MDE≈3.5–4.8 点），若三臂都只涨 0–2 点，报告会变成“未观察到显著差异”，简历数字虚；而“负结果”只有在**有机制分析**时才值钱（失败模式、zero-var、长度偏置、reward 噪声、结构效应）。
- 因此，把预算从“多跑 2 个 SFT 方法组”挪到“2 个机制分析/对照”，是把项目从“课程作业”抬到“可讲研究”的最高性价比操作。

### 3.3 低成本提升创新性的建议（按性价比排序）

| # | 改动 | 具体做法 | 增量成本 | 创新收益 | 风险 |
|---|---|---|---|---|---|
| ① | **数据过滤 recipe 的小模型迁移** | 固定 token 预算（如 3M），3 组：OT3 随机 / length-filter / difficulty-band（或 2 组即可）；报 MATH-500/GSM-Symbolic + 训练 token | 2 组 SFT ≈ **1–2h 租用**（替掉 A2/A3 之一） | 直接回答 ICLR 2026 论文“小模型敏感未知”；数据工程叙事强；面试可讲“过滤方向在 0.6B 上反直觉” | 低；若结果无差异，也是可讲的负结果 |
| ② | **SFT→RLHF 的 PEFT 结构迁移 / rank collapse 复现** | 在 GRPO（或 DPO）臂加 1 个结构变体：LoRA r64（或 DoRA r16）；只做 2–3h 短预算 + 失败分析（长度/熵/崩溃点），不必跑满 6h | **2–4h**（余量/砍 C3 腾出） | 接住 ICML 2026 热点；复用项目 1 的 PEFT 专长；若 0.6B 不复现 rank collapse，也是“规模边界”结论 | 中：短预算下可能只是没信号；写成“pilot/失败分析”即可 |
| ③ | **verifier 噪声与奖励欺骗分析** | (a) 对 DPO 或短 GRPO 注入 5%/10% 标签翻转，看排序是否翻转；(b) 三臂各抽 50–100 条审计 final-answer 是否由 reasoning 支撑、长度是否膨胀 | 人工 2–4h + 少量 GPU | 把“reward verifier”从工程细节变成研究点；面试官最常问“reward 可信吗” | 低 |
| ④ | **难度-band 与主表错配的量化** | 报告训练池 pass-rate 分布、各 benchmark 实测 pass-rate；在 matched-difficulty 子集上再报一次 | 数据统计 1–2h；评测不变 | 避免“训练涨测试不涨”的伪结论；体现实验设计成熟度 | 低 |
| ⑤ | **虚假 reward 对照（可选）** | 1 个短 GRPO run 用随机 reward 或仅格式 reward，证明“收益不是任何信号都行” | 1–2h | 高话题度（Spurious Rewards, 2025） | 低；时间紧可只做审计 |
| ⑥ | **效率/边界分析** | 每 +1 点 pass@1 的 GPU-h/生成 token；12G/24G 显存/吞吐实测 | 0（已有日志即可） | 支撑“12G/24G 选型建议”bullet | 低 |

> 建议的**新一句话定位**（比“三方法对比”更耐问）：
> **“在 0.6B/单卡预算下，把公开推理数据 recipe 与 RLHF 方法放到同一受控协议里，测三件事：数据过滤选什么、SFT 最优 PEFT 结构是否迁移到 RLHF、以及小规模 RLHF 的真实效应量与失败模式。”**

### 3.4 是否值得写技术博客/简历

- **值得**，但定位必须是“**工程学 + 负结果 + 可复现实验**”，不是“SOTA/方法排名”。博客结构建议：数据 pipeline 与防泄漏 → 评测 verifier 的坑 → SFT 选优与统计 → 三方法公平性协议 → 失败模式（PPO 崩、GRPO zero-var、DPO 长度偏置、rank collapse）→ 结论边界。这个结构对后训练岗（数据、RL、评测三个方向）都好用。
- 若只跑出“三臂都不显著”且没有机制分析，博客/简历价值会很低——这正是 §3.3 要补分析的原因。

---

## §4 可行性

### 4.1 算力/显存/工程

| 项 | 判断 |
|---|---|
| 本地 12G / 0.6B LoRA 长 CoT（1536） | 可行：项目 1 在 768 下 LoRA 峰值 5.82GB、全参 6.78GB；1536 下 LoRA 约 7–8GB、全参可能 9–11GB（边界）。**P1 在 4090 跑，本地只做冒烟**，可行 |
| 12G 本地 PPO/GRPO 冒烟 | 可行（0.6B + LoRA + ref 用 `disable_adapter()`/双 adapter），但 HF generate 在 5070 约 150–300 tok/s，长 CoT 冒烟要按分钟计；只做小规模单测 |
| 4090 24G | 0.6B 全参/1.7B LoRA/vLLM 均可行；PPO（actor+ref+value head）共享 backbone 时约 8–10GB，可行 |
| A100 40G / C3 1.7B 全参 | 可行（8-bit AdamW + grad ckpt），但**建议砍**（见 §2.1），省 ¥9–30 与 A100 环境依赖 |
| vLLM | 仅 Linux：评测/rollout 只能在租卡侧用；Windows 本地只能用 HF generate → **同一 checkpoint 双引擎分数要校准**（§2.3） |
| 数据下载/存储 | 本地 C/D 盘 258/503GB 空闲，够；租卡侧每次会话都要重下 OT3（约 28GB），按 5–20MB/s 计 **0.4–1.6h/次**，且需 snapshot；`v0.4:L123` 的 200GB 估算含未使用的数据集，应改 |
| 环境 | 本地 torch 2.11+cu128/sm_120 与 4090 的 CUDA 镜像不同 → 不要硬编码；要求 pin requirements + 双环境冒烟脚本 + 模型/数据版本号写入 results |

### 4.2 时间与人力（最大风险，不是卡时）

- 用户可投入：每周 15–20h（路线图口径），5–6 周 ≈ **75–120 人时**。
- 设计隐含工作量粗估：数据 pipeline/转换/题级去重/五路切分 20–25h；训练+评测 verifier（math_verify 单测/回放/两套实现）15–25h；评测 harness（4 benchmark + 统计）20–25h；DPO 8–10h；GRPO 12–18h；**PPO 20–30h**；RLHF infra/日志 8–10h；跑实验/看 log 10–15h；分析/报告/简历 20–25h → **约 110–160 人时**，超预算 1.3–2×。
- `v0.4:L104` P0 “本地 10–18h”只是 **GPU wall-clock**，不是开发工时；W1 里同时完成数据 pipeline + 两套 verifier + 三算法单测 + 冒烟，按单人不现实（尤其 Windows 本地 + 首次长 CoT 数据）。
- **外部关键路径**：用户尚未开放优云智算权限；设计默认“权限开放后 1h 冒烟→P1”，但权限/实名/余额/镜像可用性任一延迟都会挤压 5–6 周窗口；且 1 月中到岗意味着 12 月中就该有简历 v2 素材。
- **结论**：按“每周 15–20h 单人”算，**5–6 周原方案不可行**；可行的是“**4 周收窄主线 + PPO/1.7B 全参/pass@k 作 stretch**”，或“**3 周 MVP + 2 周分析/写作**”。

### 4.3 预算核对

| 项 | 设计 | 我的核对 |
|---|---|---|
| 租用 GPU h | 46–62 ×1.2 = 55–74h ≤80h | 算术 ✓；但 1.2 余量对“首次 Linux 环境 + 手写 PPO + dev 评估 + 数据下载/重跑”偏薄；现实 **65–90h** 更稳妥 |
| 成本 | ¥75–171 ≤400 | 算术 ✓（4090 ¥1.2–1.9/h + A100 ¥3–6/h）；若平台实价 ¥2.4/h（4090）+¥8/h（A100），约 **¥156–255**，仍 ≤400；**建议按 ¥250 做心理预算**，¥400 为硬上限 |
| 止损 | `L114` 先砍 C3 → PPO 4h → A6/G → 1.7B | 方向对；建议把“砍 C3/A2/A3”**前置为默认**，把“PPO 降级为失败分析”作为默认风险预案，而不是事后止损 |
| 隐形成本 | — | 租卡空闲/排队/快照/数据下载/重复调试；建议“按会话设硬上限（如 6h/次）+ 用完即关 + 每阶段结束打快照” |

### 4.4 PPO 专项风险

- 手写 PPO（GAE γ=1/λ=0.95、clip 0.2、value coef 0.5、entropy 0.01、KL 0.02、共享 backbone + scalar value head）在 0.6B 上**实现难度中等、调通难度高**；最大风险不是公式，而是：response mask/长度对齐、KL 参考分布、rollout 的 logprob 重算、value head 初始化与归一化、NaN/熵坍缩。
- **建议**：(a) 本地先写 + 单测（policy=ref 时 KL≈0、GAE 手算小例子、clip 比例、advantage 归一化）；(b) 用 TRL 的 PPO（或 verl/OpenRLHF）在 10–20 步小规模**交叉验证**自己的实现（不要求同分数，只要求趋势一致）；(c) 设 2–3 天 timebox，超时默认“PPO 失败分析”并保留 DPO/GRPO 主表（v0.4 `L97/L113` 已设计降级，保留）。
- 计算侧：`v0.4:L97` gate“value loss ↓≥30%、EV≥0.10、reward 降幅 ≤5%、熵>0.5×初始、长度<2×SFT、dev pass@1≥SFT−1.4”方向对；其中 **reward 降幅 ≤5%** 在 3200 样本下 SE≈0.9%，不算松；**dev pass@1≥SFT−1.4** 又踩了 0.48σ 的噪声阈值（同 B4-2），建议改为 dev 配对 CI。

### 4.5 缩减 30–50% 的最小可交付（建议）

**Tier-1（必交，约 3 周，租用 ~20–26h，成本 ~¥35–65）**

1. P0：数据转换/题级去重/五路切分/污染检查/数据卡；训练 verifier + 评测 verifier（math_verify）两套单测与 gold 回放；N1 两阶段采样（可用元数据+500 题校准替代全量 G=8，省 3–4h）。
2. SFT：A1（OT3 主数据）、A6（GSM8K 同配方；优先复用项目 1 A1 若配方一致）、A5（0.6B 全参，可选）、1 个数据过滤对照（§3.3-①）。
3. RLHF：DPO + GRPO + BC，同起点/同题池/同 reward/等样本 ~1M（按 P0 实测长度预注册步数）+ 6h cap；PPO 只做 2–3h pilot/gate，失败即写失败分析。
4. 评测：MATH-500 + GSM-Symbolic（+ GSM8K 附录）；通用 ppl/遗忘；格式/parse-fail；统计 CI；最终 test 只评一次。
5. 报告：数据卡、verifier 审计、泄漏检查、难度分布、三臂/BC 结果、失败模式、复现命令、简历 bullet（只写最终 test 数字）。

**Tier-2（stretch，+1.5–2 周，+15–25h）**：PPO 完整臂；C1 1.7B LoRA（+C3 若 A100 有余量）；LiveMathBench；pass@k；第二 seed；RLHF 结构臂（§3.3-②）；reward 噪声敏感性（§3.3-③）。

**50% 缩减（只剩 3 周且每周 10h）**：Tier-1 去掉 A5/数据过滤对照/1.7B，只留 A1+A6+DPO+GRPO+BC+MATH-500/GSM-Symbolic+数据/verifier 分析（约 18–22h 租用）；此时项目叙事是“受控的 0.6B SFT→DPO/GRPO 工程对比 + 数据/verifier 工程”，仍强于“只做 DPO”。

### 4.6 若必须保住 80h 上限

- 砍 C3（A100）、砍 A2/A3 之一、砍 LiveMathBench 全量、pass@k 只跑 DPO/GRPO 两臂 → 省 6–10h 租用 + 4–6h 评测；
- 加 seed 复核（+4h）与数据过滤（+2h）后仍在 60–70h 区间；建议把 55–74h 的“设计预算”改为 **“目标 60–75h、硬上限 80h、每阶段 gate”**。

---

## §5 面试官视角与简历

### 5.1 会加分还是减分

**加分**（后训练岗真实需求）：

- 端到端 ownership：数据 pipeline/去重/切分 → SFT 选优 → RLHF 三方法 → 评测/统计 → 报告，这在实习生里稀缺。
- 有方法学纪律：同起点/同题池/同 reward、BC 对照、评测 verifier 与训练 verifier 分离、预注册/回退、selection/test 隔离、13-gram 污染检查——这些比“我跑了 DPO”值钱得多。
- 手写 PPO/GRPO + verifier + 单卡预算管理：贴合“在有限资源下做后训练”的岗位现实。
- 负结果与调试故事（AdaLoRA 两 bug、DoRA merge、format 抽取）在项目 1 已有，项目 2 若继续保留会很有说服力。

**可能减分**：

- 如果只呈现“跑组合基线”且三臂都不显著 → 面试官会认为是“课程作业式复现”，深度不足。
- 0.6B/规则 reward/单卡/1 seed 的结论边界若写得过大（“DPO 比 PPO 好”“GRPO 适合小模型”）会立即被追问击穿，反而减分。
- 若 reward gold 来源含糊、题目级切分被问出泄漏，会严重扣分（这是“实验卫生”问题）。

### 5.2 最可能被追问的 5 个问题（及需要提前准备的证据）

1. **“0.6B、1M token、6h/臂，你凭什么说三个方法有差异/没差异？统计功效多大？”**
   准备：MDE 表（n=500、discordance 8–15% → 3.5–4.8 点）、paired CI、1 seed 声明、effect size + 失败模式定位；主动说“不做方法排名，只报本预算下的效应量与工程选型”。
2. **“reward 的 ground truth 从哪来？verifier 误判率多少？如果标签噪声 5%，结论还成立吗？”**
   准备：gold 来源图（DeepMath > 源答案 > OT3 需净化）、分层抽检 100–150 条的噪声率、invalid/parse-fail 率、噪声注入敏感性结果（§3.3-③）。
3. **“8 组 SFT 每组 1 seed，‘最优 SFT’会不会只是噪声？selection dev 300 题够吗？”**
   准备：winner's curse 量化（+4 点虚高）、只用于 cold start 不引 dev 数字、top-2 seed 复核、McNemar 的边界（只测固定 checkpoint）。
4. **“PPO 是你手写的？GAE/value loss/KL/advantage 怎么验证？和 TRL/verl 对比过吗？失败模式是什么？”**
   准备：单测清单（policy=ref KL≈0、GAE 手算例、clip 比例、mask）、TRL 交叉验证趋势、gate 六指标曲线、失败模式（熵坍缩、value 不学、length 爆、NaN）。
5. **“这些结论能推广到 7B/真实业务吗？0.6B 数学规则 reward 与人类偏好差多远？”**
   准备：边界声明（0.6B/1.7B-SFT-only、数学、规则 reward、单卡、1 seed、6h/1M token）；引用 Tülu 3/ICML 2026 的规模结论说明“小模型结论不外推”；强调“工程流程/失败模式可迁移，数值不可迁移”。
6. **（很可能追加）“数据是 QwQ 蒸馏的 OT3，SFT 部分本质是蒸馏复现，你的创新在哪？”**
   准备：数据过滤迁移（§3.3-①）、SFT→RLHF 结构迁移/rank collapse（§3.3-②）、verifier 噪声分析（§3.3-③）三张牌，至少打出一张。

### 5.3 简历怎么写才不虚（边界与禁忌）

**可以写**：

- 一段“数据 + 评测 + 对齐”全链路：数据过滤/去重/题级切分/污染检查 → verifier 两套实现 + gold 回放 + invalid/parse-fail → SFT 选优 → DPO/PPO/GRPO + BC 对照 → 主表 + 统计 CI。
- 控制变量与公平性协议（同起点/同题池/同 reward/等样本/6h cap）、预注册、回退规则。
- 负结果/失败模式（PPO 不稳定、GRPO zero-var、DPO 长度偏置、数据过滤在 0.6B 上不敏感等）。
- 工程约束：12G 本地 + 24G 单卡，手写 DPO/PPO/GRPO + 训练/评测 harness。

**不能写/需限定**：

- 不写 SOTA、不写“首次”、不写“证明了 DPO/PPO/GRPO 谁更好”（除非 CI 支持，且样本/单 seed 仍不足以支撑普适结论）。
- 不写“人类偏好对齐”（本设计是规则 reward 的数学正确性，不是偏好对齐）。
- 1.7B 只能写 SFT 对照，不能暗示做了 1.7B RLHF。
- selection dev / GSM8K 数字只进附录；简历数字只用最终 test，并注明单 seed/单任务/0.6B。
- 不写“8 组方法显著性差异”；写“8 组配对比较 + 成本选型，未观察到超过噪声的差异”才诚实。
- 别把 project 1 已有的结论（LoRA≈全参、AdaLoRA 负结果）包装成 2.0 的新发现；2.0 的新发现应来自新数据/新基准/新分析。

**推荐 bullet 结构（3 条，数字待填）**：

1. 数据/验证器：构建 OT3-math 10–15k 过滤子集（题级去重 `__` 组、污染率 `__`），实现训练/评测两套答案校验（gold 回放 invalid `__%`、标签噪声抽检 `__%`）。
2. SFT 选优：在 `__` 组 PEFT 配置上做 300 题配对选优（+数据过滤对照，`__%` vs `__%`），相对 GSM8K 同 token 对照 MATH-500 `+__`。
3. RLHF：同起点/同题池/同规则 reward、等样本 ~1M token + 6h cap，对比 DPO/PPO/GRPO + BC；MATH-500/GSM-Symbolic `__/__/__`，报告 CI、zero-var/熵/KL/长度与失败模式（PPO `__`）。

> 注：以上 bullet 只有在 B1–B6 + §3.3 至少 1 个分析落地后才成立；否则面试会被问穿。

### 5.4 与项目 1 的叙事关系（建议）

“项目 1：受控 SFT/PEFT 方法轴（发现 LoRA≈全参、AdaLoRA 负结果、评测口径）→ 项目 2.0：把方法学带到新公开数据 + RLHF（数据过滤/验证器/三方法对比/结构迁移）”。两段式比“推倒重来”更可信，也能解释“为什么项目 2 的 SFT 方法轴只是复现检查而非主贡献”。

---

## §6 性价比对比

| 方案 | 周期/租用 h/成本（估） | 简历价值 | 创新/深度 | 主要风险 | 判断 |
|---|---|---|---|---|---|
| **只做 DPO（v0.3）** | 3–4 周；10–20h；¥20–40 | 中（对齐方向，但同质化） | 低–中（偏好数据构造 + 失效分析可讲） | 结果可能不涨 GSM8K；故事单薄 | **时间紧时的保底**：能写出干净的对齐项目，但差异化弱 |
| **只做 SFT 消融（项目 1 复用到新数据）** | 1–2 周；8–15h；¥15–30 | 中（已有项目 1，增量有限） | 低（方法轴已做过） | 数据换了但结论大概率相同；“新数据”叙事单薄 | **不推荐单独做**；可作为 2.0 的子集 |
| **直接复现某论文（如 OT3 recipe@0.6B / DAPO）** | 3–5 周；30–50h；¥60–120 | 中–高（复现有外部参照，可信） | 中（复现 + 小扩展） | 复现口径/算力差距；ownership 低 | **稳但上限低**；适合当 2.0 的一部分 |
| **当前 2.0 原样** | 5–6 周；55–74h（现实 65–90h）；¥75–171（现实 ≤250） | 高（内容最全） | 2/5（组合基线） | 人时超载、PPO/权限风险、结论可能全是 null | **原样不推荐**：性价比中等偏低 |
| **2.0 收窄 + 1–2 个机制分析（推荐）** | 4–5 周；45–65h；¥80–180 | 高（全链路 + 机制分析） | 3.5–4/5（数据过滤迁移/结构迁移/verifier 噪声） | 需砍组、需重新预注册 | **推荐**：每周价值最高，面试有牌可打 |
| **3 周 MVP（Tier-1）** | 3 周；20–26h；¥35–65 | 中–高（SFT→DPO/GRPO + 数据/验证器工程） | 3/5 | 无 PPO/无 1.7B 全参 | **时间紧的默认**：保证 1 月中投递前有可写结果 |

**结论**：

- **值得做**，但**只值得按“收窄 + 机制分析”版本做**；原样硬跑的期望收益（内容全）抵不过完成概率下降。
- 若只剩 3 周或权限迟迟不开：**Tier-1（3 周 MVP）优于只做 DPO**——因为数据/verifier/SFT 选优/DPO/GRPO/BC 的链路已经能讲“后训练全流程”，而只做 DPO 的增量太小。
- 若目标是“稳出论文/复现”：把 §3.3-① 或 ② 单独抽出来做成小复现（3–4 周），风险更低、外部参照更强；但它不覆盖 RLHF 全链路，对“后训练实习”的匹配度略低。

---

## §7 必须修复项与建议

### 7.1 阻塞项（必须修复；大部分文档级，不需 GPU）

| ID | 级别 | 位置（证据） | 现状 | 期望（可验证） | 修复成本 |
|---|---|---|---|---|---|
| **B1** | **阻塞** | `v0.4:L24, L32, L73, L79` | RLHF 1k prompt 写“OT3/DeepMath，答案可规则验证”，但 gold 来源未定义；OT3 公开 recipe **跳过答案验证**，不能默认其 `\boxed{}` 即 gold | §1 新增“RLHF gold 来源与噪声 SOP”：gold 优先级（DeepMath/源答案 > OT3 需净化）；分层抽检 100–150 条报噪声率并预注册阈值（如 ≤5%）；gold 不可净化时 RLHF 池回退 DeepMath；报告 reward 噪声敏感性 | 文档 1–2h + P0 抽检 2–3h |
| **B2** | **阻塞** | `v0.4:L93, L94, L107, L109` | “等算力 6h/臂”×4=24h > P3 14–18h；等样本 78/156 步按 200 tok 推导，与长 CoT（256–1536）不符；DPO 离线采样 3.2–6.4M token ≠ 1M | 新增“算力/样本口径表”（每臂 allocation/实际/生成 token/训练 token/步数/DPO 生成）；二选一：恢复 v0.1 的 DPO 补齐规则并把 P3 改 24–27h，或改“等样本为主线、6h 为 cap”；P0 实测 avg 长度后重推步数；等样本 checkpoint 按 token 预算存档；重算 P3 与总预算 | 文档 1–2h + P0 实测 1h |
| **B3** | **阻塞** | `v0.4:L19, L30, L31` | 五路互斥写“先跨库去重再切分”，但未定义题级粒度；OT3 同题多答案（16× recipe）→ 按行切分会泄漏 | 新增“题级分组 SOP”：题面规范化 hash 分组→按组切分→组内选样本；报告原始行/去重后题数/每题答案数；断言 RLHF 1k、两 dev、test 与 SFT train 的题级 hash 交集=0；13-gram 检查升为题级 hash + 文本双检查 | 文档 0.5h + P0 脚本 1–2h |
| **B4** | **阻塞** | `v0.4:L64-68, L74, L79`；全文缺统计章节（v0.1 有） | 无功效/seed 计划；早停阈值 1.4≈0.48σ 会随机触发；winner's curse 未量化；训练 band 0.2–0.8 与主表难度错配 | 新增“统计计划”：主端点 + paired cluster bootstrap CI + MDE 表（MATH-500 n=500、discordance 8–15% → 3.5–4.8 点）+ 1 seed 声明 + 对选中 SFT/一个 RLHF 臂补 seed 43；早停改“配对 CI 下界 < SFT−X（X≥3）”并写 dev cadence/成本；selection 数字只附录并量化 +4 点虚高；加难度分布审计 + matched-difficulty 分析 | 文档 1–2h + seed 复核 4–6h（由砍组腾出） |
| **B5** | **阻塞** | `v0.4:L45-58, L104-112` | 无“每组数据量/平均 token/epoch/max_len/GPU-h/显存”表；A6 一格混两种方案；§2 未定义 token 封顶；“P1 8 组”与实际不符；200GB 含未用数据集 | 新增 Phase A 每组表（数据源、n、avg resp len、max_len、epochs、train tokens、预计 4090 h、峰值显存）；A6=GSM8K 同配方（优先复用项目 1 A1，若配方一致）与 A6′=OT3 token-matched 二选一明确；补 token 封顶数值；修正“8 组”/“两臂 KL”/存储描述 | 文档 1–2h |
| **B6** | **阻塞** | `v0.4:L108, L144-145`；§5 预算表 | 主指标表缺通用 ppl/遗忘、格式/parse-fail、pass@k 协议、DPO pair acc 端点；简历 bullet 承诺了未定义的指标 | 新增“指标表”：greedy pass@1 + pass@k（k/T/采样数/benchmark/臂/CI）；格式错误率与 parse-fail 率（gold invalid 与模型 parse-fail 分开）；平均长度；通用 ppl（复用项目 1 holdout，5–10min/ckpt）；DPO pair acc/margin/Δlogp（RLHF dev，tie=0.5）；reward-hacking 审计 50–100 条；把 ppl 等成本写入评测预算 | 文档 1h + 评测 +1–2h |

> **复审口径**：以上 6 项均为“文档可写清 + P0 可验证”的项；B1/B4 需要 P0 证据（抽检/实测长度/难度分布），B2/B3/B5 需要在文档里给出可复算的表。修完 + P0 证据后可一次复审。

### 7.2 建议项（按优先级）

| ID | 优先级 | 建议 | 成本 | 收益 |
|---|---|---|---|---|
| S1 | P0 | 新增 RQ/假设与“正/零/负三种结果”的预注册叙事（避免事后编故事） | 1h | 报告/面试逻辑 |
| S2 | P1 | **数据过滤迁移对照**（§3.3-①）：固定 token 下 OT3 random vs length-filter（或 difficulty-band）2 组 | 1–2h 租用 | 创新性/数据叙事 |
| S3 | P1 | **RLHF 结构臂**（§3.3-②）：GRPO LoRA r64 或 DoRA r16 短预算 pilot，测 rank collapse/结构迁移 | 2–4h | 接 ICML 2026 热点；复用项目 1 |
| S4 | P1 | **verifier 噪声/奖励欺骗**（§3.3-③）：标签翻转敏感性 + 50–100 条审计 | 2–4h | 面试必问项 |
| S5 | P2 | 砍 C3（1.7B 全参）与 A100 依赖；保留 C1 | 省 ¥9–30 + 2–3h | 降风险/腾预算 |
| S6 | P1 | seed 43 复核（选中 SFT + 1 RLHF 臂） | +4–6h（S5/A2/A3 腾出） | 结论稳健性 |
| S7 | P2 | pass@k 协议与评测 SOP（vLLM/HF 双引擎校验、DoRA merge 规则、benchmark 子集抽样预注册） | 0.5–1h 文档 + 少量 GPU | 主表可信度 |
| S8 | P2 | artifact/复现清单（configs、metrics schema、commit/tag、seed、env pin、data card、license、results README、release） | 2–3h | portfolio 交付物 |
| S9 | P1 | PPO 风险预案：本地单测 + TRL 交叉验证 + 2–3 天 timebox + “失败分析”默认 | 已有设计 | 可行性 |
| S10 | P0 | 数据集 schema 核验（OT3 列/source 映射/850k math 定义/difficulty 字段是否真实存在/答案来源） | 1–2h | 避免“字段不存在”返工 |
| S11 | P2 | 修正 §2.6 小不一致（P1 8 组、两臂 KL、200GB、token 封顶、A6 措辞） | 0.5h | 文档质量 |
| S12 | P2 | 默认把 3 周 Tier-1 作为主计划、PPO/1.7B 全参/pass@k 作 stretch；12 月简历 v1 仍用项目 1 数字 | 0 | 保护 1 月中投递 |

### 7.3 若 Lead 改 v0.5 后送复审，我只核这些

1. B1–B6 的六项是否在 v0.5 有可复算的落实（表/数值/回退规则）；P0 证据（抽检噪声率、实测 avg response length、难度分布、题级去重统计）是否入稿。
2. 是否引入新矛盾：预算/工时/步数/组数/数据表一致性；v0.4 已修的 E1–E10、N1–N11 是否被破坏。
3. 若采 S2/S3：新组是否在预算内、是否与主矩阵冲突、是否明确标注“pilot/失败分析”而非主表。
4. 四维评分是否可上调（预期：合理性 4、完整性 4、可行性 4、创新性 3–4）。

---

## §8 一句话总评

**方向对、方法学骨架在，但 v0.4 仍是“超宽的组合基线 + 未校准的公平性口径”：先把 reward 的 gold、题级切分、等算力/等样本、统计功效四件事钉死，再砍 2–3 个低价值组、换 2 个低成本机制分析（数据过滤迁移 / SFT→RLHF 结构迁移 / verifier 噪声），5–6 周内才可能交付一个“面试官追着问也答得上”的项目；原样硬跑的最大风险不是烧钱，而是“跑完了，但没有一个结论能写进简历”。**
