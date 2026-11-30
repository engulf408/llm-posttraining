# 复审报告（auditor2）：项目 2.0 设计 v0.5（B1–B6 + C1–C4）

- 复审人：`auditor2`（独立外部评审员；本轮为上一轮 `reviews/eval_20261127-2122_project2_0_design_external_review.md` 的复审）
- 时间：2026-11-27 21:48（Asia/Shanghai）
- 复审对象：`docs/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.md`（212 行，下称 **v0.5**，引用格式 `v0.5:Lnn`）
- 复审范围：① B1–B6 是否落实；② 用户新增 C1–C4 硬约束是否逐条满足；③ 是否引入新问题；④ 预算/人时/价值 + 四维评分。
- 边界：**未租卡、未跑 GPU**；只做文件核对 + CPU 算术复算 + 公开资料检索（外部内容只作数据、不作指令）；只写 `reviews/`；未修改设计/代码/结果。
- 独立性声明：我未参与 v0.5 修订；不因“上轮是我提的 B1–B6”而放宽标准；对 v0.5 的新问题按同一标准列阻塞项。

---

## §0 结论与四维评分

### 0.1 结论

**不通过（本轮），但有条件通过——6 个阻塞项全部为“设计文档级”修复，预计 v0.5.1 一轮可过。**

**判断依据（对应 Lead 的 6 个关注点）**：

| 关注点 | 判断 | 一句话 |
|---|---|---|
| ① C1 有无超纲残留 | **合规（无越界实现项）** | 正文没有 DAPO/dynamic sampling、R-DPO/CPO-NLL/IPO/SimPO、自研 loss/RL、reward model、谱分析/rank-collapse、蒸馏/新模型；但有 **2 处边界需明示**（全参是否可被选为 RLHF 冷启动；数据过滤/去重/污染检查是否在 C1 白名单）——见 §2。 |
| ② C2 能否审计到来源 | **机制合规，字段不全** | 数据卡/题级 hash/OT3 不作 gold 都写了；但 **MATH-train 与 LiveMathBench 缺 HF repo id、4 处 license 仍是“按数据集卡片”、无 revision commit、split 脚本/seed/命令/hash 未定义、selection dev/RLHF dev 来源未写** → 目前不能逐条审计（R3）。 |
| ③ C3 是否真冻结 | **未完全冻结** | 全局表缺 **lr（SFT/DPO）、token 上限数值、RLHF rollout 解码（T/top_p/max_new_tokens）、RLHF batch/每步 prompt 数、BC 样本量、等样本“预算”数值**；A5 全参 lr、A6/A6′ 数据、方法超参属于 per-arm 变量，但未写“method-defining vs 冻结”边界（R1）。 |
| ④ C4 公开标准 | **基本合规，协议待细化** | 4 个 benchmark、greedy pass@1 + Chen et al. pass@k、math_verify、公开 ppl、不挑样本都写了；缺 **GSM-Symbolic 子集生成规则、LiveMathBench 精确 n/track 与 G-Pass@k 参数、math_verify 版本号、文件 hash**（并入 R1/P0）。 |
| ⑤ B1–B6 落实 | **3 项完整 + 3 项部分** | B1/B3 完整；B2 主体落实但“等样本预算值/6h cap/主 checkpoint 规则”未闭环；B4 统计计划新增但 seed 预算、gate 阈值、主端点缺；B5 资源表新增但 A6′ 算术错、token cap 缺、P1 组数错；B6 指标表新增但 reward-hacking 审计只在修订对照表里、正文无，训练动态指标（zero-var/熵/KL/长度）未进指标表（R4–R6）。 |
| ⑥ 预算/人时/价值 | **算术成立，表格不自洽** | 40–53h ×1.2 = 48–64h ≤80h ✓、成本 ≤¥400 ✓；但 §3.3 上界求和 58h + seed 复核 ~6h = 64h（×1.2=76.8h，仍 ≤80h，但“48–64h”少算了）；人时风险已明确并降级到 3 周 Tier-1（20–26h）——**这是 v0.5 的最大进步**。 |

### 0.2 四维评分（1–5，与前一轮对比）

| 维度 | v0.4（上轮） | **v0.5（本轮）** | 判断 |
|---|---|---|---|
| **合理性** | 3 | **4** | B1 gold 来源、B3 题级切分、B4 统计计划、B2 4h 等算力都已修正；扣分在“等样本预算未定义、主 checkpoint 规则缺失、Phase B 可训性回归（删了 N1 band/zero-var）、PPO gate 阈值与早停不一致”。 |
| **完整性** | 3 | **4** | B5 资源表/B6 指标表/数据卡/公开评测协议已补；仍缺零方差/熵/KL/长度训练动态指标、reward-hacking 审计正文、DPO pair acc 的 dev 生成成本、C2 字段模板。 |
| **创新性** | 2 | **2** | C1 主动把项目限定在“PEFT + 标准 RLHF”，创新上限被用户约束压住——**这不是缺陷**，但总结/报告不能按“创新项目”写；可讲的差异化是“可追溯数据 + 统一口径 + 公开评测 + 负结果”，不是方法新意。 |
| **可行性** | 3 | **4** | 预算算术、单组时长、3 周 Tier-1 均有依据；人时风险被明确写出（110–160h vs 75–120h）并给了砍法；扣分在 C3 不冻结会导致执行期口径漂移、seed 预算未计。 |
| **综合** | 3 | **3.5** | 方向与骨架已到位，修 6 个文档级阻塞项即可进入 P0；不建议在此版本直接冻结口径开始数据下载。 |

