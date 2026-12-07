# PPT v2 逐页大纲（叙事 + 图表 + 归因版）

> 项目：项目 2 后训练实验（Qwen3-0.6B / 1.7B）
> 版本：v2.1（2026-12-07，18 主线 + 2 附录）；旧版 v1 保留在 外部 `大模型后训练实习_archive_20261207/ppt_v1.zip`
> 输出：`reports/interview/ppt_v2/项目2_后训练实验_面试汇报_v2_20261207.pptx`
> 构建脚本：`projects/project2-posttrain/scripts/build_ppt_v2.py`
> 读者：后训练 / 算法 / 工程实习面试官、技术评审、导师

## 0. 设计原则

```text
1. 叙事优先：问题 → 设计 → 证据 → 归因 → 边界 → 决策；不做日志流水账
2. 先写判定再跑实验：MDE 1.5pp、paired bootstrap 95% CI、E 只评一次
3. 每个关键实验一页证据 + 一张归因表（10–11 字段）
4. 每张图正文写“这张图说明 / 这张图不能说明”
5. 数字全部来自 FINAL_RESULTS_SUMMARY_20261207 / 结果 JSON；不编数字
6. 禁用表述：DAPO 显著、RL 无效、容量是唯一原因、held-out = E
```

## 1. 章节结构（18 页）

| 章节 | 页码 | 作用 |
|---|---|---|
| 00 封面 + 速览 | 1–2 | 先给结论，再给路线图 |
| 01 问题 | 3 | 三个可证伪问题 + 预注册判定规则 |
| 02 设计 | 4–7 | 数据切分 → 证据地图 → SFT 选型 → RL 方法/gate |
| 03 证据 | 8–16 | E primary → held-out → 迁移 → pass@k → abstention → 1.7B → PPO → 工程修复 |
| 04 归因与边界 | 17 | 归因总表 + 五个非互斥解释 + 不能写清单 |
| 05 决策 | 18 | 不上线 DAPO；三步下一步；交付价值 |

## 2. 逐页大纲

### S1 · 封面

- 章节：00 封面
- 标题：后训练实验：SFT 选型、RL 方法比较与负结果归因
- 副标题：Qwen3-0.6B / 1.7B · E 四 benchmark 只评一次 · 2 seed · 预算 100 GPU h
- 一句话结论（封面主结论条）：**DAPO 没有显著优于 GRPO；本轮不上线 DAPO。**
- 内容要素：kicker `POST-TRAINING / PROJECT 2 · v2`；统计条 4 benchmark / 7 arms / 2 seed / 1× E；日期 2026-12-07；演讲人占位
- 图/表：无（深色封面，与 v1 视觉延续）
- speaker notes 要点：这不是“跑一个 DAPO 涨点”的项目，而是完整后训练实验链 + 负结果归因 + no-go 决策；10 分钟讲完，先讲问题再讲证据。

### S2 · 一页速览

- 章节：00 速览
- 标题：一页速览：三个结论、一个决策
- 一句话结论：E 上 Δ=GRPO−DAPO −0.22pp（DAPO 高 0.22pp，CI 跨 0）；分布内有提升但未迁移到 E；决策是不上线 DAPO。
- 内容要素：三张结论卡
  1. E primary：DAPO 40.84% / GRPO 40.62% / SFT 39.65% → −0.22pp，CI 跨 0，未观察到显著差异
  2. 分布内 vs 分布外：held-out 204 条 DAPO 24.26% vs SFT 18.63%（+5.63pp）；E 上 DAPO vs SFT +1.28pp，CI [−0.32,+2.88]
  3. 决策：DAPO 不进入部署候选；保留 SFT / GRPO 基线；不替换线上模型
  - 底部“不能写”条：不写 DAPO 显著 / 不写 RL 无效 / 不写容量唯一原因 / 不把 held-out 当 E
- 图/表：无（卡片 + 数字）
- speaker notes 要点：先亮结论和边界，避免面试官以为要听“涨点故事”；三张卡分别对应统计、迁移、决策。

### S3 · 问题

