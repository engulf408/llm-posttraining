# PPT v2 图表计划（图号 / 结论 / 数据源 / 图型 / 标注）

> 原则：先定“这张图要证明什么”，再选图型；每张图必须写“这张图说明 / 这张图不能说明”。
> 配色全局统一：SFT = 灰 `#94A3B8`；GRPO = 蓝 `#1D4ED8`；DAPO = 青 `#0D9488`；PPO/风险 = 红 `#B91C1C`；强调/警示 = 琥珀 `#B45309`；正文墨色 `#0F172A`。
> 图由 Pillow 以 2× 尺寸渲染后 LANCZOS 缩小插入（无 matplotlib 依赖，中文用微软雅黑），插入后不缩放变形。

## 0. 图表清单与落页

| 图号 | 落页 | 图型 | 关键结论 |
|---|---|---|---|
| F1 | S8 左 | 横向柱状（轴起点 38） | E macro 排序窄带 39.6–40.9%，DAPO 最高但只高 GRPO 0.22pp |
| F2 | S8 右 | forest（差值 + 95% CI + MDE 带） | 两条 DAPO−GRPO per-seed CI 都跨 0；vs SFT +1.28pp 也未过 MDE |
| F3 | S6 左 | 分组柱（4 benchmark + macro） | A2 vs A3 宏平均 39.32 vs 39.06，差 0.26pp，未观察到稳定差异 |
| F4 | S10 左 | dumbbell（per-seed 点 + 2seed 均值） | held-out：18.63 / 21.81 / 24.26，DAPO vs SFT +5.63pp |
| F5 | S11 左 | 分组柱（分布内 vs 分布外）+ CI | 同组对比在 held-out +5.63/+3.18pp，在 E 只剩 +1.28/+1.01pp 且不显著 |
| F6 | S12 左 | 折线（pass@1/4/8，含 per-seed 淡线） | DAPO pass@8 59.2% < GRPO 60.0%，无采样覆盖优势 |
| F7 | S13 左 | 双面板柱（coverage 堆叠 + wrong-accept + CI） | GRPO coverage 55.4% 最高；DAPO wrong-accept 8.5% 最差 |
| F8 | S14 左 | 柱状 + 参考线 | 1.7B 52.4/51.0/49.8，方向性 +1.4pp；0.6B DAPO 34.8% 低于 1.7B |
| F9 | S15 上 | 四联时间序列（500 步） | PPO s42：KL 爆、reward→0、EOS→0、len→512、trunc→1.0 |
| F10 | S16 左 | 形状流程 + 96/204→204/204 条 | verifier 病态 LaTeX 卡死被 subprocess 硬超时修复 |
| T1 | S4 左 | 数据表 | 题级互斥 + E once |
| T2 | S5 | 证据地图表 | 只有 E primary 决定方法结论 |
| T3 | S7 | 方法表 + gate 表 | 同分布同预算；gate 只验证链路 |
| T4 | S9 | 全宽归因表（11 字段） | E primary 的 bounded null |
| T5 | S17 | 归因总表 | 一个 null + 五个非互斥解释 |

## 1. 逐图规格

### F1 · E 四 benchmark macro pass@1（七臂）

- 数据源：`reports/final/FINAL_RESULTS_SUMMARY_20261207.md` §1；`FULL_RESULTS_TABLE_20261206.md` §2
- 数据：SFT 39.65（1 seed）、BC 39.69（1 seed）、DPO 40.26（2 seed）、GRPO 40.62（2 seed）、KL0 40.63（1 seed，仅 s42）、DS control 40.69（1 seed，仅 s42）、DAPO 40.84（2 seed）
- 图型：横向柱；x 轴 38–41.5，起点截断必须在轴旁注明“轴起点 38，差异被放大”
- 标注：每柱数值标签（40.84%）；DAPO/GRPO/SFT 加粗；控制臂名称后加 `(1 seed)`；标题“E macro pass@1（%）”
- 这张图说明：七个 arm 全部落在 39.6–40.9% 的窄带，DAPO 仅比 GRPO 高 0.22pp
- 这张图不能说明：显著性、因果；单 seed 控制臂不能直接与 2 seed 方法比较

### F2 · 主比较差值 + 95% CI（forest）

- 数据源：`FULL_RESULTS_TABLE_20261206.md` §3；`FINAL_RESULTS_SUMMARY_20261207.md` §1
- 数据：
  - DAPO − GRPO, s42：−0.269pp [−1.844, +1.327]
  - DAPO − GRPO, s43：−0.174pp [−1.852, +1.418]
  - DAPO − SFT, s42：+1.278pp [−0.319, +2.881]
  - GRPO − SFT, s42：+1.009pp [−0.603, +2.650]
  - 2 seed 均值 DAPO − GRPO = −0.222pp（CI 端点未在汇总中给出 → 只画点，不画 whisker，文字注明“两 seed CI 均跨 0”）