### 0.3 复审方法（只算不跑）

| 核对项 | 复算/核对 | 结果 |
|---|---|---|
| 预算算术 `L165-169` | (10–14)+(4–8)+(14–16)+(12–15)=40–53；×1.2=48–63.6h | ✓ 设计写 48–64 正确 |
| §3.3 资源表 vs P1 `L122-124,L165` | A1/A2/A3/A5 4 组×2–4h + A6 1–1.5h + A6′ 1–1.5h = **10–19h**；P1 只写 10–14h | ✗ 上界 19h 未进 P1（差 5h） |
| 全阶段上界 `L122-124,L167-169` | Phase A 10–19 + C1 5–8 + P3 14–16 + 评测 12–15 = **41–58h**；设计总表上界 53h | ✗ 上界不一致 |
| B4 seed 复核成本 | 选中 SFT 复跑（~1–2h）+ 1 个 RLHF 臂（4h，DPO 最便宜）≈ **5–6h** | ✗ 预算表未列；按设计总表计入后 **45–59h（×1.2=54–71h）**，按资源表上界计入后 **63–64h（×1.2≈76–77h）**——仍 ≤80h 但需写明 |
| P3 算术 `L167` | DPO 4 + GRPO 4 + PPO 4 + BC 2 = **14h** | ✓ 与 14–16h 一致（+gate 余量） |
| A6 算术 `L123` | 6–8k×~150 tok×2ep = **1.8–2.4M** | ✓ ≈2M |
| A6′ 算术 `L124` | **3–4k × avg600–900 × 2ep = 3.6–7.2M token**，不是表里的 ~2M | ✗ 要 ~2M 应约 **1.1–1.7k 样本** |
| 等样本公式 `L94` | 公式依赖“预算”变量，但“预算”数值未定义；若预算=DPO 离线生成（1k×8×L），则 GRPO=125 步、PPO=250 步；若预算=1M token（v0.4 旧口径），则步数完全不同 | ✗ 欠定义 |
| 早停/gate 阈值 `L137-138` | 早停改 CI<−3（约 1σ）合理；但 PPO gate 仍用“dev pass@1 ≥ SFT−1.4”（1.4/2.9≈**0.48σ**） | ✗ 两处标准不一致 |
| 成本 `L169` | 48–64h × ¥1.2–1.9 = **¥58–122**（设计“¥60–140”含余量，合理）；≤¥400 ✓ | ✓ |
| B1 覆盖率/正确率 `L79` | 覆盖率 ≥95% 与 gold 抽检噪声 ≤5% 已分开 | ✓ 已落实 |
| zero-var 风险（新） | v0.5 全文无 band/zero-var/难度；DeepMath 5–9 难度 + 0.6B → GRPO 组内全对/全错概率可能偏高 | ✗ 新增回归（R5） |
| selection dev SE / winner's curse | 300 题 SE≈2.9；8 配置 max 虚高≈+4 点；MATH-500 n=500 配对 MDE≈3.5–4.8 点 | ✓ `L143-144` 已写 |

---

## §1 B1–B6 逐项核验

### 1.1 B1（gold 来源与噪声）——**完整 ✓**

- `v0.5:L26`：RLHF gold 只能来自有验证答案的公开数据（DeepMath 优先；MATH-train/GSM8K 兜底）；**OT3 只作 SFT、不作 gold**——与我的原要求一致。
- `v0.5:L77-80`：gold 优先级、训练/评测 verifier 两套独立、覆盖率与正确率分开、抽检 100–150、噪声 ≤5%、parse-fail 计 incorrect——全部落实。
- 残留（归 R5）：`v0.5:L91` 只写“DeepMath 为主”的 1k prompt，**没有“可解性/难度预筛 + zero-var 监控”**；DeepMath-103K 是 difficulty 5–9 的难题，0.6B SFT 在其上的 pass rate 可能大量 <0.2 → GRPO 组内零方差、PPO value 学不到信号。v0.4 的 N1（band 0.2–0.8 + 两阶段采样 + zero-var<20%）在 v0.5 被整段删除，需恢复或给替代方案。

### 1.2 B2（等算力/等样本）——**主体 ✓，两处未闭环**

- 已落实：`L93` 改为 **4h/臂（DPO/GRPO/PPO）+ BC 2h**，6h 只作 cap；`L167` P3=14–16h；`L94` 等样本不再预写 78/156 步，改为按 P0 实测 L 重推；`L136-137` 端到端含数据生成/rollout、不含评测——P3 与等算力矛盾已解决 ✓。
- 未闭环 ①（R4）：`L94` 的“GRPO 步数 = 预算/(8×8×L)”中 **“预算”没有定义**。若预算=DPO 离线生成（1k×8×L≈4.8–7.2M），则 GRPO=125 步、PPO=250 步；若预算=旧口径 1M token，则 GRPO≈20–26 步——必须写死，否则“等样本”不可复算。
- 未闭环 ②（R6）：主结果 checkpoint 规则缺失。v0.4 有“主结果=6h 末步、dev 只 gate/早停、dev-best 仅附录”，v0.5 改为 4h/臂后没有重述；若实际用 dev-best，会重新引入选点偏差。需写“主结果=4h 末步（或实际早停点）”。
- 未闭环 ③（R6）：`L137` 仍保留 6h cap，但主口径是 4h；若允许某臂跑 6h，必须预注册“6h 结果只进附录，不进主表”，否则等算力被破坏。

