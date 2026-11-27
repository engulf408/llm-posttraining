# 评估报告（设计审计）：项目 2.0 设计 v0.1（新数据主线 + SFT 重跑选优 + DPO/PPO/GRPO）（2026-11-27 21:02）

- 审计人：审核智能体（设计评审 + 独立核算，未跑 GPU）
- 审计对象：`docs/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.1.md`（131 行，commit `27625a7`）
- 上游资产：项目 1（两轮审过）、DPO v0.3（审过）、RLHF DPO-vs-GRPO v0.2（审过）、方案 v3（终审通过，≤80h/≤¥400）
- 独立核算脚本/输出：本报告 §3/§8 的数字均由项目 1 实测吞吐（0.6B LoRA SFT 3,221 tok/s 本地、4090 ×2.5≈8,050 tok/s；
  生成 144 tok/s 本地、4090 ≈360 tok/s）与公开数据规格推算

---

## 0. 结论

**不通过（v0.1 需修订；方向"值得做，但有条件"）**。整体叙事（新数据主线 → SFT 方法重跑 → 预注册选优 →
三 RLHF 方法对比）是自洽且有价值的，A6"旧数据同配方对照"、selection dev 与 test 分离意识、RLHF 三臂同起点/
同题池/同 reward/等算力框架都值得保留；但 v0.1 有 **3 个严重 + 5 个中等问题必须改**：
① **selection 选优的统计与泄漏控制不足**——200 题 SE≈3.5、7 选 1 的 winner's curse 可使选中模型 dev 虚高约 4–5 点；
且 §3 的"并列看 MATH-500 dev 子集"实际是**测试集泄漏**（MATH-500 是 test；§1 又把它写成"350 题"，实为 500）；
② **Phase B 题池用 GSM8K（旧数据）与"新数据主线"叙事不一致**，且没有 RLHF 训练 dev/checkpoint 选择规则，
"6h 封顶下最好结果"可能变成用 test 选 checkpoint；
③ **PPO 的可行性与止损未量化**（value head 实现二选一、gate 无数值阈值、与 GRPO G=4/8 的公平性说明不足）。
另预算总额"44–63h×1.2=52.8–75.6h ≤80h"**基本成立**（成本上限 ≈¥144，设计写 ¥65–140 略低但 ≤¥400 ✓），但
Phase A 10 组 + Phase B 5 臂 + 评测在 5 周内非常紧，必须按 §5 的砍法/3 周 MVP 执行；1.7B 只做 SFT、不做 RLHF 要写清。

**四维评分（1–5）**：设计合理性 **3**、落地价值 **4**、简历适配 **3**、公开认可度 **3**。
**总评：值得做（有条件）**——按 §5 收窄（SFT 组数 8 左右、selection 用 300+配对检验、Phase B 题池二选一、
PPO 严格 gate）后可做；v0.1 直接执行不建议。

> task-8 保持 in_progress；Lead 按 §4 改出 v0.2 后复审，通过后再租卡/开工（P0 本地也等设计通过）。

---

## 1. 研究设计自洽性与用户问题 1（selection dev）

**成立的部分**：新数据主线（OT3-math 主、DeepMath 复现、OpenR1 备用）+ 旧数据同配方对照（A6）+ 预注册 selection dev
+ 主表换 MATH-500/GSM-Symbolic/LiveMathBench + GSM8K 只作附录——方向正确，且 A6 是"数据升级"归因的关键组 ✓。

**问题（阻塞 E1/E4）**：
1. **200 题选优的统计强度不足**：n=200 时 SE（p=0.4–0.6）≈ **3.5 点**；11 个配置（7×0.6B+3×1.7B）或 0.6B 内 7 选 1，
   选中者的 dev 分数期望虚高约 **1.3σ ≈ +4–5 点**（winner's curse）；预注册规则"差距<1.4 点选工程便宜者"中的 1.4
   远小于 SE，仍可能选错。建议：① 用全部 **300** 题做 selection（SE≈2.9）；② 用**配对检验**（同一批题上 McNemar /
   paired bootstrap）比较方法差异（比两个独立准确率灵敏）；③ 明确"选择仅用于挑模型，dev 数字只进附录，简历/报告用
   test 数字"；④ 定"top-2 在 1 SE 内→选工程便宜者（LoRA r16）"的预注册规则。