- 图型：forest；0 线 + ±MDE 1.5pp 浅色带
- 标注：每行右侧标 `不显著`；2seed 行标 `CI 端点未汇总`；标题“差值（pp），95% CI”
- 这张图说明：四条可计算 CI 全部跨 0；最大方向性 +1.28pp 也未过 MDE 1.5pp
- 这张图不能说明：不能排除 <1.5pp 的小效应；2seed 均值没有可画区间不代表没有不确定性

### F3 · SFT 选型：A2 vs A3（P5，2 seed 43/44）

- 数据源：`reports/evidence/SFT_3SEED_RESULTS.md` §1；`FULL_RESULTS_AND_DATASETS_20261206.md` §2
- 数据：
  - A2 LoRA r64：GSM8K 61.18、MATH-500 32.10、GSM-Symbolic 57.50、LiveMathBench 6.50、macro 39.32
  - A3 DoRA r16：60.58、32.60、55.30、7.75、macro 39.06
- 图型：分组柱（5 组：4 benchmark + macro）；LiveMathBench 只有 200 题需在 x 轴标签加 `(200)`
- 标注：macro 组差值 +0.26pp；GSM-Symbolic +2.2pp / GSM8K +0.6pp 标给 A2；标题“P5 四 benchmark pass@1（%，2 seed: 43/44）”
- 这张图说明：A2/A3 在 4 个 benchmark 上互有胜负，宏平均只差 0.26pp
- 这张图不能说明：A2 显著更好；P5 不是 E（E 的 SFT A2 macro 是 39.65%）；不能代替容量比较

### F4 · B_band held-out 204 条（dumbbell）

- 数据源：`FINAL_RESULTS_SUMMARY_20261207.md` §2；`reviews/evidence/final_results_20261207/band_holdout_*.json`
- 数据：SFT 18.63%（38/204）；GRPO s42 21.57%（44）、s43 22.06%（45）、均值 21.81%；DAPO s42 22.06%（45，1 timeout 计入）、s43 26.47%（54）、均值 24.26%
- 图型：dumbbell（三行）；每行 per-seed 圆点 + 2seed 均值菱形；x 轴 16–29%
- 标注：+3.18pp（GRPO vs SFT）、+5.63pp（DAPO vs SFT）、+2.45pp（DAPO vs GRPO）；n=204；`描述性，无 CI`
- 这张图说明：同分布 held-out 上 RL 两臂都高于 SFT，DAPO 最高
- 这张图不能说明：E/线上泛化；DAPO 稳定优于 GRPO（s42≈s43 跨度 4.4pp）

### F5 · 迁移归因：分布内 vs 分布外差值

- 数据源：`TRANSFER_ANALYSIS_20261207.md` §1；`FINAL_RESULTS_SUMMARY_20261207.md` §1–2
- 数据：
  - held-out（描述性）：GRPO−SFT +3.18pp；DAPO−SFT +5.63pp；DAPO−GRPO +2.45pp
  - E（paired macro）：GRPO−SFT +1.009pp [−0.603,+2.650]；DAPO−SFT +1.278pp [−0.319,+2.881]；DAPO−GRPO 2seed −0.222pp（CI 跨 0，端点未汇总）
- 图型：分组柱，两组（held-out / E）× 三组对比；E 组加 whisker（有端点的两组）与“不显著”标签
- 标注：柱顶数值；E 组右上角 `CI 跨 0`；图底注 `held-out：单 benchmark、204 条、无 CI`
- 这张图说明：同一组对照的效应从分布内的 +3~+5.6pp 缩到 E 的 +1pp 左右且不显著
- 这张图不能说明：迁移损失的原因（预算/分布/容量/机制不可分离）

### F6 · pass@k（E_math500 前 250 条）

- 数据源：`FINAL_RESULTS_SUMMARY_20261207.md` §3；`passk_e_math500_*.json`
- 数据（2seed 均值）：SFT 28.25/49.50/58.00；GRPO 30.30/50.95/60.00；DAPO 29.53/50.55/59.20
- per-seed 淡线：GRPO s42 30.1/49.77/59.2、s43 30.5/52.13/60.8；DAPO s42 30.7/51.78/60.0、s43 28.35/49.31/58.4
- 图型：折线，x=1/4/8（等距分类轴），y=25–63%
- 标注：pass@8 端点标 58.0 / 60.0 / 59.2；`DAPO − GRPO = −0.8pp`；标题“pass@k（%，n=250，8 采样）”
- 这张图说明：三臂差距在 1–2pp 内，DAPO 在 pass@8 上低于 GRPO
- 这张图不能说明：完整 E（只有 250/500 条）、推理能力上限、显著性

### F7 · abstention：覆盖率与 wrong-accept

- 数据源：`FINAL_RESULTS_SUMMARY_20261207.md` §4；`*_k12.json` 的 `eval` 段（n=500，τ=0.625，目标风险 5%）
- 数据：
  - coverage（接受 / 转人工）：SFT 50.0/50.0；GRPO 55.4/44.6；DAPO 52.0/48.0
  - wrong-accept：SFT 6.4%（CI 3.6–9.6）、GRPO 6.5%（3.6–9.4）、DAPO 8.5%（5.4–11.9）；5% 目标线