- 章节：01 问题
- 标题：把“能不能上线”拆成三个可证伪问题
- 一句话结论：先写判定标准和“不能写什么”，再跑实验。
- 内容要素：三张 RQ 卡
  - RQ1 起点：0.6B SFT 选 A2 还是 A3？→ 判定：宏平均差 ≥ MDE 且 CI 不含 0 才算稳定差异
  - RQ2 方法：DAPO 是否优于 DPO/PPO/GRPO？→ 判定：E paired macro Δ ≥ 1.5pp 且 95% CI 不含 0
  - RQ3 业务：RL 能否改善 K12 风险—覆盖？→ 判定：wrong-accept ≤ 5% 下 coverage Δ ≥ 2pp 且 CI 不含 0
  - 预注册条：MDE 1.5pp | paired bootstrap 10k | E once | |Δ|<MDE 或 CI 跨 0 写“未观察到显著差异”
- 图/表：无（RQ 卡片 + 判定条）
- speaker notes 要点：三个问题都可被数据否定；提前写判定，避免看到 null 再找解释；这也是后面所有“未观察到”措辞的来源。

### S4 · 设计与数据切分

- 章节：02 设计
- 标题：数据切分：题级互斥 + E 只评一次
- 一句话结论：A 训 SFT、B_band 训 RL、C/D1 只做 dev、E 只评一次；先堵住选择偏差。
- 内容要素：
  - 左：数据集表（canonical | 行数 | 角色）：D-SFT-TRAIN-A 10,900；D-RL-TRAIN-BBAND 481；D-RL-PAIRS-BBAND 503；D-SFT-DEV-C 300；D-RL-DEV-D1 150；D-EVAL-TEST-E 2,519（E_gsm8k 1,319 / E_math500 500 / E_gsmsym 500 / E_livemath 200）
  - 右：流水线图 A → SFT A2 → RL（DPO/PPO/GRPO/DAPO）→ gate（D1）→ E once → secondary（held-out / pass@k / abstention / 1.7B）
  - 边界框：K12 ⊂ A6（对 A6 非 held-out）；E_business ⊂ E_GSM8K（不是第二个 test）；B_band 是 A2 难度带 0.2–0.8，结论不外推到 B 全池
- 图/表：数据表 + 流水线图（形状绘制）
- speaker notes 要点：数据题级互斥；E 不进入训练/选型/阈值；B_band 按 A2 pass_rate 0.2–0.8 过滤 481 条；DPO pairs 也来自 B_band，避免“方法 vs 分布”混杂。

### S5 · 证据地图

- 章节：02 设计
- 标题：证据地图：1 个 primary + 5 个 secondary
- 一句话结论：只有 E primary 能决定方法结论，其余全部只作诊断。
- 内容要素：表（证据 | 规模/数据 | 与 E 的关系 | 能回答 | 不能回答）
  | E primary | E 2,519（4 benchmark macro） | 是 E 本身 | 方法级 null | 小效应 |
  | B_band held-out | 204 条 | 与 E 分布不同 | 分布内适配 | 泛化 / 上线 |
  | pass@k | E_math500 前 250 条 | E 子集 | 采样覆盖 | 完整 E |
  | abstention | K12 200 / E_business 500 | 业务代理 | 风险—覆盖 | 真实业务 |
  | 1.7B scale | E_math500 500 | 单 benchmark | 方向性 | 容量结论 |
  | PPO | invalid | 不参评 | 失败模式 | 方法结论 |
- 图/表：证据地图表
- speaker notes 要点：先声明证据层级，防止把 held-out / pass@k / 1.7B 当主结论；后面每页都标“能/不能”。

### S6 · SFT 选型（设计决策）

- 章节：02 设计
- 标题：SFT 起点：A2 与 A3 基本打平，选 A2
- 一句话结论：A2/A3 宏平均 39.32% vs 39.06%（差 0.26pp），未观察到稳定差异；选 A2 进 RL。
- 内容要素：
  - 图 F3：A2 vs A3 的四 benchmark + macro 分组柱（P5，2 seed：43/44）
  - 数字：A2 GSM8K 61.18 / MATH-500 32.10 / GSM-Symbolic 57.50 / LiveMathBench 6.50 / macro 39.32；A3 60.58 / 32.60 / 55.30 / 7.75 / macro 39.06
  - 选择理由：A2 GSM-Symbolic 更稳（+2.2pp）、评测更快（GSM8K 约 61min vs A3 约 108min）；D1 1.7B 只作规模边界（macro 53.13，不与 0.6B 混表）
  - 归因表（compact 10 字段）：假设=LoRA r64 足够；变量=PEFT 方法/r；对照=A3 DoRA r16；数据=P5 四 benchmark 2 seed；判定=Δ≥MDE 且 CI 不含 0；结果=+0.26pp；直接原因=GSM-Symbolic / 速度；竞争解释=seed 少、LiveMath 方差大；证据强度=弱；不能说明=容量/PEFT 上限；决策=选 A2