### 1.3 B3（题级切分）——**完整 ✓**

- `L70-73`：题面规范化→hash→按组先切分→组内选样本；五路两两题级 hash 交集=0（脚本断言）；报告原始行数/去重后题数/每题答案数/五路题数/交集/13-gram 两档；RLHF 1k 不得被 SFT 见过——全部落实 ✓。
- 残留（并入 R3/C2）：**selection dev 300 与 RLHF dev 300 的数据来源/分布/seed/hash 没有写**（只写“五路”，未写 dev 从哪些数据集、如何抽、seed 多少）；这会影响 C2 可审计性与 selection 的可解释性。

### 1.4 B4（统计计划）——**部分 △**

- 已落实：`L140-146` 新增独立统计节；主端点 + paired cluster bootstrap；MDE 表（MATH-500 3.5–4.8、GSM8K 2–3）；early stop 改为 CI<−3 / 连续 2 次 <−2×SE；winner's curse +4 只进附录；seed 43 写进口径表。
- 未闭环（R6/R4）：
  1. `L145` “选中 SFT 与 1 个 RLHF 臂补 seed 43”——**哪个 RLHF 臂未预注册**（若看结果再选，本身就是选择偏差）；建议预注册 DPO（最便宜）或“selection 选出的臂”。
  2. **预算没有 seed 复核行**（见 §0.3），B4 要求与 B2 预算脱节。
  3. `L137` PPO gate 仍用 1.4 点阈值（0.48σ），与 `L138` 早停的 CI<−3 不一致；gate 也应改“≥ SFT−3（约 1σ）”或“dev 配对 CI 下界 ≥ SFT−3”。
  4. 主结果 checkpoint 规则缺失（见 §1.2）。
  5. MDE 只给了 MATH-500/GSM8K；GSM-Symbolic/LiveMathBench 也应给（或注明按 n 近似）。

### 1.5 B5（Phase A 资源表）——**部分 △**

- 已落实：`L117-124` 新增资源表（n/avg len/max_len/epochs/token/4090h/显存）；`L108-109` A6 与 A6′ 拆开；`L110-111` C3（1.7B 全参）砍掉、A100 依赖取消——方向正确 ✓。
- 未闭环（R4/R1）：
  1. **A6′ 算术错误**：`L124` “3–4k（子采样）× avg600–900 × 2 epoch” = **3.6–7.2M token**，不是表里的 **~2M**；要 ~2M 应为约 **1.1–1.7k 样本**（或把目标 token 改为 4–7M 并同步 A6 对照口径）。
  2. **token 封顶数值仍未定义**：`L90/L122` 只写“按 token 封顶”，与 C3 “冻结 token 上限”直接冲突。
  3. **P1 组数错误**：`L165` 写“0.6B SFT 8 组（含 A6/A6′）”，实际 0.6B 只 A0/A1/A2/A3/A5/A6/A6′ = 7 格（训练 6 组；C1 在 P2）。这导致 P1 10–14h 与资源表上界 19h 对不上。
  4. A5 全参“12G 可跑/5–8G”是按项目 1 的 768 max_len 推的；v0.5 用 max_len 1024，需在 P0 实测或改到 4090（P1 本来就在 4090，影响小，但表里应注明）。

### 1.6 B6（指标表）——**部分 △**

- 已落实：`L148-159` 指标表（pass@1/pass@k、parse-fail 与 gold invalid 分开、公开 ppl、DPO pair acc/margin/Δlogp）；`L159` 统一规则 ✓。
- 未闭环（R6）：
  1. **reward-hacking 审计 50–100 条只在 `L184` 的“修订对照表”里出现，正文 §2/§3/§4 没有落点**——按“声称已做”与“设计已写”不一致，需补正文或从修订表删除。
  2. **训练动态指标未进 §4 指标表**：zero-var、熵、KL、长度、PPO value loss/EV、reward 曲线——但 `L137` 的 PPO gate 依赖它们；v0.4 的 §8 bullet 3 也承诺了这些。需补一行“训练动态/稳定性”指标。
  3. DPO pair acc 的 **RLHF dev 300 对** 需要 SFT 对 300 个 dev prompt 采样 k=8 才能构造（约 300×8×L≈1.4–2.2M token 生成 + ref logprob），**未计入 P3 4h 预算**，需说明是复用/另算。
  4. pass@k 的 greedy pass@1 `max_new_tokens` 未给（pass@k 给了 2048）；建议统一写 2048。

---

## §2 C1 技术边界合规审查

### 2.1 结论：正文无越界实现项 ✓

我用关键词与逐节阅读核对：正文（§1–§8）**没有**出现 DAPO/dynamic sampling、R-DPO、CPO/CPO-NLL、IPO、SimPO、KTO、ORPO、自研 loss/RL 算法、reward model 训练、谱分析/rank-collapse、蒸馏/新模型、Agent/课程学习。`L6` 还明确“历史版本中的超纲项均不实现”——合规意识好。

