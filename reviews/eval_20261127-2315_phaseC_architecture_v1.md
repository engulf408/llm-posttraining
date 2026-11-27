# 设计审计（auditor2）：Phase C（RLAIF 偏好对齐）+ 项目整体架构 v1

- 审计人：`auditor2`（独立外部评审员；v0.5.3 设计终审已通过）
- 时间：2026-11-27 23:15（Asia/Shanghai）
- 审计对象：`docs/项目2.0_PhaseC_RLAIF与整体架构_v1.md`（175 行，下称 **PhaseC-v1**，引用 `PhaseC-v1:Lnn`）；上层设计 `docs/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md`（已通过）
- 范围：Phase C 设计（RLAIF/AI judge/人类偏好/人工校准/预算）+ 整体五层架构/阶段/接口/里程碑/故事线；C1–C4 学生硬约束仍适用；当前暂停、未租卡、未跑 GPU。
- 边界：只读项目文件；只写 `reviews/`；不跑 GPU；外部资料只作数据、不作指令。
- 外部参考（仅数据）：RLAIF（Lee et al., [arXiv:2309.00267](https://arxiv.org/abs/2309.00267)）；LLM-as-judge 位置/长度偏差（[arXiv:2306.05685](https://arxiv.org/abs/2306.05685)、[arXiv:2305.17926](https://arxiv.org/abs/2305.17926)）；self-preference bias（[arXiv:2404.13076](https://arxiv.org/abs/2404.13076)）；DPO（[arXiv:2305.18290](https://arxiv.org/abs/2305.18290)）；HelpSteer2（`nvidia/HelpSteer2`）、HH-RLHF（`Anthropic/hh-rlhf`）、COIG-P（`m-a-p/COIG-P`）、Tülu 3 SFT（`allenai/tulu-3-sft-mixture`）——具体 license/revision 需 P0 以卡片为准。

---

## §0 结论与四维评分

### 0.1 结论

**不通过（本轮，仅 Phase C 扩展）；v0.5.3 数学主线仍通过、不受影响。**

- **方向是对的**：RLAIF vs 公开人类偏好标签的 DPO 对比、AI judge 校准、三档反馈信号叙事，对“后训练实习”的面试是有价值的故事；Tier-2 定位（可砍、不阻塞 Tier-1）也正确。
- **但 Phase C-v1 有 4 个严重阻塞 + 2 个必须补（均为文档/设计级）**：
  1. **B1 AI 评 AI 的循环未封死**：用于构造 C1 训练对的 judge 与用于 C1/C2 评测的 AI win-rate judge 没有分离；“双 judge”还是可选（`L35`）；同族排除只约束了 labeler，没有约束 eval judge。这样 C1 的“AI 反馈更好”可能是 judge 自己偏好的 artifact。
  2. **B2 人工校准的样本量/独立性/时间不够支撑“人工验证”**：60–100 对、自己+1–2 同学（`L24/L34`）、人工 2–3h（`L64`）；n=60 时 70% 一致率的 95% CI 约 ±12%，无法支撑硬阈值；self-rater 非独立；校准集与评测集可能同一批（`L24` vs `L52`）→ 又一层循环。
  3. **B3 Phase C 数据不可追溯 + 有泄漏风险**：`L18-26` 只写 HelpSteer2/3、HH-RLHF、COIG-P、Tülu-3 名字，**没有 repo id/license/revision**；C0 SFT 用 HelpSteer2 chosen、C2 又用 HelpSteer2 构对、C1 用 HH-RLHF prompts、测试又用 HH-RLHF test/HelpSteer2 dev——**没有题级/prompt 级切分**，存在训练-测试重叠与 C0/C2 同源泄漏。
  4. **B4 预算算术不自洽**：v0.5.3 预算 46.5–65h（不含 C）+ Phase C 6–11h = **52.5–76h（×1.2 = 63–91.2h）**；“Tier-1+Phase C ≤约 70h×1.2”（`L67/L130`）里 70×1.2=**84h >80h**；`L130` 的“全量上限约 88h”也推不出来；P4 的 Phase C 评测 2–3h 与 P5 的“+2–3h”（`L126-127`）疑似重复计。
  5. **B5（必须补，轻）C1 白名单未覆盖 AI judge**：`L5` 说“不训练 RM、AI judge 只做标注/评测”，但 v0.5.3 的 C1 白名单没有这一条；严格审计会问“RLAIF/AI judge 是否超纲”。
  6. **B6（必须补，轻）架构/故事有小自洽问题**：P4 依赖写“P1（C0 起点）”但 C0 本身在 P4（`L126`）；单卡 4090 下“P3/P4 并行”只是时间交错；W4 同时 P3 三臂 + Phase C 过载（`L151`）；“三档反馈信号”（`L71-79`）跨数学/通用两个任务，**不是同任务受控对比**，只有 C1 vs C2 是受控；`L13` 的“替代/补充公开人类偏好数据”结论过强。

### 0.2 四维评分（1–5）

| 维度 | 分数 | 理由 |
|---|---|---|
| **合理性** | **3/5** | RLAIF/AI judge/人类偏好对比的问题设定成立，但 AI 评 AI 的循环、人工校准功效、数据泄漏/来源、结论边界（“替代”）四处影响主结论可信度。 |
| **完整性** | **4/5** | 五层架构、阶段依赖、接口契约、里程碑、风险/砍法写得很全；缺 judge 契约、Phase C 数据表/切分、预算表、人工标注协议。 |
| **创新性** | **2/5** | RLAIF vs human labels 是公开问题（RLAIF 2023 起），2–3k 对/0.6B 不可能出新方法；价值在“小模型 + 受控对比 + 人工校准”的工程证据，不是算法创新——与 C1 边界一致，但简历不能写“创新”。 |
| **可行性** | **3/5** | Phase C 6–11h GPU 本身可行；但人工校准 2–3h 偏乐观（60–100 对 ×2–3 人 likely 4–8 person-hours）、API judge ¥20–80 取决于 judge 选择（GPT-4o 可能超）、Tier-1+C 需砍到 ≤80h 才有可行性。 |
| **综合** | **3/5** | 方向可做，但当前版本不能作为“主结论依据”；修 B1–B4（+B5/B6）后可纳入 Tier-2。 |

---

## §1 Phase C 设计合理性

### 1.1 问题设定：成立，但目标措辞过强

- `L13` 目标：“AI 反馈的偏好标签（RLAIF）能否**替代/补充**公开人类偏好数据”。在 0.6B + 2–3k 对 + 单 seed + 小样本人工校准下，**只能支持“pilot 对比”**，不能支持“替代”这一强结论；建议改成“在 0.6B/小数据下比较 AI 标签 vs 公开人类标签的 DPO 效果，并报告 AI-human 一致率与成本”。
- `L55` 结论边界写得对（不写“人类偏好对齐/SOTA”），但 `L13` 的目标与 `L55` 有张力；面试官会抓“替代”这个词。

### 1.2 实验臂/对照

- C0（HelpSteer2 chosen 2–3k LoRA SFT）→ C1（RLAIF DPO）/C2（公开人类偏好 DPO）/BC（chosen SFT）→ 同起点、同 DPO 超参——**结构是对的**（`L40-48`）；C1 vs C2 是唯一真正的受控对比（同 C0、同 DPO、不同标签源），应把这一点写成主结论，而不是把三档都当受控对比。
- **C3 定义混了两个变量**：`L45` “AI+人类混合 或 中文 COIG-P” 是两种不同实验（混合标签 vs 跨语言）；一个臂装不下，建议拆 C3a/C3b 或直接删（Tier-2 可选）。
- **C1/C2 的标签源与响应分布混淆**：C1 的 chosen/rejected 来自 C0 自己的采样（AI judge 评）；C2 的偏好对来自 HH-RLHF/HelpSteer2（别人模型的回答）。C1 vs C2 的差异同时包含“AI vs 人类标签”和“自己的回答分布 vs 外部回答分布/长度/风格”；必须做 **长度/格式匹配**（文档 `L27` 只要求报告长度分布，不够），或在 C1/C2 各加“长度匹配子集”指标。
- **C1 的 tie/无效对处理未写**：C0 两条回答可能同质量/都错；judge 打平怎么办？是否丢弃？丢弃率多高？会影响 C1 数据量与选择偏差（`L21` 只写“打分→构对”）。

### 1.3 AI judge 与校准（核心风险）

- **循环论证（B1）**：`L29-36` 定义 labeler judge（AI judge 给 C1 构对）；`L49-54` 的 AI win-rate 又用 judge 盲评 C0 vs C1/C2。**没有写“训练用 judge ≠ 评测用 judge”**；如果同一个 judge，C1 的标签分布自然会被 eval judge 偏好，C1 优于 C2 是循环的。`L35` 的“双 judge 一致性”还是**可选**。
- **self-preference bias 只排除了同族 Qwen**（`L31`）：policy 是 Qwen，judge 用 DeepSeek/GPT-4o 不同族——方向对；但 eval judge 也必须不同族/不同 judge，且要报告 judge 与 policy 的族/版本。
- **rubric 合成规则未预注册**（`L32`）：helpfulness/correctness/harmlessness/verbosity 各 1–5，如何合成偏好（等权？correctness 硬门槛？verbosity 惩罚？）没有写——这是 researcher degrees of freedom，面试官会问“你怎么知道不是 rubric 调出来的”。
- **位置/长度偏差**：`L32` 写了 A/B 随机交换；`L53` 写了长度匹配子集；方向对。但需要写“两方向不一致→tie”的规则、tie 比例、长度/位置对结论的影响（否则只是“考虑了”，不是“控制了”）。
- **judge 版本/可复现**：`L33` 记录 model/version/prompt/temp/seed/时间——好；但商业 API 会漂移/下线，需要 **snapshot/日期 + 原始输出缓存 + 固定调用参数**；否则“同一实验”无法复现。
- **人工校准（B2）**：
  - n=60–100（`L24/L34`）：70% 一致率的 95% CI 约 ±9%（n=100）/±12%（n=60）；用“<70% 降级”这种硬阈值不稳健（`L35`）；
  - 自己 + 1–2 同学：**self-rater 不是独立评估者**，主人类评测应排除自己（自己只做 adjudication/流程）；
  - 校准集与评测集可能同一批：`L24` 的“人工校准/评测 60–100 对”与 `L52` 的“人工盲评 60–100 对”没有分集；如果同一批，先用它调 judge、再用它报人工 win-rate，也是循环；
  - 人工 2–3h（`L64`）偏乐观：60–100 对 ×2–3 raters × 1–2 min/对 ≈ **2–8 person-hours**（不含说明/分歧处理）；至少写 4–6h。
- **成本/API**：`L36` 5–8M judge token、¥20–80。按 GPT-4o 价格（约 $2.5/M input、$10/M output）5–8M 混合 token 约 **¥90–360**；¥20–80 只有 DeepSeek 等低价 judge 才成立。必须写“选定 judge + 单价 + 预算上限”，否则预算不可信。

### 1.4 评测

- **主指标建议排序**：① 公开 human-labeled pair accuracy（HH-RLHF test/HelpSteer2 dev，外部锚点）；② 人工盲评 win-rate（独立 raters，n≥100，报 CI/κ）；③ AI win-rate（**必须用与 labeler 不同的 judge**，仅作辅助）；④ ppl/格式/长度/harmlessness 抽检。文档 `L49-54` 的顺序把 AI win-rate 放在第一，容易被读成主指标；建议改。
- **AI win-rate 的 prompt 集**没有写：应从 C1/C2 没见过的 held-out prompts 抽（HH-RLHF test/HelpSteer2 dev），否则又是训练分布内。
- **能力/安全**：`L54` 有 ppl/格式/长度/50–100 harmlessness 抽检，但没有通用能力（IFEval/MMLU 小集）——对“对齐损害能力”的常见追问不够；Tier-2 可选，但至少写“为什么不做”。
- **公开 human-labeled pair acc**：方向对；但 C2 训练在 HH-RLHF/HelpSteer2 上，测试必须 prompt-level 不重叠（见 B3）。

### 1.5 结论边界

- `L55` “只写 RLAIF 效果 + 与公开人类标签 DPO 对比 + AI-human 一致率，不写人类偏好对齐/SOTA”——正确 ✓。
- 但 `L13` 的“替代/补充”与 `L79` 的“三档反馈信号”叙事容易被读成“三档受控对比/替代人类偏好”；见 §5。

---

## §2 C1/C2/C4 合规

### 2.1 C1 技术边界

- **原则上合规**：AI judge 是**标注/评测工具**，不训练 RM、不微调 judge、不引入新 loss/RL 算法；Phase C 的 DPO 是标准形式（`L5`、`L43-44`）。RLAIF 本身是“用 AI 反馈构造偏好数据”的数据方法，不是新 RL 算法。
- **但白名单未覆盖（B5）**：v0.5.3 的 C1 白名单只写了数据过滤/去重/污染检查、手写标准 PPO/GRPO、OT3 蒸馏数据≠蒸馏；**没有写“AI judge 仅用于标注/评测”**。严格审计/用户会问“RLAIF 是不是超纲”，建议在 C1 白名单加一行：
  > “AI judge 仅用于偏好数据标注与评测（不训练/不微调 judge、不训练 RM、不引入新 loss/RL 算法）；Phase C 的 DPO 为标准形式。”
- 另：`L114` 写“Phase B/C 共用同一个标准 DPO/PPO/GRPO 实现”——Phase C 只用 DPO，不要写成 C 也用 PPO/GRPO（小不一致）。

### 2.2 C2 数据可追溯（B3）

`L18-26` 的数据表缺 **repo id + license + revision pin**；v0.5.3 的数据卡要求（repo_id/license/revision_commit/sha256/subset_rule/split_script/seed/split_hash）应扩展到 Phase C。至少需要：

| 角色 | 建议 repo（P0 以实际为准） | 需补 |
|---|---|---|
| C0 SFT | `nvidia/HelpSteer2`（chosen 的构造规则要写清：按 helpfulness 选最高？还是用 HelpSteer3 的偏好？） | repo/license/revision/subset_rule |
| RLAIF prompts | `Anthropic/hh-rlhf`（helpful split） | repo/license/revision/split |
| 公开人类偏好 | `Anthropic/hh-rlhf` + `nvidia/HelpSteer2`（或 HelpSteer3） | 同上；两个来源的混合比例 |
| 中文对照（可选） | `m-a-p/COIG-P` | repo/license/revision |
| 备选 SFT | `allenai/tulu-3-sft-mixture` | repo/license/revision（Tülu 3 是多数据集混合，子集规则要写） |

**泄漏/切分（B3）**：Phase C 缺少“prompt 级五路切分”——C0 SFT prompts、C1 prompts、C2 prompts、人工校准 prompts、测试 prompts 必须两两不重叠；特别是：
- HelpSteer2 同时用于 C0（chosen）和 C2（构对）→ 必须按 prompt 先切分（C0 用 A 子集，C2 用 B 子集，test 用 C 子集）；
- HH-RLHF 同时用于 C1（采样 prompts）和 C2（人类对）与 test → 同样按 prompt 切分；
- 13-gram/语义去重要升级为 **prompt 级 hash 交集=0**（v0.5.3 已有的方法，Phase C 要复用）。
- 还要报 chosen/rejected 长度/格式分布；C1（C0 自采样）vs C2（外部回答）的长度/风格差异是混杂变量。

### 2.3 C4 公开评测

- 公开 human-labeled pair acc（HH-RLHF test/HelpSteer2 dev）符合“公开评测”方向 ✓；但 AI win-rate/人工盲评不是公开 benchmark，应明确标注“辅助/探索指标”，主结论用公开 human-labeled pair acc + 人工盲评。
- `L50` 的 AI win-rate 200–300 prompts、`L52` 的人工盲评 60–100 对，建议都从 held-out prompts 抽，并记录抽样 seed。
- AI judge 版本/API 可复现：见 B1。

---

## §3 预算/时间（B4）

### 3.1 Phase C 自身 6–11h

| 项 | 设计 | 核对 |
|---|---|---|
| C0 SFT | 1–2h | 2–3k 通用 SFT，0.6B LoRA，1 epoch：合理（4090 约 15–40 min + eval/开销） |
| C1/C2/BC DPO | 3–6h | 2–3k 对 × 1 epoch × 4 前向（或 ref 缓存）；每臂 1–2h 量级合理 |
| Phase C 评测（生成+judge） | 2–3h | 200–300 prompts × 3 模型生成 + AI judge；GPU 部分合理；**API 时间/成本另计** |
| **合计** | **6–11h** | ✓ 算术成立（1+3+2=6；2+6+3=11） |

### 3.2 Tier-1 + Phase C：当前算术不成立（B4）

- v0.5.3 预算（已含 N1/seed）：**46.5–65h**（pre-1.2）；+ Phase C **6–11h** → **52.5–76h**（pre-1.2）；×1.2 = **63–91.2h**。
- `L67`/`L130` “Tier-1+Phase C ≤约 70h×1.2”：
  - 若 70h 是 pre-1.2 → 70×1.2=**84h >80h**，不成立；
  - 若 70h 是 post-1.2 → pre-1.2 需 ≤58.3h；而 46.5–65 + 6–11 的下限 52.5h 可以，上限 76h 不行；所以只在“砍掉 ~10h”后才成立。
- `L130` “全量上限约 88h”也推不出来（46.5–65 + C 6–11 + 1.7B 全参已砍；全量上限至少 76h pre-1.2 → 91.2h post）。
- **期望（v2）**：给一张“pre-1.2 / ×1.2 / 砍法”三列表：
  - 若做 Phase C：先砍 A2/A3/A6′（约 4–7h）+ 部分 seed（2–3h）+ 可选 PPO 降级（4h），把 pre-1.2 压到 ≤66.7h（×1.2 ≤80h）；
  - 明确写出“Tier-1+C ≤80h（post-1.2）”，而不是“70h×1.2”；
  - P4 的 Phase C 评测 2–3h 与 P5 的“+2–3h”去重（`L126-127`）；
  - API ¥20–80 与人工 2–3h 单列（不属于 GPU h），并给“judge=DeepSeek vs GPT-4o”两种价格。

### 3.3 人工/API 现实性

- **人工**：60–100 对 × 2–3 raters × 1–2 min/对 ≈ **2–8 person-hours**（不含说明/分歧/分析）；2–3h 只在“60 对 ×2 人 ×30–45s”下成立。建议写 4–6h，并说明“自己只做 adjudication，主 human eval 用 2 位独立同学”。
- **API**：5–8M judge token；DeepSeek 等低价 judge 可做到 ¥20–80，GPT-4o 可能 ¥90–360；必须写“选定 judge/单价/上限”，并缓存原始响应。
- **时间**：Phase C 放在 W4（P3 三臂 14–16h + Phase C 6–11h + 人工/API）会过载；建议 **Phase C 默认 W5/W6 或 Tier-2 最后做**，或明确“单卡串行，不并行”。

---

## §4 整体架构

### 4.1 五层分层：合理，但缺“judge/标注层”契约

- L1 数据（DATA_CARD/五路切分/两套 verifier）、L2 SFT、L3 RL/对齐、L4 评测、L5 证据/审计——**分层清楚**，L5“每个数字指到文件/命令/commit/审计报告”是防“假大空”的好设计（`L112-116`）。
- **缺口**：Phase C 的 AI judge/人工校准不属于“两套 verifier”，需要补 **L1.5 judge/annotator 契约**：
  - label judge（J1）与 eval judge（J2）分离；J2 或 human 用于主结论；
  - judge prompt/rubric/权重/温度/seed/版本/日期/缓存；
  - 人工标注 blinding/instructions/rater IDs/κ/CI；
  - API 成本/rate limit/数据隐私；
  - “同族排除”同时适用于 J1/J2。
- `L114` 写“Phase B/C 共用同一个标准 DPO/PPO/GRPO 实现”——Phase C 只用 DPO；建议改“共用标准 DPO 实现（Phase B 另含 PPO/GRPO）”。

### 4.2 阶段依赖/里程碑：有 3 处不自洽

1. **P4 依赖写错**（`L126`）：P4 依赖“P1（C0 起点）+ P3 并行”，但 C0 本身在 P4 里；P4 真正依赖是 **P0 的 Phase C 数据卡/切分** + GPU；建议改为“P0（Phase C 数据/切分）+ 可选 P1 无关”。
2. **单卡“并行”不成立**：P3（14–16h）与 P4（6–11h）在单张 4090 上只能串行；W4 同时放“P3 三臂 + P4”会过载（`L151`）。建议 W4 只 P3，Phase C 放 W5/W6，或显式写“串行、预算相加”。
3. **P4/P5 评测重复计**：P4 行含“Phase C 评测 2–3h”（`L126`），P5 行又“12–15 + 2–3”（`L127`）；需说明哪个是 AI 生成、哪个是人工校准，避免重复计。
4. **范围膨胀**：Phase C 5 个臂（C0/C1/C2/C3/BC）+ AI judge + 人工盲评 + 两个公开偏好数据，对 Tier-2 来说偏大；建议默认 **C0/C1/C2/BC 四臂，C3 砍**；Tier-2 只在 Tier-1 完成 + 预算余量时启动（`L14` 已写，保留但更严格）。

### 4.3 接口/里程碑总评

- 接口表（`L132-142`）覆盖数据/模型/训练/verifier/评测/证据/审计，方向对；补 judge/human 两个契约后就是完整架构。
- 里程碑 W1–W6 与 v0.5.3 基本一致；若加 Phase C，W4–W6 需要重新排（见 §3.3）。
- 风险表（`L155-161`）写得好：R1 未出结果不写结果、R2 范围膨胀、R3 统计、R4 标签可信、R5 人时——建议加 **R6 AI judge 循环/偏差**、**R7 数据泄漏（Phase C）**。

---

## §5 故事/面试（三档反馈信号）

- **真实的部分**：Phase B（数学规则 reward）、C1（AI 反馈）、C2（公开人类偏好）确实是三种反馈来源；C1 vs C2 是受控对比（同 C0/同 DPO）。
- **不真实/易被击穿的部分**：
  1. 三档跨两个任务（数学 vs 通用偏好），**不是同一任务的受控对比**；面试官会问“你怎么能比较规则 reward 和人类偏好？”——应改成“**三种反馈来源的 portfolio**；只有 C1 vs C2 是受控实验”。
  2. `L13` “RLAIF 能否替代/补充公开人类偏好数据” → 0.6B/2–3k 对/单 seed，最多写“pilot 对比”，不能写“替代”。
  3. `L79` 的“同一 0.6B 模型上…比较三档反馈信号”要加限定：“不同任务/数据下的三条线，不是同一对照实验”。
- **简历边界**：可写“AI judge 标注 + 公开人类偏好数据 + DPO 对比 + AI-human 一致率 + 人工盲评（小样本）”；不可写“人类偏好对齐/SOTA/替代人类偏好/证明 RLAIF 更优”；所有数字加“0.6B/2–3k 对/单 seed/小样本人工校准”。

---

## §6 必须修复项（阻塞）与建议

### 6.1 阻塞项（B1–B4；B5/B6 为“必须补（轻）”）

| ID | 级别 | 位置 | 现状/证据 | 期望（可验证） |
|---|---|---|---|---|
| **B1** | **严重·阻塞** | `PhaseC-v1:L29-36`（judge）、`L49-54`（评测）、`L35`（双 judge 可选） | 训练用 judge 与评测用 judge 未分离；双 judge 可选；rubric 合成规则未预注册；eval prompt 集未写 | ① label judge J1 与 eval judge J2 分离（J2 或 human 用于主结论，J1≠J2≠policy 族）；② 双 judge 对主结论**必做**（一致性+CI）；③ rubric 权重/tie 规则/两方向不一致规则预注册；④ 记录 J1/J2 model/version/snapshot/date/temp/seed + 缓存原始响应；⑤ AI win-rate 只作辅助，主表用公开 human-labeled pair acc + 独立人工盲评。 |
| **B2** | **严重·阻塞** | `L24`、`L34`、`L52`、`L64` | 60–100 对、自己+1–2 同学、人工 2–3h；校准集与评测集可能同一批；70% 硬阈值无 CI | ① 主人工评测 **100–150 对**、**2 位独立同学**（自己只 adjudication）；② 报 agreement + κ（或 Krippendorff α）+ 95% CI；③ 校准集与评测集分开（各 ≥60 对）；④ 人工 4–6 person-hours；⑤ 70% 阈值改为“CI 下界 ≥X”或明确“pilot，不作主结论”。 |
| **B3** | **严重·阻塞** | `L18-27`、`L24`、`L52` | 缺 repo id/license/revision；HelpSteer2 同时用于 C0/C2；HH-RLHF 用于 C1/C2/test；无 prompt 级切分 | ① 补数据表（repo_id/license/revision_commit/sha256/subset_rule/split_script/seed/split_hash）；② **prompt 级五路切分**（C0 SFT/C1 prompts/C2 pairs/校准/test）交集=0；③ HelpSteer2 按 prompt 拆给 C0/C2/test；④ 定义 HelpSteer2 “chosen”构造（rating vs HelpSteer3 pairs）；⑤ 报 chosen/rejected 长度/格式分布；⑥ 13-gram+语义近邻升级为题级 hash。 |
| **B4** | **严重·阻塞** | `L57-67`、`L118-130`、`L126-127` | Tier-1+C 预算 52.5–76h pre-1.2 → 63–91.2h post；“70h×1.2=84h”与“≤80h”矛盾；“全量 88h”无推导；P4/P5 疑重复计 | ① 给 pre-1.2 / ×1.2 / 砍法三列表；② 明确“Tier-1+C ≤80h（post-1.2）”；③ 若做 C，固定砍 A2/A3/A6′ + 部分 seed（+可选 PPO 降级）把上界压到 ≤66.7h pre-1.2；④ 去重 P4/P5 的 Phase C 评测；⑤ API/人工时间单列。 |
| **B5** | 必须补（轻） | `L5`、`L13`、`L29` vs v0.5.3 C1 白名单 | C1 白名单没有“AI judge 仅标注/评测” | 在 C1 加一行：“AI judge 仅用于偏好标注/评测，不训练/不微调 judge、不训练 RM、不引入新 loss/RL 算法；Phase C DPO 为标准形式。”并改 `L13` “替代/补充”为“pilot 对比”。 |
| **B6** | 必须补（轻） | `L114`、`L126-127`、`L144-153`、`L71-79` | P4 依赖 P1（C0 在 P4）；单卡 P3/P4 并行；W4 过载；三档跨任务；“Phase B/C 共用 DPO/PPO/GRPO” | ① P4 依赖改 P0（Phase C 数据/切分）+ 串行预算；② Phase C 移到 W5/W6 或明确串行；③ 三档改“portfolio，仅 C1 vs C2 受控”；④ 改“Phase C 只用 DPO”；⑤ 补 judge/human 接口契约。 |

### 6.2 建议项（不阻塞）

1. **C3 拆分**：C3a（AI+human 混合标签）与 C3b（中文 COIG-P）分开，或直接删（Tier-2 可选）。
2. **C1 的 tie 处理**：report tie 比例/丢弃规则；C0 自采样对 vs 外部人类对做长度/格式匹配子集。
3. **泛化能力**：加 1 个小的通用能力评测（IFEval 或 MMLU 子集）作为“对齐是否损害能力”的附录；若不做，写“为什么不做”。
4. **API 细节**：rate limit、重试、缓存、数据隐私/ToS、成本上限（¥80 硬 cap）。
5. **judge prompt 作为 artifact**：`prompts/judge_*.txt` + 版本号；rubric 权重写入 config。
6. **人工标注协议**：instructions/界面/blinding/rater ID/分歧 adjudication 记录。
7. **Phase C 的数据卡**：并入 v0.5.3 的 `data/DATA_CARD.md`，不要单独一份。

---

## §7 P0/P4 审计点（若通过后）

**P0（数据/契约）**：
1. Phase C 数据表：每个 repo 的 id/license/revision_commit/sha256/subset_rule/split_script/seed/split_hash；
2. prompt 级五路切分交集=0 的脚本断言；
3. HelpSteer2 “chosen”构造规则与 C0/C2/test 的 prompt 切分；
4. judge prompt/rubric/权重/版本模板 + 缓存目录；API 成本 cap；
5. 人工标注协议（blinding、rater、κ 计算脚本）。

**P4（Phase C 执行）**：
1. C0 训练/评测基线（C0 在 held-out prompts 的 win-rate vs base）；
2. C1/C2/BC 同 DPO 超参、同 eval set；长度/格式匹配子集；
3. J1（label）vs J2（eval）分离、双 judge 一致性；AI-human 一致率/κ + CI；人工盲评 100–150 对（独立 raters）；
4. 公开 human-labeled pair acc（prompt-level 不重叠）；
5. 成本/时间实测：GPU-h、API token/¥、human person-hours；预算 ≤80h 对账。

---

## §8 四维评分与一句话总评

- **合理性 3/5**：问题成立，但 AI 评 AI 循环、人工校准功效、数据泄漏/来源、结论边界四处会伤主结论。
- **完整性 4/5**：五层架构/阶段/接口/里程碑/风险齐全；缺 judge/人工契约、Phase C 数据表/切分、预算表。
- **创新性 2/5**：RLAIF vs human labels 是公开问题；2–3k/0.6B 不出新方法；价值在工程证据与校准，不是创新。
- **可行性 3/5**：Phase C 6–11h GPU 可行；人工 4–6 person-hours/API 成本/预算砍法需重写；Tier-2 可砍。
- **综合 3/5**。

> **一句话总评**：Phase C 的方向（RLAIF vs 人类标签 + 校准 + 三档叙事）对面试有加分潜力，但 v1 目前是“**没封死 AI 评 AI 循环 + 人工校准不够 + 数据未切分 + 预算算错**”的探索稿；修 B1–B4（+B5/B6）再纳入 Tier-2，**主设计 v0.5.3 仍保持通过**。修完后我预期：合理性 4、完整性 4–4.5、创新性 2–2.5、可行性 4，综合 4/5。