- 图/表：F3 + 归因表
- speaker notes 要点：不能写“A2 显著优于 A3”；A2 vs A3 差异小于 2 seed 可分辨范围；D1 是 Tier-2，不混进 PEFT 主表。

### S7 · RL 方法设计与 gate

- 章节：02 设计
- 标题：RL 方法：四方法同分布同预算，DAPO 四个机制已实现
- 一句话结论：DPO/PPO/GRPO/DAPO 用同一 B_band 分布与 250 步预算；gate 只验证链路，不作方法结论。
- 内容要素：
  - 方法表（方法 | 数据 | 步数/预算 | 关键 recipe）：DPO 503 pairs（62 步早停，D1 dev best）；PPO/GRPO/DAPO B_band 481（250 步）；GRPO KL 0.02；DAPO KL 0；控制臂 KL0 / DS control（仅 s42）
  - DAPO 四机制 chips：Dynamic Sampling / Clip-Higher / Token-Level Loss / Overlong Reward Shaping → “实现完成 ≠ 每个机制有效”
  - gate 表（D1 n=150，40–100 步）：SFT 17.33 / DPO 16.00 / GRPO 20.00 / PPO 18.00 / DAPO 22.00；format 64.67/64.00/72.00/55.33/73.33；46/0 PASS
  - gate 用法/不能用法条：gate 的 22% vs 20% 不写“方法提升”；单 seed、几十步
- 图/表：方法表 + DAPO 机制 chips + gate 表
- speaker notes 要点：预注册 recipe 差异（DAPO KL=0 vs GRPO KL .02）意味着主比较含 recipe 差异，所以只写方法级结论，不写“纯算法差异”；PPO 在 gate 正常，full 阶段失败，正好说明 gate 只见稳定性不见 full 行为。

### S8 · E 主结果

- 章节：03 证据
- 标题：E 主结果：DAPO 最高，但没有显著优于 GRPO
- 一句话结论：DAPO 40.84% / GRPO 40.62% / SFT 39.65%；Δ=GRPO−DAPO 2seed −0.22pp（DAPO 高 0.22pp），CI 跨 0。
- 内容要素：
  - 图 F1（左）：E 四 benchmark macro pass@1 七臂柱状（SFT 39.65 / BC 39.69 / DPO 40.26 / GRPO 40.62 / KL0 40.63 / DS control 40.69 / DAPO 40.84）；标注 DPO/GRPO/DAPO 为 2 seed，其余 1 seed；轴起点 38 并在图注声明
  - 图 F2（右）：主比较差值 + 95% CI forest（DAPO−GRPO s42 −0.269 [−1.844,+1.327]；s43 −0.174 [−1.852,+1.418]；DAPO−SFT +1.278 [−0.319,+2.881]；GRPO−SFT +1.009 [−0.603,+2.650]）；±MDE 1.5pp 阴影；2seed 均值 −0.22pp 单独标注（端点未汇总，不画 whisker）
  - 图注两行：这张图说明 = 排序稳定在 39.6–40.9% 窄带；不能说明 = 差异显著 / 小效应
- 图/表：F1 + F2
- speaker notes 要点：E 只评一次；排序不等于显著；MDE 1.5pp 意味着只排除 >1.5pp 的稳定提升；不能写“DAPO 显著”。

### S9 · E primary 归因表