2. **测试集泄漏（严重）**：`:54` 写"并列时看 **MATH-500 dev 子集**（不参与最终报告）"——MATH-500 是 MATH 的 **test**
   子集（标准 500 题，不是 350；`:28` 的"350 题"也写错），用它做 tie-break 等于在 test 上选模型。若需要 tie-break，
   只能用 **MATH train 划出的 dev**（如从 MATH train 取 300–500 题，与 MATH-500 不重叠）或扩大 selection dev；
   并写"最终 test 只评一次"。
3. **泄漏/去重 SOP 需落到 selection dev**：新数据留出 300 题必须从 **OT3/DeepMath/OpenR1/GSM8K 全部训练数据**中移除，
   且与 MATH-500/GSM-Symbolic/LiveMathBench 做 13-gram+语义近邻检查（新数据源可能含 MATH/NuminaMath 题目，跨数据集去重
   必须在切分前做）；selection dev 的答案格式（OT3 `\boxed{}`→`####`）要与评测解析一致。
4. **GSM8K 只作附录是否足够**：作为"旧数据基线"够用，但附录必须同时展示"旧数据在 GSM8K 上的优势"与"新数据在新基准
   上的优势"，不能只挑有利数字；且 A6 与 A1 的**训练 token/长度严重不同**（GSM8K ~200 tok/条 vs OT3 长 CoT ~700–1500），
   "同配方"不足以归因"数据质量"→ 见 E4。

---

## 2. 公平性（用户问题 3）

**成立**：SFT 方法轴固定数据/配方只变方法 ✓；RLHF 三臂同起点（选出的最优 SFT）/同 1k 题池/同规则 reward/等算力
6h 封顶（含各自数据生成/rollout、不含评测）/等样本 ~1M token 双口径 ✓；BC 对照 ✓；KL 对齐（GRPO/PPO k3-KL、
DPO 隐含 KL）✓；主表不做 per-arm 过滤 ✓。

**缺口（阻塞 E2/E6）**：
1. **Phase B 题池与主线不一致（严重）**：Phase A 的主线是"新数据"；Phase B 却全部在 **GSM8K train prompts** 上做
   RLHF（reward=GSM8K 答案正确性），而新数据 SFT 模型没在 GSM8K 上训练过——这测的是"RL 对新题池的适配"，不是
   "新数据主线的 RLHF"。二选一并写清：(a) 主线 RLHF 用**新数据训练池留出的 1k prompt**（OT3/DeepMath 答案可规则验证），
   GSM8K RLHF 只作附录对照；(b) 明确声明"Phase B 是 GSM8K/RLVR 适配实验，与 Phase A 新数据主线独立"，报告中分开叙事。
2. **RLHF 训练 dev/checkpoint 选择缺失（严重）**：等算力"6h 封顶下最好结果"需要有 dev 选 checkpoint；v0.1 未定义
   （若用 GSM8K test/MATH-500 选→test 泄漏）。必须从 RLHF 训练池留出 **100–200 prompt 的 RLHF dev**（与 test 分离），
   预注册选点规则（如 dev pass@1 最高/最后 checkpoint），test 只最终评一次。
3. **G=4 vs G=8**：应明确这是"各方法标准超参（method definitions）"而非受控变量，并报告每步 rollout 数/样本量/
   梯度步；若要隔离组大小，可选 1 组 GRPO G=4 或 PPO G=8（预算允许时，作为消融）。
4. **缺对照**：BC ✓ 已有；建议列出并取舍 **PPO-no-critic**（REINFORCE+KL，1–2h，隔离 critic 收益）、**GRPO-no-KL**
   （1 组，隔离 KL）、**DPO 迭代/refresh**（至少讨论；若做 1 组小规模）；否则"三方法对比"混入 baseline 类型差异。
