# RLHF 对比实验设计 v0.2：DPO vs GRPO（0.6B 单协议主对比 + BC 对照）

> ⚠️ **2026-11-27 起被《项目 2.0 设计 v0.5》取代**：执行以 v0.5（含 PPO、统一口径、学生边界 C1–C4）为准；本文件仅作过程记录。

> 状态：**v0.2，按 auditor v0.1 审计报告 `reviews/eval_20261126-2227_rlhf_dpo_vs_grpo_design.md` 的 G1–G8 修订，待复审**
> 关系：扩展项目 2 DPO 设计 v0.3 与方案 v3；不推翻已审内容。**范围收窄**：主对比只在 0.6B 上做单协议；1.7B GRPO 默认取消。
> 约束：本机 12G + 可租 4090 24G；1 月中交付；预算总租用 ≤80h（本对比新增仅 10–14h）；审计闭环。

## 0. 一句话与范围决策

同一 SFT 起点（0.6B=A1）、同一 1k GSM8K prompt、同一规则 reward（答案正确性）下，用**等算力（主）**+**等样本（副）**两种口径比较 **DPO（离线偏好）** 与 **GRPO（在线 RLVR）**，并加 **BC/continued-SFT 对照**，回答"0.6B/12G–24G 单卡该选谁"。

| 决策 | 内容 |
|---|---|
| 主实验 | **0.6B 单协议**：DPO vs GRPO vs BC 对照 vs SFT 基线 |
| 副表 | 等样本量口径（~1M 生成 token） |
| 1.7B | 只保留 **DPO 规模延伸（可选，附录）**；**GRPO 默认取消**，仅 0.6B gate 通过且有余量时触发 |
| 不做 | 1.7B GRPO 完整矩阵、多 seed 全矩阵、pass@k 全 checkpoint、per-arm prompt 过滤 |

## 1. 实验臂

| 臂 | 内容 | 起点/数据 | 训练预算（租用） |
|---|---|---|---|
| A（SFT 基线） | 项目 1 A1，不训练 | — | 0 |
| B（DPO） | 自生成偏好对（v0.3 设计）+ DPO β=0.1 | A1；1k prompt × k=8 离线采样 | 数据生成 1–1.5h（**若复用 P0 raw pairs 则只计 shadow 1–1.5h，租用只计训练 1–2h**）+ 训练 1–2h |
| C（GRPO） | 在线 rollout G=8 + 规则 reward + PPO-clip + KL | A1；每步 rollout 同 1k prompt 池 | 6h（gate 后可能 4–8h） |
| D（BC 对照） | 对"做对的样本"继续 SFT（response-only loss），1 epoch | 同 B 的 chosen 数据 | 2–3h 本地/租用 |

GRPO 可选消融（仅余量）：no-KL；DPO 迭代/refresh 仅在设计里讨论、不纳入主表。

## 2. 公平比较协议（G1/G2/G3/G4）

1. **同起点**：A/B/C/D 全部从 A1 初始化；ref=冻结 A1。
2. **同题池**：1k GSM8K train prompts（不含 dev/test）；**主表不做 per-arm 过滤**；dev 200 只用于超参与过滤统计。
3. **同 reward 语义**：只按"最终答案是否正确"给 0/1（严格抽取 `#### 数字`），两臂一致；格式错误 = 0 分。
4. **等算力（主）**：**端到端 6 GPU h/臂（6h 封顶）**，含 DPO 的离线数据生成（1–1.5h）+ 训练，或 GRPO 的 rollout+训练；**不含评测**。若 DPO 提前完成（2–3h），用剩余预算做更多 epoch/β 小扫，取"6h 封顶下最好结果"；主指标写 **pass@1@6h-cap + 实际用时**，避免被读成"DPO 只用了 3h vs GRPO 6h"。
5. **等样本（副）**：两臂各约 **1M 生成 token**：
   - DPO：1k prompt×8 样本×avg 150 tok ≈ **1.2M**（一次离线）；
   - GRPO：每步 8 prompt×8 rollout×avg 200 tok ≈ **12.8k token/步** → 1M ≈ **78 步**。