- 章节：03 证据
- 标题：E primary 归因：null 是“效应 < MDE 且 CI 跨 0”，不是“DAPO 无效”
- 一句话结论：当前设计只能排除 >1.5pp 的稳定提升，不能排除小效应。
- 内容要素：全宽归因表（11 字段）
  | 出发点/假设 | DAPO 四机制在 0.6B/B_band 250 步下应优于 GRPO |
  | 自变量 | DAPO recipe（DS + clip-higher + token-level + overlong，KL=0）vs GRPO（KL=0.02） |
  | 对照 | GRPO 2 seed（s42/s43）；SFT A2 为锚点；另有 BC/DPO/KL0/DS control 单 seed |
  | 数据/评测 | D-EVAL-TEST-E 2,519（4 benchmark），benchmark-macro pass@1，2 seed |
  | 判定标准 | Δ≥MDE 1.5pp 且 paired bootstrap 95% CI 不含 0 |
  | 结果 | DAPO 40.84% / GRPO 40.62% / SFT 39.65%；2seed −0.22pp；vs SFT +1.28pp [−0.32,+2.88] |
  | 直接原因 | 统计：CI 跨 0 且 |Δ|<MDE；排序差 0.22pp 小于 MDE 的 1/6 |
  | 竞争解释 | 预算（250 步）、分布（B_band→E 迁移）、容量（0.6B）、机制 no-op、recipe 差异 |
  | 证据强度 | 强（对“稳定大效应”的否定）；弱（对小效应） |
  | 不能说明什么 | 不能写 DAPO 无效 / 无潜力；不能排除 <1.5pp 小效应；不含 7B |
  | 决策含义 | 不把 DAPO 作为上线候选；不追加 0.6B 同配方预算 |
- 图/表：全宽归因表
- speaker notes 要点：这是整个项目的中心页；null 有两种含义，我们只能主张“bounded null”；面试追问“为什么不做更多 seed”时回到预算 100 GPU h。

### S10 · B_band held-out（204）

- 章节：03 证据
- 标题：held-out 204：RL 在训练分布内有描述性提升
- 一句话结论：SFT 18.63% / GRPO 21.81% / DAPO 24.26%；DAPO vs SFT +5.63pp（描述性，无 CI）。
- 内容要素：
  - 图 F4（左）：dumbbell，per-seed 点 + 2seed 均值：SFT 18.63（1 seed）；GRPO 21.57/22.06→21.81；DAPO 22.06/26.47→24.26；标注 +3.18 / +5.63 / +2.45pp
  - 右侧数字卡：204 条完整；DAPO s42 1 条 verify_timeout 按错误计入（有效 203/204，约 22.17%，不改变量级）
  - 归因表（compact 10 字段）：假设=RL 改善同分布可解率；变量=方法；对照=SFT；数据=B_band_holdout 204；判定=描述性升级 + 方向一致；结果=+5.63/+3.18；直接原因=format 74.5%→95.1% 与 pass 数 38→54；竞争解释=同分布记忆/格式适配；证据强度=中；不能说明=泛化/上线；决策=只作诊断
  - 图注：这张图说明=分布内提升；不能说明=E 提升 / 线上收益
- 图/表：F4 + 归因表
- speaker notes 要点：held-out 是 B_band 同分布，不是 E；DAPO s43 26.47% 是单 seed，不能写“DAPO 稳定 +2.45”；timeout 计入不剔除是审计要求。

### S11 · 迁移归因

- 章节：03 证据
- 标题：迁移归因：提升集中在分布内，到 E 缩到 +1.28pp 且不显著
- 一句话结论：同一组对照在 held-out 是 +5.63/+3.18pp，在 E 只剩 +1.28/+1.01pp 且 CI 跨 0。
- 内容要素：
  - 图 F5：分组柱——分布内（held-out）vs 分布外（E）三组差值：GRPO−SFT +3.18 vs +1.01；DAPO−SFT +5.63 vs +1.28；DAPO−GRPO +2.45 vs −0.22；E 组画 CI whisker（有端点的两组）+“不显著”标注；held-out 组标“描述性，无 CI”
  - 右列：五个非互斥解释（B_band 是难度带 / E 题型长度不同 / final-answer reward 只奖励答案 / 250 步只够分布内适配 / DAPO 机制可能改变长度格式而非推理）
  - 归因结论条：学到的是分布内适配，不是通用 reasoning 提升；“这不等于 RL 无效”
- 图/表：F5
- speaker notes 要点：这是“为什么 null 但 held-out 有提升”的核心回答；五个解释非互斥，当前实验不能分离；不能写“DAPO 泛化更好”。

### S12 · pass@k（250）