5. **reward 对齐细节**：DPO 数据 format-matched（只留双 `####` 样本）而 PPO/GRPO 对格式错误=0 分——同一 reward 语义下
   两臂看到的样本不同；建议显式写"DPO 的 pair 过滤 vs RL 的 0 分"如何对齐（或 DPO 也保留格式错误 rejected 作负样本），
   并报告格式错误率。

---

## 3. 技术正确性（用户问题 2/5）

**PPO 在稀疏 0/1 reward 下会"注定失败"吗？——不会，但风险高，值得作为第三臂（严格 gate + 负结果分析）。**
- 0/1 终局 reward 下，critic 仍可学"prompt 难度/预期正确率"（价值≈pass rate，54% 左右），GAE(γ=1,λ=0.95) 等价于
  "REINFORCE + 学出来的 baseline"；300 步 × batch 8 prompt ×G=4 = ~9,600 episodes，够学到一个粗糙 value（EV 0.1–0.3 量级），
  但策略收益可能很小/不稳。
- 设计缺 **value 实现方式**：`:69` "value head（或同尺寸 value model）"二选一未定。建议默认**共享 backbone + scalar
  value head**（省显存/步数；注意 actor/critic 特征干扰），不建独立 0.6B value model（+1.2GB 权重与训练开销，24G 可但
  性价比低）；写明 value head 初始化、value loss（MSE/ clip）、advantage 归一化、GAE 公式、KL/entropy 位置。
- **gate 未数值化**：`:93` 只写"value loss 不降/崩溃/无收益"。需预注册阈值（示例）：100 步内 value loss 下降 ≥30%、
  explained variance ≥0.10、reward mean 不降、entropy 不坍缩（>0.5×初始）、长度 <2× SFT、pass@1 不崩（dev），
  否则自动降级为负结果分析（保留，仍可讲）。
- **执行顺序**：先 DPO/GRPO（便宜稳定）出主表，PPO 作为第三臂/挑战项（W4 后段），失败不阻塞主表——v0.1 的止损方向对，
  但要写成 gate 而非"若…则…"。

**其余方法正确性**：DPO β=0.1/离线 pairs/ref=SFT 与 v0.3 一致 ✓；GRPO G=8/组内优势/clip 0.2/KL k3 0.02/lr 1e-5 ✓；
PPO clip 0.2/value coef 0.5/entropy 0.01/KL 0.02/lr 1e-5 属常见范围 ✓；1.7B 全参 SFT A100 40G 可行（≈27–29GB）✓，
但 **1.7B RLHF 默认不做**（actor+ref+value 三模型在 24G 不可行；如启用需 A100 且预算另算）——v0.1 已写"1.7B 延伸可选、
默认只做 0.6B" ✓，需在 Phase B 明确"1.7B 只做 SFT，不做 RLHF"。

---

## 4. 阻塞项（v0.2 必须修，文件:行 + 期望）

### E1 [严重] selection 选优统计与泄漏控制

- 位置：`:27`、`:54-57`、`:28`、`:110`。
- 期望：① 改用全部 **300** 题 selection（或 200+配对检验），写清 SE（n=300、p=0.5 → 2.9）与 winner's curse 提示；
  ② **删除"MATH-500 dev 子集"tie-break**，改"MATH **train** 划出的 dev（与 MATH-500 不重叠）"或扩大 selection dev；
  ③ 预注册"top-2 在 1 SE 内选 LoRA r16（工程成本低）"；④ selection dev 数字只进附录，简历/报告只用最终 test；
  ⑤ 泄漏 SOP：held-out 300 从全部训练数据移除 + 与所有基准 13-gram/语义近邻；跨数据集先去重再切分。

### E2 [严重] Phase B 题池与"新数据主线"不一致 + 缺 RLHF dev

- 位置：`:61-62`、`:74`、`:78`。
- 期望：二选一并写清：(a) RLHF 主表用**新数据训练池留出的 1k prompt**（答案可规则验证），GSM8K RLHF 作附录；
  (b) 明确"Phase B=GSM8K/RLVR 适配实验，与 Phase A 新数据主线独立"，结论/简历分段。**无论哪种**：定义 RLHF dev
  （100–200 条留出 prompt）+ 预注册 checkpoint 选择规则 + test 只评一次。

