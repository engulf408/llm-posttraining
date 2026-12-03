# SFT 多 seed 结果（project2_seeds3）

> 数据：`results/project2_seeds3/*.json`、`results/project1_seeds3/a6_full_seed*.json`  
> 当前实际落盘：**seed43 / seed44 两个 seed**；`project2_seeds3` 中没有 seed42 的 P5/C/A6 结果。  
> 因此严格说是 **2 seed 图**，不是 3 seed 图。  
> D1 是 Qwen3-1.7B，不能与 0.6B 的 A2/A3 直接比较。

## 1. P5 四 benchmark

![P5 pass@1 by benchmark](figures/sft_3seed/01_p5_pass1_by_benchmark.png)

| 配置 | GSM8K | MATH-500 | GSM-Symbolic | LiveMathBench | 宏平均 |
|---|---:|---:|---:|---:|---:|
| A2 0.6B LoRA r64 | 61.18% | 32.10% | 57.50% | 6.50% | **39.32%** |
| A3 0.6B DoRA r16 | 60.58% | 32.60% | 55.30% | 7.75% | **39.06%** |
| D1 1.7B LoRA r16 | 77.41% | 49.00% | 75.60% | 10.50% | **53.13%** |

读数：

- **A2 vs A3 基本打平**：宏平均 39.32% vs 39.06%，差 0.26pp；
- A2 在 GSM8K +0.6pp、GSM-Symbolic +2.2pp 更好；
- A3 在 MATH-500 +0.5pp、LiveMathBench +1.25pp 更好，但 LiveMathBench 只有 200 题、方差大；
- D1 1.7B 明显更高，但它是 Tier-2 模型，不等同于 PEFT 方法收益。

![P5 macro](figures/sft_3seed/02_p5_macro_pass1.png)

## 2. C dev（DeepMath held-out）

![C dev](figures/sft_3seed/03_c_dev_pass1.png)

| 配置 | seed43 | seed44 | 均值 |
|---|---:|---:|---:|
| A1 LoRA r16 | 12.0% | 13.0% | 12.50% |
| A2 LoRA r64 | 10.0% | 9.67% | 9.84% |
| A3 DoRA r16 | 8.33% | 10.0% | 9.17% |
| A4 QLoRA r16 | 9.67% | 9.33% | 9.50% |
| A6 GSM8K | 7.33% | 11.33% | 9.33% |
| A6′ OT3 | 9.33% | 10.67% | 10.00% |
| D1 1.7B | 13.33% | 缺失 | 13.33% |

注意：

- C dev 只有 300 题，且整体 pass@1 只有 7–13%、format rate 约 47–69%，**不适合单独下强结论**；
- 缺 `d1_qwen17b_lora_r16_seed44_C`，所以 C 是 13/14；
- A1 在 C 上反而最高，说明 C 的难度/格式与 P5 主表差异很大，不能用 C 单独选主模型。

## 3. A6 数据源对照

![A6](figures/sft_3seed/04_a6_control.png)

| seed | GSM8K accuracy | F PPL |
|---|---:|---:|
| 43 | 53.68% | 20.25 |
| 44 | 52.92% | 20.25 |

A6 是“GSM8K 自然 token”数据源对照，不是 PEFT 主实验；不能把它和 A2 LoRA 直接当成同一训练协议比较。

## 4. 选择结论

- **0.6B 进入 RL 的 SFT 起点选 A2**：
  - 与 A3 宏平均基本持平；
  - A2 GSM-Symbolic 更稳；
  - A2 评测更快（GSM8K 约 61min vs A3 约 108min）；
  - DoRA 没有带来稳定收益，反而更慢。
- **D1 1.7B**：只作为 Tier-2/边界，不与 A2/A3 混在主表。
- **A2 vs A3 的差异小于 2 seed 可分辨范围**，报告应写“未观察到稳定差异”，不写“A2 显著优于 A3”。

## 5. 风险与限制

1. 当前只有 seed43/44，**不是严格 3 seed**；
2. 2 seed 不能做 seed-level 强统计，只能看均值和范围；
3. C 缺 D1 seed44；C 题少、格式低，不能单独决策；
4. LiveMathBench 只有 200 题，百分比波动大；
5. A6 是数据源对照，训练协议与 PEFT 主实验不同；
6. 所有结果来自 SFT 评测，不是 RL gate/full 结果。