- 章节：03 证据
- 标题：pass@k：DAPO 没有采样覆盖优势
- 一句话结论：DAPO pass@8 59.2% < GRPO 60.0%，pass@1/4/8 都没有稳定优势。
- 内容要素：
  - 图 F6（左）：pass@1/4/8 折线，SFT（28.25/49.50/58.00）、GRPO 2seed 均值（30.30/50.95/60.00）、DAPO 2seed 均值（29.53/50.55/59.20）；淡色 per-seed 线显示 seed 波动
  - 右侧：读数（DAPO s42 pass@8 60.0 / s43 58.4；GRPO s42 59.2 / s43 60.8）+ “pass@k 只有 250 条，是 E_math500 子集，不是完整 E”
  - 归因表（compact）：假设=DAPO 机制改善探索/采样覆盖；变量=方法；对照=GRPO/SFT；数据=E_math500 前 250 条 × 8 采样；判定=pass@8 稳定更高；结果=59.2 < 60.0；直接原因=pass@8 均值低 0.8pp、pass@1 低 0.77pp；竞争解释=250 条方差大、seed 交互；证据强度=中；不能说明=完整 E / 推理能力；决策=不支持上线
- 图/表：F6 + 归因表
- speaker notes 要点：pass@k 是 secondary；DAPO s42 看起来好但 s43 掉，说明 seed 交互；不能写“DAPO 采样更好”。

### S13 · abstention

- 章节：03 证据
- 标题：abstention：GRPO coverage 最高，DAPO wrong-accept 最差
- 一句话结论：风险—覆盖没有业务优势；DAPO wrong-accept 8.5% 高于 GRPO 6.5%。
- 内容要素：
  - 图 F7（左，双面板）：左 panel 覆盖率（接受 vs 转人工）：SFT 50.0/50.0；GRPO 55.4/44.6；DAPO 52.0/48.0；右 panel wrong-accept：6.4 / 6.5 / 8.5，带 95% CI，5% 目标线
  - 右侧：口径（K12 200 校准 τ=0.625 目标风险 5% → E_business 500 评测）+ 关键诚实点：校准集 wrong-accept 4.4–4.9%，评测集 6.4–8.5%，说明校准到评测有分布偏移
  - 归因表（compact）：假设=RL 让模型更“知道自己不会”；变量=方法；对照=SFT/GRPO；数据=K12 200 + E_business 500；判定=coverage Δ≥2pp 且 wrong-accept≤5%；结果=GRPO 55.4% 最高、DAPO 8.5% 最差；直接原因=wrong-accept 未达标；竞争解释=K12 非 A6 held-out、阈值可行性；证据强度=弱—中；不能说明=真实业务；决策=不部署 abstention
- 图/表：F7 + 归因表
- speaker notes 要点：E_business ⊂ E_GSM8K，不是第二个 test；K12 对 A6 不是 held-out；这三条是面试最容易被追问的边界。

### S14 · 1.7B scale check

- 章节：03 证据
- 标题：1.7B scale check：只有方向性 +1.4pp
- 一句话结论：1.7B DAPO 52.4% > GRPO 51.0% > SFT 49.8%，但 100 步/单 seed/E_math500 only，不能证明容量假设。
- 内容要素：
  - 图 F8（左）：三臂柱状 + 格式率标注（49.8/76.0、51.0/80.6、52.4/83.4）；参考虚线 0.6B DAPO E_math500 34.8%（单 seed s42）
  - 右侧边界框（必写）：100 步 / group_size 4 / 单 seed 42 / E_math500 only / 非显著性检验 / 非 7B 外推
  - 归因表（compact）：假设=0.6B null 由容量限制；变量=1.7B + 100 步；对照=1.7B GRPO/SFT；数据=E_math500 500；判定=方向性支持容量假设；结果=+1.4pp（DAPO−GRPO）、+2.6pp（DAPO−SFT）；直接原因=方向一致但无 CI；竞争解释=步数不足/单 seed/单 benchmark/起点不同；证据强度=弱；不能说明=容量是原因 / 7B；决策=不据此改结论
- 图/表：F8 + 边界框 + 归因表
- speaker notes 要点：0.6B DAPO 在 E_math500 的 34.8% 低于 1.7B DAPO 52.4%；方向性支持容量假设，但 100 步/单 seed 不能证明；只有 1.7B 250 步 × 2 seed × full E 才能进一步判断。

### S15 · PPO 失败归因