6. **步数/预算表**（G1）：

| 口径 | DPO 臂 | GRPO 臂 |
|---|---|---|
| 等样本（~1M token） | 1.2M token 离线数据 + 训练 1 epoch | 78 步（每步 12.8k token）；**从 6h GRPO run 的第 78 步存档取 checkpoint（save_every=1 或按 token 预算停）** |
| 等算力（6h 端到端） | 数据生成 1–1.5h + 训练至 6h 内完成（epoch/早停控制） | rollout+训练至 6h（约 150–300 步，按实测 step time 定） |

7. **KL 对齐**（G4）：GRPO 报 k3-KL（每步）；DPO 报**隐含 KL**（`log πθ/πref` 在 chosen/rejected 上的均值与分位数），两臂都报"偏离 ref 的程度"。
8. **过滤规则**（G3）：若做 pass_rate 0.2–0.8 过滤（基于 dev 200，SE≈0.15–0.18，噪声大），必须两臂使用**同一过滤集**，并作为**副表/消融**；主表用全 1k。
9. **评测隔离**：dev 200 用于超参/过滤；test 1319 只在最终评一次。

## 3. GRPO 实现细节（G3/G6）

- **rollout**：HF `generate`，T=0.8、top_p=0.95、max_new_tokens=512、G=8；24G 4090 上 batch 1–4 prompt/step（1.7B 若启用：KV≈3.5GB@64seq×512 + 权重 3.4GB，需 batch 1–2 或 vLLM）。
- **loss**：token-level PPO clip（ε=0.2）；组内优势 `A_i=(r_i−mean)/std`（eps 防 0）；KL k3 系数 0.02；lr 1e-5；grad accum 4–8；目标 300 步（gate 后按实测调整）。
- **reward**：严格抽取答案，正确=1/错误=0；格式错误=0 并单独统计。
- **zero-variance**：**每步实测**并记录；按 A1 pass@1=54% 估算，G=8 全对概率 0.54⁸≈0.69%、全错≈0.21%，期望零方差≈**0.9%**（1.7B 约 2–6%）；**dynamic sampling 仅在实测 >20% 时启用**，且若启用则两臂同集，或作为单独消融报告。
- **日志**：reward mean/std、zero-var 比例、entropy、KL、长度、step time、NaN/崩溃。
- **单测**：优势归一化、clip 比例、KL k3、response mask、reward 解析。

## 4. DPO 臂细节（G3）

- 沿用项目 2 设计 v0.3：A1 起点、1k prompt×k=8、format-matched 偏好对、β=0.1、LoRA r16 all、1 epoch、离线 ref log-prob 预计算。
- 报告：pair accuracy（tie=0.5）、margin、chosen/rejected Δlogp、隐含 KL、长度、训练 loss。

## 5. BC 对照（G5）

- 对同一批 chosen（correct、format-matched）做 response-only SFT，1 epoch、同 LoRA 设置、同数据量；用于把"算法效应"与"多训正确样本"分开。
- 预算 2–3h（本地可跑 0.6B）。

## 6. 评测（G8）

| 指标 | 说明 |
|---|---|
| GSM8K test pass@1 | greedy；1319 题，SE≈1.4 |
| pass@4 / pass@8 | **只跑最终 checkpoint**；T=0.8、top_p=0.95、每 prompt 8 采样；1319×8≈2.1M token≈1.6h/checkpoint/臂（4090 HF）；**8 采样方差大，报 bootstrap CI** |
| MATH-500 pass@1 | 可选（预算允许时） |
| 质量 | 格式错误率、平均长度、zero-var、熵、KL、reward 曲线、训练稳定性 |
| 效率 | 达到 pass@1=55% 所需 GPU h / 生成 token（未达到则报终点差异） |
| 统计 | 主对比 **1 seed**；仅当 |Δpass@1|>1.4 且可疑时补第二 seed 复核；prompt 级 cluster bootstrap 95% CI；表述"未观察到显著差异" |

## 7. 预算与时间（G4/G7）