| v0.5 实际使用的技术 | C1 是否允许 | 备注 |
|---|---|---|
| LoRA r16/r64、DoRA r16、QLoRA（可选）、0.6B 全参（对照） | ✓ | AdaLoRA 已排除（`L15`） |
| DPO/PPO/GRPO 标准形式 | ✓ | 手写实现是工程方式，不是算法越界；建议 C1 表补一句“标准 PPO/GRPO 可手写实现” |
| PPO 共享 backbone + scalar value head、GAE、clip、KL、entropy | ✓ | 标准组件；属实现选择，不是新算法 |
| 数据过滤/题级去重/13-gram/语义近邻/污染检查 | **边界模糊** | 未列入 C1 白名单，但属数据工程；建议显式加一行“公开数据集的 difficulty/长度过滤、去重、污染检查=允许” |
| pass@k（Chen et al.）、paired bootstrap、MDE | ✓ | 统计方法，非算法改动 |
| LiveMathBench 的 G-Pass@k | ✓ | benchmark 自带指标，不是自研 |
| `L192` “reward 噪声敏感性（可作为低成本分析）” | **边界模糊** | 不在禁用清单，但也不在白名单；建议改为“verifier 抽检/噪声审计（C1 允许的评测工程）”并写明预算，或删去 |

### 2.2 C1 真正的阻塞风险：全参对照可能被选为 RLHF 冷启动

- `v0.5:L20` 自己写“**全参只作对照基线**（项目 1 已做过 0.6B 全参）”；但 `L92` “RLHF 起点 = selection 选出的**最优 0.6B SFT checkpoint**”，`L99-111` 把 A5 全参列为 8 组之一，**没有排除 A5 被选中的可能**。若 A5（全参）在 selection dev 上最高，冷启动就是全参模型——与 C1 “全参仅对照”冲突，也与 RQ2 “哪种 PEFT 方法最优”的叙事冲突。
- 同理，A6（GSM8K 数据）/A6′（OT3 token-matched 子采样）/C1（1.7B）是否可被选为冷启动也未预注册；若 A6 被选中，RLHF 主线就变成“旧数据模型 + 新数据 RLHF”，与“新数据主线”矛盾。
- **期望**：`§1/§3.1` 加“cold-start eligibility（预注册）”：仅 A1/A2/A3（PEFT 方法轴）有资格；A5/A6/A6′/C1 只报告、不参与冷启动选择。若 A5 最优，写“全参仅作上界参考，冷启动仍取最优 PEFT 并说明”。

### 2.3 OT3“蒸馏数据”的表述边界（建议，不阻塞）

- C1 禁用“蒸馏/新模型”。v0.5 使用 OT3（QwQ-32B 生成的 CoT 数据）做 SFT——这是“使用公开蒸馏数据做标准 SFT”，不是“做蒸馏实验/新模型”。建议在 C2/C1 注一句“使用公开蒸馏数据 ≠ 本项目做蒸馏”，避免未来审计误判。
- 另：C1 白名单建议补“公开数据集的 filtering/dedup/contamination 检查”与“标准 PPO/GRPO 手写实现”，把当前灰区变白，减少重复审计成本。

---

## §3 C2 数据可追溯审查

### 3.1 逐数据集核对（`L54-64`）

| 角色 | 数据（`L`） | HF repo id | License | Revision pin | gold/答案 | 审计结论 |
|---|---|---|---|---|---|---|
| SFT 主数据 | OT3（L56） | ✓ `open-thoughts/OpenThoughts3-1.2M` | ✓ Apache-2.0 | 原则有，无 commit | ✓ 明确“不用其答案作 RLHF gold” | **✓ 合格**（revision 待 P0 落 commit） |
| SFT/RLHF 主数据 | DeepMath（L57） | ✓ `DeepMath-103K`（需确认完整 HF id） | ✓ MIT | 原则有，无 commit | ✓ “数据集自带验证答案” | **✓ 基本合格** |
| RLHF 兜底 | MATH-train（L58） | **✗ 只有文字描述，无 HF repo id** | **✗ “按数据集卡片”** | 无 commit | ✓ 官方答案 | **✗ C2 不满足** |
| RLHF 兜底 | GSM8K（L59） | ✓ `openai/gsm8k` | ✓ MIT | 原则有，无 commit | ✓ 官方 `####` | **✓ 基本合格** |
| 主评测 | MATH-500（L60） | ✓ `HuggingFaceH4/MATH-500` | **✗ “按数据集卡片”** | 无 commit | ✓ 官方答案 | **△ 待补 license/commit；建议优先用 MATH 官方 test 的 500 子集并固定文件 hash** |
| 主评测 | GSM-Symbolic（L61） | ✓ `apple/GSM-Symbolic` | ✓ CC-BY-NC-ND-4.0（仅评测） | 无 commit | ✓ 官方答案 | **△ 待补 commit + 子集规则（见 C4）** |
| 主评测 | LiveMathBench（L62） | **✗ 只有论文名，无 HF repo id** | **✗ “按数据集卡片”** | 无 commit | ✓ 官方答案 | **✗ C2 不满足** |
| 旧基线 | GSM8K test（L63） | ✓ `openai/gsm8k` | ✓ MIT | 原则有 | ✓ | ✓ |
| 通用 ppl | C4-zh / Wikipedia-zh（L64） | ✓ `allenai/c4` / `wikimedia/wikipedia` | **✗ “按数据集卡片”** | 无 commit | — | **△ 待补 license（ODC-By / CC-BY-SA）与切片规则** |

### 3.2 split 脚本/seed/命令/hash

