# GRPO / DPO / PPO 方法对比（Obsidian 表格版）

> 直接复制本文件到 Obsidian `.md` 即可。Obsidian 原生支持 Markdown 表格。

## 1. 方法差异总表

| 维度 | DPO | PPO | GRPO |
|---|---|---|---|
| 训练方式 | 离线 | 在线 | 在线 |
| 数据 | 偏好对（chosen / rejected） | prompts + reward | prompts + reward |
| 是否需要 rollout | 否 | 是 | 是 |
| reward model | 不需要 | 规则 reward | 规则 reward |
| reference | 是 | 是 | 是 |
| value head | 不需要 | 需要 | 不需要 |
| advantage | 隐式 reward 差 | GAE | group 标准化 |
| ratio / clip | 无 | 有 | 有 |
| 主要 loss | pairwise NLL | policy + value + entropy + KL | clipped policy + KL |
| 采样数 | 无 | G=4 | G=8 |
| 计算成本 | 低 | 高 | 中高 |
| 典型问题 | 掉点、长度偏差 | value 不稳、坍缩 | zero-var、采样浪费 |
| 项目代码 | `src/dpo_loss.py` | `src/ppo.py` | `src/grpo.py` |

## 2. Loss 结构对比

| 方法 | Loss 组成 | 是否需要 old logprob | 是否需要 value | 是否需要 KL |
|---|---|---|---|---|
| DPO | 负 log sigmoid（隐式 reward 差） | 否 | 否 | 隐含在 reference 比值中 |
| PPO | clipped policy + value + entropy + KL | 是 | 是 | 是 |
| GRPO | clipped policy + KL | 是 | 否 | 是 |
| DAPO | clipped policy + KL（KL 可设 0） | 是 | 否 | 可选 |

## 3. 一句话对比

| 方法 | 一句话 |
|---|---|
| DPO | 离线 pairwise 偏好优化，不需要 rollout 和 value head |
| PPO | 在线 actor-critic，用 value / GAE 做 baseline，loss 包含 policy、value、entropy、KL |
| GRPO | 在线 critic-free，用 group mean/std 代替 value，loss 是 clipped policy + KL |
| DAPO | GRPO 的改进版：dynamic sampling、clip-higher、token-level、overlong、KL=0 |

## 4. 项目中的关键区别

| 项目 | DPO | PPO | GRPO |
|---|---|---|---|
| 起点 | A2 SFT adapter | A2 SFT adapter | A2 SFT adapter |
| 数据 | DPO pairs | B prompts | B_band prompts |
| reward | 偏好对 | 规则 verifier | 规则 verifier |
| 参考模型 | 冻结 SFT | 冻结 SFT | 冻结 SFT |
| 训练信号 | chosen 比 rejected 好 | reward + GAE | reward + group advantage |
| 主要风险 | pair acc 上升但 benchmark 掉 | value 不稳 / KL / 坍缩 | zero-var / 难度分布 |
| 项目配置 | beta=0.3, lr=5e-6, replay 0.3 | G=4, ref/KL, eval rollout | G=8, B_band, KL |

## 5. 选择建议

| 场景 | 建议 |
|---|---|
| 有高质量偏好对、算力有限 | 先做 DPO |
| 需要标准 RLHF 对照、有 value head | PPO |
| 数学/规则 reward、希望去掉 critic | GRPO |
| 想做 DAPO 机制消融 | GRPO + DAPO full / LOO |
| 业务弃答评估 | SFT / GRPO / DAPO + abstention |