### E3 [严重] PPO 可行性与 gate 未量化

- 位置：`:69`、`:93`、`:101`。
- 期望：确定 value head 实现（建议共享 backbone+scalar head；不用独立 0.6B value model）；补 GAE/value loss/
  advantage 归一化/entropy/KL 公式与显存/步数估算；给 **100 步 gate 数值阈值**（EV≥0.10、value loss 下降≥30%、
  reward/熵/长度/pass@1 正常）；PPO 放在 DPO/GRPO 之后执行；失败自动降级为负结果分析。

### E4 [中] "数据升级"归因不足（GSM8K A6 vs 新数据 A1 的 token/长度不等）

- 位置：`:33`、`:43`、`:110`。
- 期望：A6 与 A1 同配方但训练 token 差 3–7 倍；加 **token-matched 对照**（把 OT3 子采样到 GSM8K token 预算，或把 GSM8K
  多训/重复到同 token 预算）或至少报告 tokens/步数/compute，结论限定"数据+长 CoT+规模组合"；附录同时列"旧数据 GSM8K
  优势 vs 新数据新基准优势"。

### E5 [中] 实验矩阵/预算细化与低价值组砍法

- 位置：`:35-49`、`:49`、`:86-90`。
- 期望：给出每组"数据量/平均 token/epoch/4090 小时/显存"表；**默认砍 A4 QLoRA**（0.6B 全参可跑，项目 1 已示 QLoRA
  掉点）、**默认砍 C2 1.7B DoRA**（与项目 1 DoRA 无收益一致），保留 A0/A1/A2/A3/A5/A6 + C1/C3 = 8 组（省 2 组 ≈2–6h）；
  明示 1.7B 全参 A100 2–3h 的 token 核算（2 epoch 长 CoT 是否够）。

### E6 [中] 三方法公平性细节与缺失对照

- 位置：`:74-79`。
- 期望：G=4/8 注明"方法定义而非受控变量"，报每步 rollout 数/样本量/梯度步；列可选对照 **PPO-no-critic**（1–2h）、
  **GRPO-no-KL**（1 组）、**DPO 迭代**（讨论或小规模）；写清 DPO format-matched vs RL 格式错误=0 的对齐；
  等算力"6h 封顶 + 提前完成用剩余预算扩 epoch/β"规则落到文字（v0.2 S1）。

### E7 [中] 时间线与 3 周 MVP

- 位置：`:92-94`。
- 期望：给每周 GPU h/租卡预算与 gate（W2 selection 完、W3 RLHF 实现+100 步、W4 三臂、W5 报告）；给出"只剩 3 周"
  MVP：**数据 pipeline + A1（新数据 LoRA r16）+ A6（GSM8K 同配方）+ C1（1.7B LoRA）+ DPO/GRPO + BC + MATH-500/
  GSM-Symbolic 评测**（约 30–40h 租用；PPO 只做失败分析，SFT 其余方法轴延后），保"新数据主线 + RLHF 对比"叙事。

### E8 [中] 1.7B 显存/RLHF 边界

- 位置：`:47`、`:87`、`:93`。
- 期望：明确 **1.7B 只做 SFT（LoRA + 全参 A100 各 1 组），不做 RLHF**；如启用 1.7B RLHF 需 A100 与三模型显存表；
  A100 2–3h 需按 1.7B 2 epoch 长 CoT tokens 核算（建议只 1 epoch 或减数据量并写明）。

### E9 [低] 数据/事实/许可细节

- 位置：`:28`（"MATH-500（350 题）"应为 500 题；"dev 子集"需定义）、`:29`、`:105`。
- 期望：修正 MATH-500 题数；写清 held-out 300 跨数据集去重与 selection dev 格式；报告 GSM-Symbolic CC-BY-NC-ND
  仅评测/不商用/不改发布；OpenR1 去 GSM8K train 重叠；OT3/OpenMathReasoning 许可沿用 v3 表。

