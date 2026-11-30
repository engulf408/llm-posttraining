# 项目 1 实验报告（模板，跑完实验后填写）

> 标题建议：**Qwen3-0.6B-Base 上 PEFT 家族 SFT 消融：LoRA / DoRA / AdaLoRA / QLoRA vs 全参**
> 填写原则：每个数字都来自 `results/` 下的实际文件；差异小于方差时写"未观察到显著差异（n=?, SE≈?）"。

## 1. 问题与动机

- 背景：后训练 SFT 阶段，单卡算力约束下 PEFT 方案的选型缺少公开的、可复现的对比。
- 要回答的问题：
  1. PEFT 相对全参的效果差距多大？
  2. rank 的边际收益与饱和点在哪里？
  3. 适配位置（attention vs MLP）对数学推理任务的影响？
  4. DoRA / AdaLoRA / QLoRA 的性价比如何？
  5. 遗忘程度与部署开销（merge 前后）如何？

## 2. 实验设置

| 项 | 值 |
|---|---|
| 底座 | Qwen3-0.6B-Base（28 层，16Q:8KV，tie embedding，32K 上下文） |
| 数据 | GSM8K train 7273 / dev 200 / test 1319 |
| 训练 | max_len 768，有效 batch 32，epochs 2，bf16，cosine + 3% warmup，seed 42 |
| 公平性 | 每种方法单独扫 lr（500 条数据），用 dev 选择，不碰 test |
| 硬件 | RTX 5070 12G（本地）/ RTX 4090 24G（租卡） |
| 评测 | greedy，答案抽取 + 数值比较；通用语料 ppl 作为遗忘指标 |

## 3. 假设与判定

| 编号 | 假设 | 实测结果 | 是否成立 |
|---|---|---|---|
| H1 | 全参最好，LoRA rank 足够时接近全参 | | |
| H2 | rank 8→16 提升明显，16→64 递减 | | |
| H3 | MLP 适配对数学推理更关键，仅 q,v 会掉点 | | |
| H4 | DoRA 同 rank 略好但更慢；QLoRA 在 0.6B 上折损明显 | | |
| H5 | LoRA 遗忘最少，全参遗忘最多；merge 后推理无额外开销 | | |

## 4. 主结果

| 配置 | 可训练参数 | 占比 | GSM8K | 格式错误率 | 平均长度 | 通用 ppl | 显存峰值 | 训练时长 | tokens/s |
|---|---|---|---|---|---|---|---|---|---|
| A0 基座 | 0 | — | | | | | — | — | — |
| A1 LoRA r16 all | | | | | | | | | |
| A2 LoRA r64 all | | | | | | | | | |
| A3 DoRA r16 | | | | | | | | | |
| A4 AdaLoRA | | | | | | | | | |
| A5 QLoRA r16 | | | | | | | | | |
| A6 全参 | | | | | | | | | |
| B1 qv | | | | | | | | | |
| B2 attn | | | | | | | | | |
| B3 MLP | | | | | | | | | |

（第二 seed 的方差：）

## 5. 分析

### 5.1 效果 vs 代价（Pareto）

- 横轴：显存峰值 / 训练时长；纵轴：GSM8K。
- 结论：

### 5.2 rank 饱和点

- 曲线数据：
- 结论：

### 5.3 适配位置

- B1/B2/B3 对比：
- 解释（结合 SwiGLU 结构：`down(silu(gate(x)) * up(x))`）：

### 5.4 DoRA / AdaLoRA / QLoRA

- DoRA 与 LoRA 同 rank 对比：
- AdaLoRA 动态 rank 的实际行为：
- QLoRA 的显存收益与精度折损：

### 5.5 遗忘与部署

- ppl 变化：
- merge 前后推理 tokens/s：

## 6. 失败案例（必写）

| 现象 | 可能原因 | 如何验证 | 结论 |
|---|---|---|---|
| | | | |

## 7. 结论与推荐配置

1. 12G 单卡推荐：
2. rank 建议：
3. 适配位置建议：
4. 一句话总结：

## 8. 局限

- 单一底座（0.6B）、单一任务（GSM8K）、2 epoch；
- 结论是否可迁移到更大模型/更多数据，未验证。

## 9. 复现命令

```bash
python data/prepare_gsm8k.py
python src/train_sft.py --config configs/a1_lora_r16_all.yaml
python src/eval_gsm8k.py --model D:/models/Qwen3-0.6B-Base --adapter outputs/a1_lora_r16_all --tag a1
```

## 10. 总结 bullet（定稿）

- 
- 
- 
