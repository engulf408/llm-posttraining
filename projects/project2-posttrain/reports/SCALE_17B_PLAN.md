# 1.7B minimal RL scale check（补充实验）

> 目的：用最小成本判断 0.6B 的 null 是否可能由容量/规模限制解释。  
> 这不是新的 primary，不改变 E 主结论；只是 bounded diagnostic。

## 设计

| 项 | 值 |
|---|---|
| SFT 起点 | D1 Qwen3-1.7B LoRA r16 seed44 |
| RL 数据 | `D-RL-TRAIN-BBAND` 481 |
| 方法 | GRPO / DAPO |
| seed | 42 |
| steps | 100 |
| group_size | 4 |
| lr | 5e-6 |
| KL | GRPO 0.02；DAPO 0 |
| Eval | `D-EVAL-TEST-EMATH500` 500 |
| 参考 | 1.7B SFT seed44 |

## 为什么这样最小

```text
不跑 full E
不跑 2 seed
不跑 250 步
只跑 2 arms × 100 步
只评 E_math500 500 题
```

预计：

```text
训练：约 2–4h
评测：约 1–1.5h
合计：约 3–5.5h
```

## 能回答什么

```text
1.7B DAPO/GRPO 是否比 1.7B SFT 有更大提升？
1.7B 的 DAPO−GRPO 是否与 0.6B 的 -0.22pp 不同？
如果 1.7B 明显正向 -> 容量/规模假设得到支持
如果 1.7B 也 null -> 更像 recipe/奖励/预算问题
```

## 不能回答什么

```text
不能替代 7B full
不能证明“容量是唯一原因”
不能写 1.7B 显著优于 0.6B
不能改 E primary
```

## 结果解读边界

```text
1.7B 100 步只是方向性 scale check
单 seed、单 benchmark、group_size 4
不满足显著性推断
```