### E10 [低] 结论/简历边界

- 位置：`:107-113`。
- 期望：不写 SOTA/普适更优/人类偏好；bullet 中 selection dev 数字不入正文（用最终 test）；结论限定 0.6B/新数据/
  规则 reward/1 seed/单卡；PPO 失败也作为负结果如实写；项目名保留但不要暗示"三方法普适对比"。

---

## 5. 替代/砍法（推荐执行；≤80h/≤¥400）

| 方案 | 内容 | 租用 GPU h | 时间 | 备注 |
|---|---|---|---|---|
| **推荐（S）** | Phase A：A0/A1/A2/A3/A5/A6（0.6B 6 组，砍 QLoRA）+ C1/C3（1.7B LoRA+全参）；selection 300 题+配对检验；Phase B：DPO/GRPO/PPO+BC，**PPO 严格 gate** | SFT 约 12–18（P1+P2）+ RLHF 14–18 + 评测 10–13 = **36–49h ×1.2=43–59h ≤80** | W1 数据/单测 → W2 0.6B+选优 → W3 1.7B+RLHF 实现/pilot → W4 三臂+gate → W5 评测/报告；W6 buffer | 成本 ≈¥50–115 ≤¥400；保住主线+三方法 |
| **最小可交付（3 周）** | 数据 pipeline + A1（新数据 r16）+ A6（GSM8K 同配方）+ C1（1.7B r16）+ DPO/GRPO + BC + MATH-500/GSM-Symbolic（GSM8K 附录）；PPO 只做失败分析；砍 A2/A3/A5 与 1.7B 全参 | **≈24–32h ×1.2=29–38h** | W1 数据 → W2 SFT 3 组+选优 → W3 RLHF 2 臂+评测+报告 | 成本 ≈¥35–60；叙事"新数据 SFT + DPO/GRPO 对比"仍成立 |
| 保守（只保投递） | 新数据 A1 vs A6（GSM8K）两臂 + MATH-500/GSM-Symbolic；RLHF 延后到 1 月后 | ≈10–14h ×1.2=12–17h | 2 周 | 简历只有"数据升级 + 方法轴"一条；风险最低 |

**必砍顺序**：1.7B DoRA → 0.6B QLoRA → DeepMath 复现组（B1）→ 1.7B 全参 → PPO（先降级失败分析）→ SFT 方法轴只留 A1/A6。

---

## 6. 价值判断与简历建议

**值得做吗（用户问题 4）**：**值得做，但有条件**。理由：新数据主线 + 选优 + 三方法对比的组合覆盖"数据 → SFT 方法 →
RLHF 算法"完整链路，是后训练岗最有说服力的叙事；A6 旧数据同配方对照、BC 对照、等算力/等样本双口径设计都体现方法学
素养；PPO 手写 + gate 失败分析也很能讲。但 v0.1 的范围（10 组 SFT + 3 RLHF 臂 + 1.7B）在 5–6 周/每日有限时间下风险高，
必须按 §5 收窄并修 E1–E3。

**四维评分**：设计合理性 **3/5**（框架对，但 selection/Phase B/PPO 三处硬伤 + 范围过宽）、落地价值 **4/5**、
简历适配 **3/5**（新数据+三方法很亮眼，但需按边界写、且 0.6B/单任务/单 seed 限制明显）、公开认可度 **3/5**
（OT3/DeepMath/GSM-Symbolic/LiveMathBench 均为 2025–2026 主流；DPO/PPO/GRPO 对比话题被认可；但小规模结果外部可比性
有限，GSM8K 已饱和需只在附录）。

**简历写法（不虚）**：
- 项目名（若按推荐 S 执行）：《Qwen3-0.6B/1.7B 数学推理后训练：新公开数据 SFT 选优 → DPO/PPO/GRPO 三方法对比》
- bullet 1（数据+SFT）：从 OpenThoughts3/DeepMath 按 difficulty/长度过滤 `__` 条（示例 __k），与 GSM8K 同配方对照在
  MATH-500 上 `+__` 点（GSM8K 附录 `−__` 点）；重跑 LoRA/DoRA/全参方法轴，按 selection dev（300 题、预注册）选出最优 SFT。