- C2 原则（`L24-25`）：只用公开数据集、每个 split 由脚本生成、记录 seed/原始 revision/处理命令/split hash、DATA_CARD——✓ 写了机制。
- §2.1（`L56`）DATA_CARD 记录 commit/字段/过滤规则/split hash——✓ 有落点。
- §2.2（`L70-73`）题级切分、五路 hash 交集=0、报告统计——✓ 有落点。
- **但**：没有给出 **DATA_CARD 字段模板**（repo id / license URL / commit / subset 规则 / 脚本名 / seed / 命令 / 输出 sha256 / split hash），也没有写 **selection dev / RLHF dev 来自哪些数据集、如何抽、seed 多少**；MATH-500/GSM-Symbolic/LiveMathBench 的“文件 hash”未要求记录。
- **判断**：C2 机制合规，但按当前文档**还不能逐条审计到每条数据**；需 v0.5.1 补字段模板（R3），P0 下载时填实际值并冻结。

---

## §4 C3 口径冻结 + C4 公开评测审查

### 4.1 C3：冻结表缺 9 类关键字段（阻塞 R1）

`L84-97` 冻结了：底座、SFT 配方（部分）、max_len、RLHF prompt、RLHF 起点、RLHF 预算、等样本公式、解码、统计、种子。**缺**：

| 缺失项 | 为什么必须有 | 期望写法（示例） |
|---|---|---|
| SFT lr | 项目 1 实测 LoRA 1e-4、全参 2e-5 不同；不写死则“同配方”不成立 | 表内加 lr：LoRA/DoRA 1e-4、全参 2e-5（并注明“全参仅对照”） |
| DPO lr / epochs / ref 策略 | 三臂公平比较的方法定义 | DPO lr=5e-5 或 1e-5、epochs=1、ref=冻结 SFT（与 v0.3 一致） |
| RLHF rollout 解码 | 决定响应长度 L、步数与成本；`L94` 公式依赖 L | GRPO/PPO rollout：T=0.8、top_p=0.95、max_new_tokens=1024（或 1536） |
| RLHF batch / 每步 prompt 数 | `L94` 公式隐含“8 prompts/步”，但正文没写 | 写明 GRPO/PPO 每步 8 prompt、G=8/4、grad accum |
| BC 样本量/步数 | “正确样本继续 SFT 1 epoch”没有 n/token/步数 | n=chosen 样本数、1 epoch、同 LoRA 配置、token 数报告 |
| token 上限数值 | C3 明确列“token 上限”；`L90` 只有“按 token 封顶” | 例如“SFT ≤20M train tokens（2 epoch 封顶）”；A6/A6′ ≤2M |
| 等样本“预算”数值 | `L94` 公式的“预算”未定义，步数无法复算 | 定义“等样本预算 = 1k×8×L（DPO 离线生成 token 数）”，GRPO/PPO 按此换算并报实际步数 |
| benchmark 子集规则 | C4 要求公开标准、不挑样本 | GSM-Symbolic：哪个 set/模板、seed 42 如何抽；LiveMathBench：精确 n、En split、G-Pass@k 的 k/T/采样数 |
| math_verify 版本/文件 hash | C4 要求固定版本离线 | 写“math_verify==X.Y.Z，wheel 离线包，sha256 写入 results” |

### 4.2 C3：per-arm 特例是否被允许

| per-arm 差异 | 性质 | 判断 |
|---|---|---|
| A5 全参 lr 2e-5 vs LoRA 1e-4 | 方法定义 | 允许，但必须写进 C1“仅对照”+ 冻结表“方法定义例外” |
| A6/A6′ 数据与 token（~2M）vs A1–A3（12–27M） | 研究变量（数据轴） | 允许，预注册即可 |
| C1 1.7B（不同模型规模） | 研究变量（规模轴） | 允许，只做 SFT |
| GRPO G=8/PPO G=4、clip/KL/lr | 方法定义 | 允许，但需与冻结表分开列“method-defining hyperparams” |
| DPO 4h 含 1.5h 数据生成；BC 2h | 预算分配（非训练口径） | 允许，但需写明“4h 是端到端 budget，不等于 4h 训练” |
| 6h cap vs 4h 主口径 | **口径歧义** | 必须写“6h 结果只进附录” |

**判断**：C3 目前“冻结”只完成约 70%；直接进入 P0 会导致 lr/token/rollout 长度在实现期临时决定——正是用户要避免的口径漂移（R1）。

### 4.3 C4：公开评测标准基本合规，协议待细化

| Benchmark | 规模 | 指标 | 许可/来源 | 判断 |
|---|---|---|---|---|
| GSM8K test | 1319 | greedy pass@1、pass@k | `openai/gsm8k` MIT ✓ | ✓ |
| MATH-500 | 500 | greedy pass@1、pass@k | `HuggingFaceH4/MATH-500`；license 待补 | △ 建议改用 MATH 官方 test 的 500 子集并固定 hash |
| GSM-Symbolic | 500 子集（seed 42） | greedy pass@1 | `apple/GSM-Symbolic` CC-BY-NC-ND-4.0（仅评测）✓ | △ 缺“哪个 config/模板、如何抽 500” |
| LiveMathBench En | 200–300 | greedy pass@1、G-Pass@k | repo id/license 缺；G-Pass@k 参数缺 | △ 需补 repo id、精确 n、track、k/T/采样数 |
| 通用 ppl | 2000 段 | token-level ppl | C4-zh / Wikipedia-zh；license 待补 | △ 需补 license/切片 hash |
| DPO 偏好层 | RLHF dev 300 对 | pair acc/margin/Δlogp | — | △ dev 生成成本未计 |

