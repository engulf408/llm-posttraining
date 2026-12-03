# 项目 2.0 v2.2 完整实验方案（2026-12-02）

> 状态：**方案定稿草案**，待最终 sign-off 后按 FROZEN §4 晋升 current。  
> 目标：业务场景 + DAPO 完整四机制适配 + RLHF 方法对照 + risk–coverage 弃答；结论必须可归因、统计口径一致。

## 1. 业务场景

**K12 数学作业辅导 / 自动批改助手（public-data proxy）**

```text
学生提交题目
  -> 模型生成最终答案 + 简要步骤
  -> k=8 自采样，估 confidence（不用 gold）
  -> 高置信：自动接受
  -> 低置信：弃答/转人工
```

边界：

- 只评 final-answer correctness，不声称 step-level 批改或真实课堂部署；
- GSM8K 为 K12 主代理；MATH-500/LiveMathBench 仅作拔高/OOD；
- 数据集为公开 benchmark，不伪造真实业务数据。

业务指标：coverage、selective accuracy、wrong-accept rate、review rate、latency/tokens、risk–coverage。

## 2. 数据

| 组 | 规模 | 角色 |
|---|---:|---|
| A | 10,900 | SFT 训练；不进 RL |
| B | 5,000 | RLHF prompts；B_band 为 N1 过滤子集 |
| C | 300 | SFT/PEFT 选型 |
| D1 | 150 | RL 选型/早停；**不选 abstention 阈值** |
| D2 | 150 | RL 通用 dev/对照；**不参与模型选择** |
| K12_calib | 200 | K12 abstention 阈值校准；不训练/不选模型 |
| E | 2,519 | 最终测试；只评一次 |

- D1/D2⊂D，D1∩D2=0；D1/D2 与 A/B/C/E 交集 0；
- K12_calib 来自 GSM8K train；A6 已训练，故 **K12 业务表排除 A6**；A2/BC/DPO/PPO/GRPO/DAPO 未训练 GSM8K，K12 对它们 held-out；
- E 不参与任何训练/选型/阈值；
- 数据 manifest/hash 见 `reports/RL_DATA_SPLIT_MANIFEST.md`。

## 3. 方法矩阵

| 方法 | 类型 | 训练数据 | 起点 |
|---|---|---|---|
| SFT A2 | 监督 | A | base |
| BC | 离线行为克隆 | B chosen | A2 |
| DPO | 离线偏好 | B pairs | A2 |
| PPO | 在线 RL | B prompts | A2 |
| GRPO | 在线 RL | B_band | A2 |
| DAPO full | 在线 RL | B_band | A2 |
| abstention | 推理层 | 无训练 | 上述模型 |

DAPO 四机制按论文实现：

1. **Clip-Higher**：ε_low=0.2，ε_high=0.28；
2. **Dynamic Sampling**：过滤全对/全错 group 后**继续采样直到 batch 填满有效 group**；记录丢弃 group/token；
3. **Token-Level Loss**：所有 response token 的 loss 求和 / 总 token 数，不做 sample-level 平均；
4. **Overlong Reward Shaping**：软惩罚
   `penalty = penalty_factor * min(max(0, len - max_len)/buffer_len, 1)`，
   带/不带 EOS 的超长回答都按长度处理；
5. **KL**：DAPO full 设 `kl_coef=0.0`（论文去掉 KL）；另做 `DAPO+KL=0.02` 稳定性对照，不混称原版 DAPO。

## 4. 公平对比协议

- 同一 A2 SFT 起点；
- 同一 B prompt 池/同一 verifier/同一 E；
- C 只选 SFT；D1 只选 RL/早停；D2 只做通用 dev；K12 只选 abstention τ；E 只评一次；
- PPO G=4；GRPO/DAPO G=8；
- 在线方法报告 actual generated tokens；DPO/BC 计离线数据生成 token；DAPO 丢弃 group token 也计入；
- 主口径 **equal generated-token**；副口径 equal wall-clock；
- 2 seed 起步；DAPO/GRPO 可补 3 seed，但需报告 seed 数不一致。

## 5. 评测标准

### 技术

- **primary：pass@1（greedy，E 四 benchmark）**；
- secondary：pass@8（GSM8K/MATH-500，n=8、T=0.8、top_p=0.95、max_tokens=512）；
- format rate；
- PPL（F 组）；
- 训练诊断：pre-filter zero-var、KL、clipfrac、EOS、trunc、长度、reward。

### 业务

- confidence：`p_top = count_top/k`，format/entropy 只作诊断，parse-fail 默认弃答；
- K12_calib 选 τ：目标 wrong-accept≤5%，最大化 coverage；
- E-GSM8K 报告 coverage/selective accuracy/wrong-accept/review/ECE/CI；
- D2 只作通用对照；
- 无可行 τ 输出 `threshold_feasible=false`。

### 统计

