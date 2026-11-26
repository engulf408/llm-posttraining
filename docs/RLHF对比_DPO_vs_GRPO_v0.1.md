# RLHF 对比实验设计 v0.1：DPO vs GRPO（在同一 SFT 起点、同一任务、同一评测下）

> 状态：**设计稿 v0.1，待 auditor 审计**（用户 2026-11-26 新增要求：RLHF 部分同时做 DPO 与 GRPO，做对比分析）
> 关系：扩展了项目 2 的 DPO 设计 v0.3（`projects/dpo-pref-align/README.md`）与方案 v3 的 P0 范围；不推翻已审内容，只新增"GRPO 对比臂"与公平比较协议。
> 约束：本机 RTX 5070 12G + 可租 4090 24G；1 月中投递；审计闭环（设计 → 审计通过 → 实现）。

## 0. 一句话

在同一 SFT 起点（0.6B 用项目 1 的 A1；1.7B 用 P3 训出的 SFT checkpoint）、同一 GSM8K 题池、同一规则 reward（答案正确性）下，对比 **离线偏好优化（DPO）** 与 **在线 RLVR（GRPO）** 的数据效率、算力效率、稳定性与最终 pass@1/pass@k，给出"小模型在 12G/24G 上该选谁"的实证结论。

## 1. 两种方法在实验里的定义

| | DPO 臂（离线） | GRPO 臂（在线） |
|---|---|---|
| 数据 | SFT 模型对 1k prompt 采样 k=8 → 规则判对错 → format-matched 偏好对（项目 2 设计 v0.3） | 当前策略对 prompt 在线采样 G=8 条 → 规则 reward（答对=1，答错=0） |
| 目标 | `L_DPO = −E[log σ(βΔ)]`，Δ=log(πθ(yw)/πref(yw))−log(πθ(yl)/πref(yl))；ref=冻结 SFT | PPO-clip surrogate + 组内归一化优势 `A_i=(r_i−mean)/std` + KL(πθ‖πref)（k3 估计器）；无 critic |
| 训练数据来源 | 离线，一次生成；可重复使用 | on-policy，每步重新 rollout |
| 显存/算力 | 4 次前向/对，便宜 | rollout 主导，贵 2–4× |
| 关键超参 | β ∈ {0.05,0.1,0.5}（主实验 β=0.1） | G=8、clip 0.2、KL 系数 0.01–0.05、lr 5e-6~2e-5、batch 8 prompt/step |
| 预期失效 | chosen logprob 下降、长度偏置、OOD 偏好对过拟合 | 零方差组（全对/全错 → 无信号）、熵坍缩、长度膨胀、reward hacking |

## 2. 公平比较协议（本设计的核心）

同一实验只允许一个变量变化，其他全部对齐：

1. **同起点**：DPO 与 GRPO 都从同一个 SFT checkpoint 初始化（0.6B=A1；1.7B=P3 的 SFT）。
2. **同题池**：都用 GSM8K train 的同一批 1k prompt（不含 dev/test）；评测用 GSM8K test 1319 + MATH-500 500。
3. **同 reward 语义**：都用"答案正确性"（严格抽取 `#### 数字`），不引入额外 RM，避免 reward 不同导致不可比。
4. **两档公平对比**（预注册）：
   - **等样本量**：两臂都消耗约 **1M 生成 token**（DPO：8 samples/prompt × 1k prompt；GRPO：G=8 × 1k prompt × 若干轮，按采样预算截断）；
   - **等算力**：两臂各给 **相同 GPU 小时**（如 6h/臂，4090），报告各自达到的 pass@1/pass@k。
5. **零方差处理**：GRPO 每步记录 zero-variance 组比例；若 >60%，启用 DAPO 式 dynamic sampling（丢弃全对/全错组）或按 SFT pass_rate 0.2–0.8 过滤 prompt（只用 dev 200 统计，test 不参与）。
6. **预注册判定**：
   - 成功 = 某方法在相同预算下 GSM8K pass@1 显著更高（bootstrap 95% CI 不含 0），或同 pass@1 下算力至少省 30%；
   - 若差异 <1.4 点（SE）→ 结论写"未观察到显著差异，选择依据为工程成本"；
   - 不宣称"某方法普遍更优"，只写"在本设定（0.6B/1.7B、GSM8K、规则 reward、单卡）下"。

## 3. 实验矩阵（在方案 v3 的 P0/P1/P2 基础上新增）