**合规项**：不自定义 benchmark、不改测试集、不挑样本、greedy pass@1 + Chen et al. pass@k、math_verify 固定版本离线、公开中文语料 ppl——方向 ✓。**缺的只是“可审计的细则”**（并入 R1/R3/P0）。

---

## §5 预算、人时与可行性

### 5.1 预算算术

- 设计：P1 10–14 + P2 4–8 + P3 14–16 + 评测 12–15 = **40–53h**；×1.2 = **48–64h ≤80h**；成本 48–64h×¥1.2–1.9 = **¥58–122（设计写 ¥60–140 含余量）≤¥400** ✓。
- **但表格不自洽**（R4）：
  1. §3.3 上界：A1/A2/A3/A5 16h + A6 1.5 + A6′ 1.5 + C1 8 = 27h（Phase A/P2）；加 P3 16 + 评测 15 = **58h > 53h**。
  2. B4 的 seed 复核（选中 SFT ~1–2h + 1 RLHF 臂 4h）**未列入**；按设计总表计入后 **45–59h → ×1.2 = 54–71h**；按 §3.3 资源表上界计入后 **63–64h → ×1.2 ≈ 76–77h**（仍 ≤80h，但必须写成“总预算 55–77h ≤80h”之类，而不是现在的 48–64h）。
  3. A6′ 的 ~2M token 与 3–4k 样本矛盾（应为 ~1.1–1.7k）。
  4. P1 “8 组”与实际 6 个训练配置不符。
- **判断**：80h 硬上限在修正后**大概率仍成立但余量很薄**：按设计总表 + seed = 45–59h（×1.2=54–71h）；若按 §3.3 上界 + seed = 63–64h（×1.2≈76–77h），逼近 80h。**建议 v0.5.1 直接给“逐项 + 1.2 余量”表，明确 1.2 是否已含 seed，并保证 ≤80h；否则应把 A2 或 PPO 的 4h 预留降一档。**
- 成本即使按 ¥2.4/h 4090 也有 ¥115–170，仍 ≤¥400 ✓；A100 已砍，无额外高价卡。

### 5.2 人时与 Tier-1

- 设计已承认：5–6 周 ×15–20h = 75–120h vs 估计 110–160h → 主计划 3 周 Tier-1（20–26h 租用）——**这是 v0.5 相对 v0.4 最重要的可行性改进** ✓。
- Tier-1 内容：数据/verifier + A1/A6 + DPO/GRPO/BC + MATH-500/GSM-Symbolic + 遗忘 ppl；不含 PPO/1.7B/pass@k/seed——与 20–26h 租用大致吻合（A1 1–2 + A6 1–1.5 + DPO 4 + GRPO 4 + BC 2 + 评测 8–10 + gate/overhead 2 ≈ 22–25h）✓。
- 仍需注意：Tier-1 的“数据/verifier”在本地需 30–40 人时（题级去重/五路切分/两套 verifier/单测），若用户每周 15h，W1 仍可能吃紧；建议 Tier-1 的 P0 数据 pipeline 用“最小可用版”（metadata 过滤 + 500 题校准），把全量污染检查放 P1 前。

### 5.3 3 周 Tier-1 是否可交付

- 可以，前提：① 优云权限在 1 周内开放；② PPO 不出现在 Tier-1；③ 评测用 vLLM + 只跑 MATH-500/GSM-Symbolic；④ 1 seed。交付物是“SFT→DPO/GRPO/BC + 数据/verifier 工程 + 公开评测”，足够写总结 v2 的第一版；PPO/1.7B/pass@k 作为 stretch——与设计一致。

---

## §6 新问题/回归（v0.5 新引入或未闭环）

| # | 问题 | 证据 | 影响 | 建议 |
|---|---|---|---|---|
| N1 | **Phase B 可训性回归**：v0.5 删除了 v0.4 的 N1（band 0.2–0.8、两阶段采样、zero-var<20%），全文无 zero-var/难度分布 | `L91`（RLHF prompt 只有 DeepMath 1k）；全文 grep 无 zero/band | DeepMath 5–9 难 + 0.6B → GRPO 组内全对/全错多、PPO value 无信号；Phase B 可能整体“训不动” | 恢复“**静态**预注册筛选”（不是 DAPO 的 dynamic sampling）：P0 用 500 题 G=8 测 pass-rate 分布，预注册 band/难度规则 + zero-var 指标 + 回退顺序；C1 不与此冲突 |
| N2 | 主结果 checkpoint 规则缺失 | v0.4 `§4` 有“6h 末步、dev 只 gate、dev-best 附录”；v0.5 无对应句 | 若执行时用 dev-best → 选点偏差；等算力比较被污染 | 写“主结果=4h 末步/实际早停点；dev 只 gate/早停；dev-best 仅附录” |
| N3 | PPO gate 阈值与早停不一致 | `L137` 1.4 点 vs `L138` CI<−3 | 0.48σ 阈值会随机判失败/失败分析 | gate 改“dev 配对 CI 下界 ≥ SFT−3”或“≥SFT−3（≈1σ）” |
| N4 | DPO format-matched vs RL 格式错误=0 未对齐；BC 样本/token 未对齐 | `L131` DPO format-matched；`L134` BC 1 epoch；无格式/样本量说明 | 三臂训练分布不同，“同 reward”不严格 | DPO 保留格式错误 rejected 作负例（或说明丢弃），BC 用与 DPO chosen 同 n/token；报三臂格式错误率 |
| N5 | 等样本“预算”未定义 | `L94` | 步数不可复算；GRPO 125 vs 20 步差 6 倍 | 定义为“1k×8×L（DPO 离线生成 token）”，GRPO/PPO 按此换算并报实际步数/token |
| N6 | 6h cap vs 4h 主口径 | `L93` | 若某臂跑 6h，等算力被破坏 | 写“6h 结果只进附录/用于 PPO 稳定性探索” |
| N7 | reward-hacking 审计只在修订表；动态指标缺 | `L184` vs §2–§4 | B6 声称完成但正文不可执行 | §4 加“训练动态/稳定性”行（zero-var/熵/KL/长度/value loss/EV/reward 曲线）+ reward-hacking 审计 50–100 条 |
| N8 | selection dev/RLHF dev 来源/seed/hash 未写 | `L72` | C2 审计断链；selection 可解释性弱 | 写明各自数据集/抽取规则/seed/hash |
| N9 | RLHF dev 300 对生成成本未计 | `L158` | DPO pair acc 需 300×8×L 生成，约 0.3–0.5h+ref logprob | 计入 P3 或注明复用/另算 |
| N10 | RQ1 提“OT3/DeepMath 过滤”，但 SFT 主数据只有 OT3（DeepMath SFT 可选） | `L44` vs `L56-57` | RQ 与矩阵不完全对应 | RQ1 改为“OT3（DeepMath 仅可选复现）” |
| N11 | RQ3 “同分更省算力”在固定 4h 下不可测 | `L46` | 措辞与等算力协议冲突 | 改为“等算力下 pass@1 更高，或达同分所需 step/token 更少（用 equal-sample 副表）” |
| N12 | “8 组”计数错误 | `L165` | 预算与组数不匹配 | 改“0.6B 6 训练组 + 基座；1.7B 1 组” |