- 题级 paired bootstrap 10,000 次，95% CI；
- MDE：pass@1 1.5pp；business coverage 2.0pp；
- |Δ|<MDE 或 CI 跨 0：写“未观察到显著差异”；
- E 只评一次；primary 不改；secondary 标 exploratory，不据此改主结论；
- 技术/业务冲突并列报告，不择一。

## 6. Gate（40–50 步）

方法：DPO / PPO / GRPO / DAPO full。

| 方法 | 通过条件 |
|---|---|
| DPO | 用 best_path；D1 dev pass@1 ≥ SFT baseline−2.0；margin/acc 非退化；无 NaN |
| GRPO | reward mean>0.10；pre-filter zero_var<0.35；EOS>0.05；KL∈[0.001,0.1]；clipfrac∈[0.02,0.5]；无 NaN |
| DAPO | reward mean>0.10；pre-filter zero_var<0.35；EOS>0.05；KL=0；clipfrac∈[0,0.5] 仅诊断；batch_filled≥0.9；无 NaN |
| PPO | reward mean>0.10；EOS>0.05；KL/clipfrac 同区间；value loss↓≥30% 或 EV>-1（诊断）；无 NaN |

附加：

- B_band kept≥300；adapter/tokenizer/git commit 写入 `versions.json`；
- `gate_summary.json` 汇总 records/evals；
- DAPO gate 必须验证：DS 实际填 batch、token-level 非 sample-level、overlong 带 EOS 也生效；
- gate 失败不进入 full。

## 7. 消融矩阵

```text
SFT A2
BC
DPO
PPO
GRPO
DAPO full
DAPO − dynamic sampling
DAPO − clip-higher
DAPO − token-level
DAPO − overlong
GRPO + 同 prompt 过滤 / 同 token 控制
SFT + abstention
GRPO + abstention
DAPO + abstention
```

- DAPO LOO 4 臂 ×1 seed（诊断），主方法 2 seed；
- DS 控制必须同过滤/同 token；
- token-level 若 LOO 无差异，如实报“未观察到贡献”，不强行解释；
- 不写“四机制全部有效”。

## 8. 预算（Tier-1，cap 100 GPU h）

| 项 | GPU h |
|---|---:|
| gate 4 方法 40–50 步 | 4–6 |
| full 训练 5 方法 ×2 seed | 28–36 |
| E pass@1 四 benchmark ×5 方法 ×2 seed | 15–20 |
| pass@8 GSM8K/MATH ×5 方法 ×2 seed | 5–8 |
| DAPO LOO 4 臂 ×1 seed | 10–14 |
| LOO 评测 GSM8K/MATH | 4–6 |
| abstention SFT/GRPO/DAPO ×300×k=8 | 3–4 |
| 预检/失败/分析 | 4 |
| **小计** | **73–94** |
| 10% buffer | **80–103** |

Tier-1 硬上限 **100h**：

- 上界 103h 时，LOO 4→2 臂（节省 5–7h）即可回到 ≤98h；
- 超 100：先砍 LOO 评测 → LOO 改 2 臂 → abstention 300 → 最后才砍主方法 seed；
- 主方法 2 seed 不砍；
- gate 后按实测 step time 更新；实际 tokens/steps/wall-clock 都记录；
- 1.7B Tier-2 另算，不占 Tier-1。

## 9. 执行顺序

1. 实现/验证 DAPO 完整四机制 + 单测 + 20–50 步集成 smoke；
2. D1/D2/K12/B_band manifest/hash 冻结；
3. 预注册 sign-off；
4. 等 SFT P5 结束；
5. 0.6B gate（DPO/PPO/GRPO/DAPO）；
6. full 2 seed（只跑 gate 通过方法）；
7. DAPO LOO；
8. abstention；
9. E 只评一次；
10. 技术/业务/一致性报告。

## 10. 结论一致性规则

- 主结论只看预注册 primary；
- 所有方法同数据/同 token 口径；
- 失败/负结果保留；
- DAPO DS/overlong/token-level 的实现边界随结果报告；
- 不因某个 secondary 指标改主结论；
- 任何事后假设进入 Tier-2，不混入本轮。

## 11. 工件

```text
data/manifests/{splits_manifest_v2,D1_D2_manifest,B_band_manifest,K12_manifest,E_business_manifest}.json
results/runs/runs_index.json
configs/server/tuning/rl_fix/README.md
reports/PREREGISTRATION_RL_20261202.md
reports/RL_DATA_SPLIT_MANIFEST.md
reports/gate/gate_summary.json
reports/figures/INDEX.md
```

## 12. 当前状态

- 数据：D1/D2/K12/E_business 已在本地与 server 生成；manifest 已入库；
- 代码：DAPO full 四机制已实现（DS 填 batch、token-level total-token、overlong soft、KL=0 配置）+ risk-coverage；待真实 gate smoke；
- 团队评审：auditor/architect 仍有 P0；auditor2 有条件通过；
- gate：**未开跑**；v2.2 已晋升 current（FROZEN 2026-12-02），但 final sign-off 前不跑正式 gate；
- SFT P5 仍在服务器运行，不抢 GPU。
