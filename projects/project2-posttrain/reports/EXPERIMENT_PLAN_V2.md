# 项目 2.0 v2 实验方案（待团队评审）

> 状态：待 auditor / auditor2 评审  
> 日期：2026-12-02  
> 目标：在保留 SFT/BC/DPO/PPO/GRPO 对照的基础上，引入 DAPO-style GRPO 与风险感知弃答，使项目同时具备**业务场景**和**论文方法适配/消融**。

## 1. 业务定位

**场景（public-data proxy）**：K12 数学作业辅导 / 自动批改助手。

```text
学生提交题目
  -> 模型生成分步解答 + 最终答案
  -> verifier / self-consistency 给出置信度
  -> 高置信：自动接受
  -> 低置信：弃答，转人工复核
```

明确说明：当前没有真实业务用户数据；E 组为公开数学 benchmark 代理，结论不外推到真实课堂。

### 业务指标

- auto-resolution rate / coverage；
- selective accuracy；
- wrong-accept rate（业务风险）；
- human review rate；
- latency / generated tokens；
- risk–coverage curve。

## 2. 方法矩阵

所有方法使用同一 SFT 起点（A2 adapter）、同一 B prompt 池、同一 verifier、同一 E test。

| 方法 | 类型 | 角色 |
|---|---|---|
| SFT A2 | 监督学习 | 起点 baseline |
| BC | 离线行为克隆 | B chosen 数据对照 |
| DPO | 离线偏好优化 | RLHF 离线 baseline |
| PPO | 在线 RL | 经典 RLHF baseline |
| GRPO | 在线 RL（critic-free） | 强 baseline |
| DAPO | GRPO + 四机制 | 主创新方法 |
| DAPO + abstention | 方法 + 业务层 | 最终系统 |

DAPO 四机制：

1. dynamic sampling（过滤全对/全错 group）；
2. clip-higher；
3. token-level loss；
4. overlong reward shaping。

## 3. 公平对比协议

1. 所有方法从同一个 A2 SFT adapter 出发。
2. 在线方法（PPO/GRPO/DAPO）使用 B prompts；DPO/BC 使用同一 SFT 在 B 上的自采样数据。
3. PPO 必须满足：G=4、ref/KL、正确 GAE、eval rollout。
4. DPO 必须使用修正配方：低 lr、β=0.3 左右、SFT replay、dev 早停。
5. C dev 只做 SFT 选型；D dev 只做 RL 选型/阈值校准；E 只做最终报告。
6. 报告每方法的 generated tokens、训练步数、wall-clock；**不宣称离线/在线方法等算力**。
7. 所有方法使用同一 E 测试集和同一 verifier。
8. 2 seed 起步；DAPO/GRPO 若时间允许补 3 seed。

## 4. 实验阶段

### Stage 0：SFT 3-seed 收尾

不改 SFT；等当前服务器评测结束。

### Stage 1：0.6B gate（40–50 步）

先跑：

- DPO；
- PPO；
- GRPO；
- DAPO。

Gate 通过条件：

- reward 非恒 0；
- zero-var 下降；
- EOS/trunc 正常；
- KL/clipfrac 不爆；
- 无 NaN。

Gate 不通过的方法不进入 full。

### Stage 2：0.6B full

通过 gate 的方法：

- 2 seed 起步；
- 250 步（或等 generated-token 预算）；
- E 测试 + D dev；
- pass@1/pass@8/format/PPL/zero-var/长度。

### Stage 3：DAPO 消融

```text
GRPO
+ dynamic sampling
+ clip-higher
+ token-level loss
+ overlong shaping
DAPO full
```

### Stage 4：业务弃答

- 同一题采样 k=8；
- self-consistency / verifier 一致率 = confidence；
- 在 D dev 上选阈值 τ；
- 在 E test 上报告 coverage / selective accuracy / wrong-accept rate / review rate；
- 不调 E。

### Stage 5：1.7B

只选：

```text
D1 SFT
DPO
GRPO
DAPO
```

不所有方法都上 1.7B。

## 5. 主要指标

技术：

- pass@1 / pass@8；
- format rate；
- zero-var；
- KL / clipfrac；
- EOS / truncation / avg length；
- PPL。

业务：

- coverage；
- selective accuracy；
- wrong-accept rate；
- human review rate；
- latency / tokens。

## 6. 预期贡献

1. DAPO 四机制在有限算力数学后训练上的适配与消融；
2. BC/DPO/PPO/GRPO/DAPO 同协议对比；
3. risk–coverage 业务评测与弃答策略；
4. 0.6B/1.7B 的适用边界。

不宣称“全新算法”或“SOTA”。

## 7. 风险

- 公开数据代理业务场景，不能声称真实生产验证；
- DPO/PPO 旧结果不可用，必须用修正版重跑；
- 在线/离线方法算力不可直接对齐；
- 0.6B gate 通过不代表 1.7B 有效；
- DAPO 可能无提升，需保留负结果。

## 8. 需要评审确认的问题

1. 业务场景用 K12 数学辅导 + public-data proxy 是否成立？
2. DPO/PPO/GRPO/DAPO 的方法矩阵是否完整、角色是否清晰？
3. 公平对比协议是否足够？是否还需要 token 预算/步数匹配？
4. risk–coverage 的阈值在 D dev 选、E test 报，是否避免泄漏？
5. DAPO 定位为“论文方法适配 + 消融”是否足以支撑创新性？
6. Gate 判据、2 seed 起步、0.6B 先行的规模是否合理？
7. 是否缺少关键 ablation（如 dynamic sampling 的 zero-var 前后、PPO 的 KL/G 配置）？