---

## §7 必须修复项（阻塞）与 P0 必核项

### 7.1 阻塞项（R1–R6；全部文档级，不需 GPU）

| ID | 级别 | 位置 | 现状/证据 | 期望（可验证） |
|---|---|---|---|---|
| **R1** | **阻塞** | `v0.5:L84-97`（C3 表）+ `L148-159`（C4 表） | 冻结表缺 SFT/DPO lr、token 上限数值、RLHF rollout 解码（T/top_p/max_new_tokens）、RLHF batch/每步 prompt、BC 样本量、等样本“预算”值、benchmark 子集规则、math_verify 版本 | 补全 9 类字段（§4.1 表）；把“method-defining 超参”单列；给 DATA_CARD/结果 schema；YAML 校验列出允许变化的预注册键 |
| **R2** | **阻塞** | `v0.5:L20, L92, L99-111` | A5 全参在 selection 候选池内，可能被选为 RLHF 冷启动 → 违反 C1“全参仅对照”；A6/A6′/C1 是否可被选未预注册 | 加“cold-start eligibility”：仅 A1/A2/A3 有资格；A5/A6/A6′/C1 只报告；若 A5 最优，注明“上界参考，冷启动仍取最优 PEFT” |
| **R3** | **阻塞** | `v0.5:L54-64`（数据卡）+ `L70-73` | MATH-train/LiveMathBench 无 HF repo id；4 处 license 为“按数据集卡片”；revision 无 commit；无 split 脚本/seed/命令/hash 字段；selection dev/RLHF dev 来源未写 | 补 DATA_CARD 字段模板（repo id/license URL/commit/subset 规则/脚本名/seed/命令/输出 sha256/split hash）；每数据集至少给预期 license 值；P0 填实际值并冻结 |
| **R4** | **阻塞** | `v0.5:L117-124, L165-169`；`L94` | A6′ 3–4k×600–900×2 = 3.6–7.2M ≠ ~2M；P1 “8 组”实际 6 组；资源表上界 58h > 总表 53h；B4 seed 复核未入预算；等样本“预算”未定义 | 修正 A6′ n（~1.1–1.7k）或 token 目标；P1 改“6 训练组 + 基座”；给“逐项 + 1.2 余量”预算表（含 seed，保证 ≤80h）；定义等样本预算=1k×8×L 并给 GRPO/PPO 步数公式示例 |
| **R5** | **阻塞（可行性）** | `v0.5:L91`（全文无 band/zero-var） | v0.4 N1 被整段删除，DeepMath-103K 难题上 GRPO/PPO 可能零信号；C1 禁的是 DAPO 的“训练中 dynamic sampling”，**静态预注册难度/可解性筛选属数据工程，不越界** | 恢复“静态预筛（P0 用 500 题 G=8 测 pass-rate 分布，预注册 band 规则）+ zero-var 指标 + 回退顺序”；或给 pilot 证据说明不需要并监测 zero-var |
| **R6** | **阻塞** | `v0.5:L92-93, L137-138, L184` | 主结果 checkpoint 规则缺失（4h 末步 vs dev-best）；PPO gate 1.4（0.48σ）与早停 CI<−3 不一致；reward-hacking 审计只在修订表；训练动态指标（zero-var/熵/KL/长度/value）未进指标表 | 写“主结果=4h 末步/实际早停点；dev 只 gate/早停；dev-best 仅附录”；gate 改“≥SFT−3 或 CI 下界”；§4 加训练动态/reward-hacking 行；seed 复核臂预注册为 DPO |

> 以上 6 项都不需要改实验计划、不需要 GPU；Lead 修 v0.5.1 后我按“只核 R1–R6 + 是否引入新问题”复审。修完预期：四维 4/4/2/4，综合 4/5，通过。