- 章节：03 证据
- 标题：PPO 失败归因：implementation invalid + protocol deviation
- 一句话结论：s42 退化到 reward=0 / EOS=0 / trunc=1.0 且未按 stop rule 早停；s43 step 312 挂死；记录为 invalid，不写“PPO 方法失败”。
- 内容要素：
  - 图 F9：四联时间序列（500 步）：reward；EOS/trunc 率；avg_len；KL（log）；竖线标 step 64（KL 首次 >0.2）、step 159/168（reward 连续 10 步 0 的窗口）
  - 右侧/底部事实：KL 首次 >0.2 step64=0.229，峰值 step90=3.139；末步 reward 0、EOS 0、trunc 1.0、len 512（截断上限）、KL 0.730；s43 step312 挂死
  - 归因表（compact）：假设=PPO 可作为 on-policy 对照；变量=PPO recipe；对照=GRPO/DAPO；数据=500 步训练日志 + D1 gate；判定=EOS>0、trunc 低、KL 受控；结果=退化 + 早停失效 + 挂死；直接原因=日志（reward/EOS/trunc/KL/length）；竞争解释=实现 bug vs 超参；证据强度=强（对 invalid 判定）；不能说明=PPO 方法本身优劣（不写方法失败）；决策=PPO 不进方法结论，重跑需先修实现/加 stop hook
- 图/表：F9 + 归因表
- speaker notes 要点：gate 时 PPO 还正常（18.0%），full 才退化，说明 gate 只看链路稳定；这是记录失败而不是掩盖失败；不能说“PPO 不行”。

### S16 · 工程交付：verifier 卡死修复

- 章节：03 证据
- 标题：工程交付：verifier 病态样本卡死 → subprocess 硬超时
- 一句话结论：204 条 held-out 评测从 96/204 卡死到 204/204 跑完；修复的是评测基础设施，不是模型效果。
- 内容要素：
  - 左：进度/流程图形（形状）：原实现 96/204 后无输出、GPU/CPU 0%、日志 mtime >1h → faulthandler 定位 sympy gcd_terms → batch 96–103 第 99 条 deepmath-01-015257、排除后又发现 deepmath-01-018791 → 逐条 verify 放独立子进程 + 超时 kill → verify_timeout=True
  - 右：修复后 204 条结果表（SFT 18.63/0、GRPO42 21.57/0、GRPO43 22.06/0、DAPO42 22.06/1、DAPO43 26.47/0）
  - 归因表（compact 6 字段）：现象/定位/修复/结果/边界/意义
  - 边界条：修复 ≠ 提升模型；timeout 按错误计入；生产化应放独立服务/队列
- 图/表：流程图 + 结果表
- speaker notes 要点：这是项目最强工程交付之一；定位到具体样本 + 缺硬超时；SIGALRM/--verify-timeout 无法打断 sympy 是根因。

### S17 · 归因总表与边界

- 章节：04 归因与边界
- 标题：归因总表：一个 bounded null，五个非互斥解释
- 一句话结论：所有证据只支持“分布内适配、E 无可检测迁移、DAPO 不稳定优于 GRPO”，不支持“容量是唯一原因”。
- 内容要素：
  - 总表（实验 | 关键数字 | 判定 | 证据强度 | 不能说明）
    | E primary | DAPO 40.84 / GRPO 40.62；−0.22pp | 未观察到显著差异 | 强（大效应）/弱（小效应） | 小效应、7B |
    | held-out 204 | 24.26 / 21.81 / 18.63 | 分布内描述性提升 | 中 | 泛化 / 上线 |
    | 迁移 | +5.63 → +1.28（CI 跨 0） | 无 E 迁移 | 中 | 原因分离 |
    | pass@k 250 | pass@8 59.2 vs 60.0 | 无采样优势 | 中 | 完整 E |
    | abstention | coverage 52.0；wrong-accept 8.5 | 风险—覆盖更差 | 弱—中 | 真实业务 |
    | 1.7B | 52.4 / 51.0 / 49.8 | 方向性 +1.4pp | 弱 | 容量 / 7B |
    | PPO | reward 0 / EOS 0 / trunc 1.0 | implementation invalid | 强 | PPO 方法结论 |
  - 五个解释 chips（非互斥）：效应 < MDE / 250 步预算 / B_band→E 迁移 / 0.6B 容量 / DAPO 机制 no-op
  - “不能写”清单：DAPO 显著优于 GRPO；RL 无效；容量是唯一原因；held-out 提升等于 E 提升；1.7B 100 步证明容量
- 图/表：归因总表 + chips
- speaker notes 要点：这是全项目的“诚实性”页；null 不甩锅容量，也不说 RL 无效；证据强度分级要能解释给面试官。

### S18 · 决策与下一步