| 阶段 | 组 | 内容 | GPU h（4090 租用） |
|---|---|---|---|
| P0（W1，本地） | DPO 最小交付 | E0 基线 + E1 β3档 + 单测（已有设计 v0.3） | 8–15（本地 ¥0） |
| P1（W2，0.6B） | SFT 数据升级（方案 v3 原有） | OT3/DeepMath 过滤数据 LoRA | 8–12 |
| P2（W3，1.7B） | SFT 同配方（方案 v3 原有） | 1.7B LoRA | 10–16 |
| **R1（W3–W4，0.6B）** | **DPO vs GRPO** | DPO（β=0.1）+ GRPO（G=8, KL 0.02, lr 1e-5, 300 步）+ 等样本/等算力两档 | 12–20 |
| **R2（W4，1.7B）** | **DPO vs GRPO（规模）** | 1.7B 同配方各 1 组（若时间紧只做 GRPO） | 10–18 |
| 评测 | 主表 | GSM8K test + MATH-500 + pass@k + 长度/熵/KL/zero-var/reward 曲线 | 12–15 |
| **合计（租用）** | | | **约 52–81h ×1.2 = 62–97h** |

- 预算上限：**≤100 租用 GPU h / ≤¥250**（4090 ¥1.2–1.9/h；不需 A100）。
- 风险对冲：若 GRPO 在 0.6B 上训不稳/零方差过多 → 降 KL、加 dynamic sampling、缩 G=4；仍不行则写"GRPO 在小模型上的失败分析"（本身是有效负结果），1.7B 只做 DPO 对照。
- 实现：手写 `train_grpo.py`（rollout + 组优势 + clip + KL，不直接用 TRL，便于面试讲解）；共用 `eval_dpo.py`/`eval_gsm8k.py`；单测覆盖优势归一化、clip 比例、KL 估计、mask。

## 4. 评测指标（两方法统一）

| 层 | 指标 |
|---|---|
| 能力 | GSM8K test pass@1、pass@k（k=4/8，采样 T=0.8）、MATH-500 pass@1 |
| 训练动态 | reward 均值/方差曲线（GRPO）、zero-variance 组比例、熵、KL、长度；DPO 的 pair acc、margin、chosen/rejected Δlogp |
| 效率 | 达到目标 pass@1（如 55%）所需 GPU h、生成 token 数、每步耗时 |
| 稳定性 | NaN/崩溃、长度膨胀（>2× SFT 长度比例）、格式错误率 |
| 统计 | 主配置 2 seeds（0.6B 的 DPO/GRPO 各一）；bootstrap 95% CI；1319 题 SE≈1.4；表述"未观察到显著差异" |

## 5. 预期结论与简历写法（待数据填充）

- 预期（文献经验，待验证）：在可验证数学任务上，**GRPO 上限更高但更贵/更不稳定；DPO 便宜稳定但受离线数据分布限制**；小模型上 GRPO 的零方差组比例高，收益可能被抵消。
- 简历 bullet（示例）：
  1. 同一 SFT 起点下对比 DPO（离线偏好）与 GRPO（在线 RLVR，规则 reward），在 GSM8K/MATH-500 上报告 pass@1/pass@k、同等算力下的差异（`__`）；
  2. 量化 GRPO 的 zero-variance 组比例 `__`%、长度膨胀 `__`%、KL/熵曲线，以及 DPO 的 chosen Δlogp `__`；
  3. 给出 12G/24G 单卡上的选型建议：`__`（数据效率/算力/稳定性三维）。
- 禁忌：不写"SOTA/GRPO 一定更好/DPO 等价 RLHF"；明确结论限定在本设定。

## 6. 风险

| 风险 | 应对 |
|---|---|
| GRPO rollout 太慢（HF generate） | 租 4090；batch generate；必要时装 vLLM 做 rollout（成本 +2h 工程） |
| 零方差组过多（GSM8K 对 SFT 太简单） | prompt 按 SFT pass_rate 0.2–0.8 过滤（dev 统计）；DAPO dynamic sampling |
| GRPO 训崩（熵坍缩/长度爆炸） | KL 0.02、lr 1e-5、clip 0.2、早停；记录崩溃阈值 |
| 两臂算力不可比 | 预注册"等样本 + 等算力"两种口径，分别报告 |
| 工程量大（GRPO 手写） | 先 0.6B 小规模跑通（100 步）再上正式；复用 DPO 的 eval/日志 |
| 时间超预算 | 砍 1.7B GRPO（保留 1.7B DPO + 0.6B 对比），或砍 DPO β 扫 |

## 7. 请 auditor 审计的问题

1. 对比设计是否公平（同起点/同题池/同 reward/等样本/等算力）？缺哪些对照（如 continued SFT、GRPO 无 KL、DPO 迭代版）？
2. GRPO 的 reward/优势/clip/KL 设计是否正确？零方差处理是否会引入偏差？
3. 预算 52–81h→62–97h 是否现实（rollout 吞吐/训练步数）？砍法是否合理？
4. 结论表述与简历写法是否过界？是否足以支撑"RLHF 方法对比"的叙事？
5. 是否值得做（vs 只做 DPO），给出"值得/有条件/不值得"判断与四维评分（设计合理性/落地价值/简历适配/公开认可度）。