- 图型：双面板（左堆叠柱、右柱 + 误差棒）
- 标注：覆盖率数值；wrong-accept 数值与 CI；`校准目标 5%` 虚线；图注 `E_business ⊂ E_GSM8K，不是第二个 test`
- 这张图说明：GRPO 覆盖最高；DAPO 的 wrong-accept 最高（8.5%），风险—覆盖最差
- 这张图不能说明：真实业务表现；K12 对 A6 是 held-out；阈值在业务分布上同样可行

### F8 · 1.7B scale check

- 数据源：`FINAL_RESULTS_SUMMARY_20261207.md` §5；`sft17_E_math500.json` 49.8/76.0、`grpo_E_math500.json` 51.0/80.6、`dapo_E_math500.json` 52.4/83.4；0.6B DAPO E_math500 34.8% 来自 `FULL_RESULTS_TABLE_20261206.md` §1（E_math500 子集 pass@1）
- 图型：柱状（SFT 灰 / GRPO 蓝 / DAPO 青）+ 参考虚线
- 标注：柱顶 pass@1 与 format；虚线 `0.6B DAPO 34.8（E_math500，s42）`；图注说明；右下边界框 `100 步 / group_size 4 / 单 seed 42 / E_math500 only（n=500）`
- 这张图说明：1.7B 上 DAPO 方向性高于 GRPO/SFT（+1.4 / +2.6pp）
- 这张图不能说明：容量假设成立；7B 外推；显著性（单 seed，无 CI）

### F9 · PPO s42 四联时间序列（500 步）

- 数据源：`reviews/evidence/full_monitoring/20261204_0625/ppo_s42_train_log_final.jsonl`（500 行）；早期触发点见旧 launch 记录（已归档）
- 四个 panel（共享 x=1..500）：
  1. reward（0–1）：step1 0.50 → step90 0 → 末步 0
  2. EOS / trunc 率（0–1）：EOS 0.75 → 0；trunc 0.25 → 1.0
  3. avg_len：431.75 → 512（截断上限）
  4. KL（log 1e-4–10）：step64 首次 >0.2（0.229）；step90 峰值 3.139；末步 0.730
- 标注：竖线 step64（KL 首个越线）、step159/168（reward 连续 10 步 = 0 的窗口）、step161/170（EOS 连续 10 步 = 0 的窗口）；底部注 `s42：未按 stop rule 早停，继续到 500 步（protocol deviation）`
- 这张图说明：策略在 500 步内单调退化（KL 爆 → reward 0 → EOS 0 → 长度打满 → trunc 1.0）
- 这张图不能说明：PPO 方法本身不好；s43 挂死与 s42 退化是否同因（未审计）

### F10 · verifier 卡死修复（工程交付）

- 数据源：`VERIFIER_SUBPROCESS_FIX.md`；`band_holdout_*.json`（n=204、verify_timeouts）
- 形态：形状绘制的三步流程（现象 → 定位 → 修复），右侧 204 条结果表；进度条 `96/204 卡死 → 204/204 完成`
- 标注：卡死样本 `deepmath-01-015257`、`deepmath-01-018791`；栈位置 `sympy/core/exprtools.py gcd_terms`；修复 `src/verify_one.py` + `--verify-subprocess`；超时 5s → `verify_timeout=True`
- 这张图说明：病态 LaTeX 让 sympy 无硬超时，子进程隔离后 204 条可跑完
- 这张图不能说明：模型提升；timeout 样本已被正确判分（只保证不卡死，仍按错误计入）

## 2. 图表一致的“不能说明”约束（写图注时强制）

```text
E / held-out / pass@k / abstention / 1.7B / LOO / gate 的结果，一律不写成“显著提升”
held-out 提升 → 只能写“分布内描述性提升”，不能写“泛化/上线”
pass@k → secondary，不能写“采样能力更强”
abstention → 业务代理，不能写“业务可行”
1.7B → 方向性，不能写“容量证明”
PPO → implementation invalid，不能写“PPO 方法失败”
```

## 3. 制图技术约定

```text
渲染：Pillow，250 dpi 直接按落位尺寸绘制（F9 为 220 dpi），无 matplotlib 依赖
字体：C:\Windows\Fonts\msyh.ttc（regular）/ msyhbd.ttc（bold），避免中文缺字
配色：见第 0 节；同一方法在所有图中同色
坐标：截断轴必须显式标注；误差棒只画有真实端点的 CI；没有 CI 的写“描述性”
文字：图内不写结论句（结论放幻灯片标题/一句话结论），图内只放数值与必要标注
产物：reports/interview/ppt_v2/figures/F1..F9*.png；F10 为 pptx 原生形状 + 表格（不落 PNG）
校验：脚本内断言“数字与 FINAL_RESULTS_SUMMARY 一致”；PPT 用 PowerPoint COM
      导出 18 页 PNG 做真实渲染目检，记录见 PPT_V2_RENDER_CHECK.md
```