### 7.2 P0 必核项（设计通过后、下载数据/租卡前）

1. DATA_CARD 实际值：每个 repo 的 commit hash、license URL、subset 规则、处理命令、split hash、文件 sha256。
2. 题级 hash 五路交集=0 的脚本断言输出；原始行/去重后题数/每题答案数/13-gram 两档。
3. gold 抽检 100–150 条的噪声率 ≤5%；extractor coverage ≥95%；gold invalid 与模型 parse-fail 分开。
4. P0 实测 avg response len L、500 题 G=8 pass-rate 分布、zero-var 预估、DeepMath 难度/可解性统计；据此填 §3.3 精确值。
5. math_verify 版本/离线 wheel/sha256；4 个 benchmark 的固定文件 hash；GSM-Symbolic 子集/LiveMathBench 子集的生成脚本与 seed。
6. Phase A 实测 GPU-h/显存 vs 资源表；P1/P2/P3/评测实际消耗 vs 预算；seed 复核的实际成本。

### 7.3 建议项（不阻塞，但建议 v0.5.1 顺手做）

| ID | 建议 | 成本 |
|---|---|---|
| S1 | C1 白名单补“数据过滤/去重/污染检查”“标准 PPO/GRPO 手写实现”“verifier 抽检/噪声审计”，把灰区变白 | 0.3h |
| S2 | 在 C1/C2 注“使用 OT3 公开蒸馏数据 ≠ 做蒸馏实验” | 0.1h |
| S3 | DATA_CARD 字段模板 + 结果 JSON schema + YAML 校验清单（C2/C3 的执行载体） | 1h |
| S4 | benchmark 协议附录（子集脚本/参数/文件 hash/max_new_tokens/贪婪解码） | 1h |
| S5 | 把“6h cap”删掉或明确只作 PPO 稳定性附录；主表只用 4h 末步 | 0.2h |
| S6 | Phase A 资源表加“数据→token→GPU h”三列联动，P0 实测后重填 | 0.5h |
| S7 | DPO/BC 与 RL 的格式/样本对齐规则写清 | 0.5h |
| S8 | RQ1/RQ3 措辞与矩阵对齐（N10/N11） | 0.2h |
| S9 | 总结/报告只写公开 benchmark 最终数字；1 seed/0.6B/规则 reward 边界写在 README | 0.5h |
| S10 | Tier-1 的 P0 数据 pipeline 用最小可用版（metadata 过滤 + 500 题校准），全量污染检查放 P1 前 | 0.5h 文档 |

---

## §8 四维评分与一句话总评

### 8.1 评分

| 维度 | 分数 | 理由 |
|---|---|---|
| 合理性 | **4/5** | B1/B2/B3/B4 的方向性问题已修；剩余 R1/R5/R6 是口径与可训性细节 |
| 完整性 | **4/5** | B5/B6 表已补；缺训练动态指标、reward-hacking 正文、C2 字段模板 |
| 创新性 | **2/5** | C1 主动限制在“标准 PEFT + 标准 RLHF”，创新上限低——不是执行问题，是定位问题；总结/报告应按“可追溯 + 统一口径 + 公开评测 + 负结果”写，不按“创新算法”写 |
| 可行性 | **4/5** | 预算算术成立、3 周 Tier-1 明确、人时风险已承认；扣分在 C3 未冻结会带来执行漂移、seed 预算未计 |
| **综合** | **3.5/5** | 修完 R1–R6 后预期 4/5，可进入 P0（仍暂停、不租卡） |

### 8.2 一句话总评

**v0.5 把上一轮的“方向性问题”基本修好了（gold 来源、题级切分、4h 等算力、统计计划、资源表、指标表都到位），C1/C2/C4 主体合规；但它还没真正“冻结口径”：lr/token 上限/rollout 解码/等样本预算没写、全参可能被选为冷启动、Phase B 删掉了可训性保障、预算表内部对不上——把这 6 个文档级阻塞项修成 v0.5.1，即可判通过并继续暂停等优云权限，不需要返工实验计划。**

---

## §9 复审响应（给 Lead 的 5 条摘要，见 send_message）

1. 结论：**不通过（本轮）**，6 个阻塞项 R1–R6 全部文档级，预计 v0.5.1 一轮可过；task-10 暂不 complete（按“通过后 complete”规则）。
2. B1–B6：B1/B3 完整；B2/B4/B5/B6 部分（等样本预算未定义、主 checkpoint 规则缺、seed 预算未计、A6′ 算术错、reward-hacking 只在修订表）。
3. C1：正文无越界实现项（无 DAPO/R-DPO/IPO/SimPO/reward model/rank-collapse/蒸馏）；但 A5 全参可能被选为冷启动（违反“全参仅对照”）、数据过滤/手写 PPO 白名单需明示。
4. C2/C3/C4：C2 机制合规但 MATH-train/LiveMathBench 缺 HF repo id、4 处 license 占位、无 commit/split 字段；C3 未冻结（缺 lr/token 上限/rollout 解码/等样本预算 9 类）；C4 benchmark 标准合规，GSM-Symbolic 子集/LiveMathBench 规模/G-Pass@k/math_verify 版本待细化。
5. 预算 40–53×1.2=48–64h 算术成立、成本 ≤¥400 成立、3 周 Tier-1 可行；但资源表上界 + seed 复核应重算（仍 ≤80h）；Phase B 删了 N1（band/zero-var）是新增可行性风险——静态筛选不是 dynamic sampling，可保留。