- 章节：05 决策
- 标题：决策：不上线 DAPO，保留 SFT/GRPO 基线
- 一句话结论：本轮 RL 没给出可上线的正结果；交付价值是避免一次无效上线 + 可复现评测包 + 负结果归因。
- 内容要素：
  - 四个决策条：DAPO 不进部署候选；保留 SFT/GRPO 基线；不基于本轮结果替换线上模型；不在 K12 部署 abstention
  - 如果业务继续：三步路线（① 用真实业务分布做分布匹配评估；② 1.7B 250 步 × 2 seed × full E（约 30–50 GPU h）；③ 只有 1.7B 稳定正向再考虑 7B）
  - 不接受的方案：直接上 7B 碰运气 / 用 held-out 提升替代 E / 用 gate 的 +2pp 写 full 结论
  - 个人贡献条：预注册 / 数据切分 / gate+full / E once / MDE 与 CI / verifier 修复 / 远端恢复 / 最终报告
  - 收尾一句：**这是一个负结果项目，但它把“为什么 null、哪里有效、哪里不能上线”讲清楚了。**
- 图/表：决策四宫格 + 路线表
- speaker notes 要点：主动说“不上线”是工程判断不是失败；强调可复现包和失败隔离；结尾把“负结果可解释”作为能力证明。

## 3. 归因表字段与写法约定

```text
字段（11）：出发点/假设、自变量、对照、数据/评测、判定标准、结果、直接原因、
          竞争解释、证据强度、不能说明什么、决策含义
证据强度：强 / 中 / 弱（写清“强在哪、弱在哪”，例如“强：对 >1.5pp 大效应的否定；弱：小效应”）
结果：只写 FINAL_RESULTS_SUMMARY 里的数字 + n + CI；没有 CI 的写“描述性，无 CI”
不能说明什么：必须写，且与决策含义不重复
```

## 4. 数字口径（唯一来源）

| 数字 | 来源 |
|---|---|
| E macro 七臂 | FINAL_RESULTS_SUMMARY §1 / FULL_RESULTS_TABLE §2 |
| 主比较 CI | FULL_RESULTS_TABLE §3（per-seed 端点）+ FINAL_RESULTS_SUMMARY §1（2seed） |
| held-out 204 | FINAL_RESULTS_SUMMARY §2 / band_holdout_*.json（pass@1 字段） |
| pass@k | passk_e_math500_*.json + FINAL_RESULTS_SUMMARY §3（2seed 均值） |
| abstention | FINAL_RESULTS_SUMMARY §4 / *_k12.json（eval 段） |
| 1.7B | FINAL_RESULTS_SUMMARY §5 / sft17_E_math500.json、grpo_E_math500.json、dapo_E_math500.json |
| PPO | ppo_s42_train_log_final.jsonl（500 步）+ FULL_LAUNCH §PPO |
| verifier | VERIFIER_SUBPROCESS_FIX.md + band_holdout_*.json（verify_timeouts） |
| gate | FULL_RESULTS_AND_DATASETS_20261206 §3 |
| 数据行数 | DATA_SPLIT_USAGE.md |

## 5. 验收清单（自检）

```text
[x] 16–18 页，16:9（13.333 × 7.5 in）→ 18 页 / 13.333×7.500
[x] 每页有标题 + 一句话结论
[x] 每页有 speaker notes（≥80 字）→ 实际 204–409 字符
[x] ≥5 张图/表支撑关键结论（实际 9 张 PNG 图 + 15 张原生表）
[x] 必含：E primary null / held-out 204 / pass@k 250 / abstention / 1.7B / PPO 归因 / 不上线 DAPO
[x] 不写 DAPO 显著；不写 RL 无效；不把 held-out 当 E；1.7B 标 100 步/单 seed/E_math500 only
[x] 旧 PPT 未覆盖（sha256 前后一致）
[x] python-pptx 重新打开：页数 / 标题 / notes 长度 / 图表计数
[x] 真实渲染检查（PowerPoint COM 导出 18 页 PNG 逐页目检）→ 见 PPT_V2_RENDER_CHECK.md
```


## 附录（不计入 18 页主线）

- A1 `S19`：完整 E primary 11 字段归因表
- A2 `S20`：DAPO LOO 单 seed 诊断表
- 构建：`scripts/polish_ppt_v2.py` 在 v2 基础上加字号下限/notes/附录