- bullet 2（选优）：selection dev 上 top-2 差异 <1 SE → 选 LoRA r16（工程成本最优）；最终模型（test）MATH-500 `__%`。
- bullet 3（RLHF）：同一起点/同题池/同规则 reward，等算力 6h/臂对比 DPO/PPO/GRPO（+BC 对照），pass@1 `__` vs
  `__` vs `__`；报告 GRPO zero-var `__%`、PPO value EV `__`、DPO Δlogp `__`；给出 12G/24G 单卡选型建议。
- 禁忌：不写 SOTA/普适更优/人类偏好；selection dev 数字只进附录；GSM8K 只作附录基线；单 seed/单任务/0.6–1.7B 边界写清。
- 与旧资产关系：项目 1="旧数据方法轴"、项目 2.0="新数据主线 + RLHF 三方法"；简历按岗位取 2–3 段，不重复数字。

---

## 7. 下次复审清单（v0.2）

1. E1：selection 300/配对检验、删 MATH-500 tie-break、泄漏 SOP、selection dev 数字不进正文。
2. E2：Phase B 题池二选一 + RLHF dev/checkpoint 选择规则 + test 只评一次。
3. E3：PPO value head 实现/显存 + gate 数值阈值 + 执行顺序（DPO/GRPO→PPO）+ 失败降级。
4. E4：A6/A1 token/长度不平衡的归因处理（token-matched 或明确限定）。
5. E5：每组 token/epoch/小时表 + 砍 A4/C2 + 8 组矩阵。
6. E6：G=4/8 口径 + 可选对照（PPO-no-critic/GRPO-no-KL/DPO 迭代）+ reward/格式对齐。
7. E7：每周 GPU h/租卡预算 + 3 周 MVP 清单 + 1.7B 全参/RLHF 边界。
8. E8–E10：1.7B 只 SFT、数据/事实/许可修正、简历边界。
9. 抽查是否引入新矛盾（预算数字在 §2/§5 一致）；确认不推翻项目 1/DPO v0.3/RLHF v0.2 已通过内容。

---

## 8. 独立核算附录（供 v0.2 引用）

| 项 | 数值 | 说明 |
|---|---|---|
| 设计总预算 | 44–63h ×1.2 = **52.8–75.6h ≤80** ✓；成本 ≈**¥63.4–143.6**（设计写 ¥65–140 高 end 略低，但 ≤¥400 ✓） | §5 行项相加 |
| selection SE | n=200：p=0.4/0.5/0.6 → **3.46/3.54/3.46%**；n=300 → **2.83/2.89/2.83%** | 独立计算 |
| winner's curse | 7 选 1 期望最大值虚高 ≈**1.35σ**；σ=3.5 → 选中者 dev 虚高 **≈4–5 点** | 需"dev 只进附录、test 报告" |
| 0.6B SFT 每组 | 2 epoch×10–15k×avg 700–1200 tok = 14–36M token；4090 ≈**0.5–1.2h/组**（full 稍慢），7 组+评测/overhead → 10–16h 可解释 | P1 预算基本合理 |
| 1.7B LoRA 每组 | 同 token ×(1.7/0.6) ≈ **1.4–3.5h/组**；2 组 2.8–7h + A100 全参 2–3h + 评测 → 8–12h 偏紧 | P2 需按实际 token 重核 |
| 等样本/等算力 | GRPO 78 步（G=8）、PPO 156 步（G=4）≈1M token ✓；6h/臂容量（PPO G=4，360 tok/s）≈7.8M token/1215 步上限 | 与 v0.2 一致 |
| 评测 | 8–12 checkpoint × 2M token（vLLM 0.3–0.6h/ckpt）≈5–12h + pass@k 2 臂 3.2h → 12–15h 偏紧但可解释 | 需 vLLM |