| 项 | 租用 GPU h |
|---|---|
| B DPO（0.6B，含数据生成） | 2–3 |
| C GRPO（0.6B） | 6（gate 后 4–8） |
| pass@k 最终评测（2 臂） | 3–4 |
| D BC 对照 | 0（本地 2–3h） |
| **R1′ 新增合计** | **10–14**（复用 P0 raw 时 9–13） |
| 方案 v3 原有租用（P1+P2+评测） | 30–43 |
| **总计** | **40–57h ×1.2 = 48–68h ≤80h**；成本 ≤¥140 |

- **1.7B 起点 artifact（G7）**：方案 v3 的 P2 = 1.7B **LoRA SFT checkpoint**（`outputs/sft_1.7b_lora`）；若做 1.7B DPO 延展，继续 LoRA、ref 用该 SFT checkpoint；1.7B 全参（P3）默认取消。
- **时间线**：W2 末完成 GRPO 实现（与 P1 并行）；W3 中 **100 步 gate**（reward 上升、zero-var 正常、长度不爆、pass@1 不崩）→ 继续；否则自动降级为"0.6B 单协议 + GRPO 失败分析"；W4 评测/报告。
- **止损砍法**：1.7B GRPO（默认已取消）→ pass@k 只测 pass@4 → GRPO 步数降到 150 → DPO β 扫砍掉。

## 8. 总结写法（G8）

- 项目名：**《Qwen3-0.6B 上 DPO 与 GRPO 的 RLHF 方法对比：同起点/同题池/同规则 reward 的等算力实验》**
- bullet（数字待填）：
  1. 同一 SFT 起点、同 1k prompt、同规则 reward，等算力 **6h/臂** + 等样本 **~1M token** 两口径对比 DPO 与 GRPO；GSM8K pass@1 `__` vs `__`、pass@4 `__` vs `__`；
  2. GRPO 在线训练实测 zero-variance 组 `__`%、熵/KL/长度曲线；DPO 的 pair acc `__`、chosen Δlogp `__`；BC 对照 `__`；
  3. 给出 12G/24G 单卡 RLHF 选型建议（数据效率/算力/稳定性三维），并给出 GRPO 失败模式清单。
- 禁忌：不写 SOTA / "GRPO 一定更好" / "DPO 等价 RLHF"；结论限定 0.6B/GSM8K/规则 reward/单卡。

## 9. G1–G8 修订对照

| # | v0.1 问题 | v0.2 修订 |
|---|---|---|
| G1 | 等样本 1M token 与 300 步矛盾 | §2 步数/预算表：1M token → GRPO **78 步**；等算力 6h 独立口径 |
| G2 | 等算力未含 DPO 数据生成/评测 | §2 端到端 6h/臂（含 DPO 生成、不含评测），另报训练期用量 |
| G3 | prompt 集不对称 | §2 主表不做 per-arm 过滤；过滤仅两臂同集消融；§3 DPO/GRPO 细节补齐 |
| G4 | 缺 BC 对照与 KL 对齐 | §5 BC 对照；§2 两臂都报 KL/隐含 KL |
| G5 | zero-var 阈值写错（>60%） | §3 改为实测（A1 期望 ~0.9%）；dynamic sampling 仅 >20% 或两臂同集消融 |
| G6 | GRPO 细节缺失 | §3 rollout/温度/clip/KL/lr/reward/日志/单测/KV 估算补齐 |
| G7 | 预算与 v3 ≤80h 冲突 | §7 新增仅 10–14h → 总 48–68h ≤80h；1.7B GRPO 默认取消；1.7B checkpoint 路径写清 |
| G8 | pass@k/seed/总结未定 | §6 pass@k 只跑最终 checkpoint（k=4/8、T=0.8、8 采样）；1 seed+差异复核；§8 总结模板 |

## 10. 请 auditor 复审的问题

1. G1–G8 是否全部落实？等算力/等样本两口径是否可执行、可复算？
2. 预算 48–68h ≤80h 是否成立（含 pass@k 1.6h/臂）？
3. GRPO 细节（78 步≈1M token、zero-var 实测逻辑、dynamic sampling 触发）是否合理？
4. 结论/总结是否仍有过界？是否值得做（0.6B 单协议 + BC 对照）？
