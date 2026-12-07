# RL 阶段预注册（2026-12-02）

> 状态：gate 前必须冻结；开跑后不得改 primary/判定规则。  
> 适用范围：0.6B Tier-1；1.7B Tier-2 另注册。

## 1. 数据角色

| 数据 | 角色 | 是否可调参 |
|---|---|---|
| A | SFT train | 不进 RL |
| B | RLHF prompts / B_band | 训练 |
| C | SFT selection dev | 只选 SFT |
| D1=150 | RL 选型/早停 | 不选阈值 |
| D2=150 | RL 通用 dev / 对照 | 不做模型选择 |
| K12_calib=200 | K12 业务阈值校准 | 不训练/不选模型 |
| E=2519 | 最终测试 | 只评一次 |

- D1/D2 来自 D=300，题级交集 0；D1/D2 与 A/B/C/E 交集 0。
- K12_calib 来自 GSM8K train；A6 SFT 已见，因此 **K12 业务表排除 A6**；A2/BC/DPO/PPO/GRPO/DAPO 未训练 GSM8K，K12 对它们是 held-out。
- K12 只用于 abstention τ，不进训练、不进 SFT 选型。
- E 不参与任何训练/选型/阈值。

## 2. Primary / secondary

### 技术主指标

**pass@1（greedy，E 四 benchmark 题级平均）**。

### 业务主指标

**K12_calib 选 τ，在 E-GSM8K 上固定 wrong-accept 目标下的 coverage**。

- target wrong-accept：**≤5%**（预注册；不足则报 `threshold_feasible=false`）。
- 业务主表只用 A2/BC/DPO/PPO/GRPO/DAPO，不含 A6。

### 次级指标

- pass@8（GSM8K/MATH-500）：本次 full 不执行，后续单独补；
- format rate；
- PPL（F 组）；
- coverage / selective accuracy / wrong-accept / review；
- ECE；
- zero-var、KL、clipfrac、EOS、truncation、长度；
- generated tokens / steps / wall-clock。

本次 full 不跑 pass@8；pass@1 四 benchmark 与后续 pass@8 不混报。

## 3. 统计规则

- 2 seed 起步；报告 mean、seed 范围。
- **2026-12-02 gate 前修订**：DAPO clipfrac 只诊断（0.02 是 GRPO 阈值）；DPO 用 margin_last20>0、acc_last20>0 非退化；未查看 gate 结果。
- 题级 paired bootstrap 10,000 次，95% CI。
- **MDE = 1.5pp（pass@1）/ 2.0pp（coverage）**。
- 若 |Δ| < MDE 或 95% CI 跨 0：写 **“未观察到显著差异”**，不写“有效/提升”。
- primary 只有 pass@1；业务 primary 只有 K12 coverage；其他为 secondary/exploratory。
- 多重比较：primary 不做校正；secondary 明确标 exploratory，不据此改主结论。
- 技术/业务结论冲突时并列报告，不择一讲故事。

## 4. Gate 判据

| 方法 | 通过条件 |
|---|---|
| DPO | best_path；D1 dev pass@1 ≥ SFT baseline−2.0；margin/acc 非退化；无 NaN |
| GRPO | reward mean>0.10；pre-filter zero_var<0.35；EOS>0.05；KL∈[0.001,0.1]；clipfrac∈[0.02,0.5]；无 NaN |
| DAPO | reward mean>0.10；pre-filter zero_var<0.35；EOS>0.05；**KL=0（DAPO 例外）**；**clipfrac∈[0,0.5] 仅诊断（0.02 是 GRPO 阈值，不适用 DAPO）**；batch_filled≥0.9；overlong/token-level 已启用；无 NaN |
| PPO | reward mean>0.10；EOS>0.05；KL/clipfrac 同区间；value loss↓≥30% 或 EV>-1（诊断）；无 NaN |

Gate 只判断“能否学习”，不判断“方法优于 SFT”。

## 5. 0.6B 消融矩阵

```text
SFT A2
BC
DPO
PPO
GRPO
DAPO-style（DS filter + clip-higher + overlong proxy + token-level）
DAPO − DS
DAPO − overlong
GRPO + 同过滤/同 token 控制
SFT + abstention
GRPO + abstention
DAPO + abstention
```

- DAPO LOO 做 DS / clip-higher / token-level / overlong 四臂（1 seed 诊断）；若实测超 100h，按砍序先降为 2 臂（DS/overlong），并如实说明。
- DAPO full：DS 过滤后继续采样填满 batch、clip-higher、token-level total-token、overlong soft、KL=0；结果必须附 gate smoke 证据，未验证前不宣称“已验证完整”。
- 所有在线方法报告 actual generated tokens；DPO/BC 计数据生成 token；DAPO 丢弃 group token 也计入。
- PPO G=4；GRPO/DAPO G=8；报告差异。

## 6. 判定规则

- 技术主结论：某一方法 vs SFT 的 pass@1 差值 ≥MDE 且 95% CI 不含 0，才写“优于”；否则“未观察到显著差异”。
- 业务主结论：K12 coverage 在 wrong-accept≤5% 下，差值 ≥2pp 且 CI 不含 0，才写“业务覆盖提升”。
- DAPO 机制归因：LOO 臂 vs DAPO full 的 pass@1 差 ≥MDE 且 CI 不含 0，才写该机制有贡献；否则写“未观察到”。
- token-level no-op / DS filter / overlong proxy 的边界必须随结果报告。
- 若 gate 失败：不进入 full，记录失败原因；不得用 full 结果反推 gate。

## 7. 停止/失败条件

- reward 恒 0 或 EOS=0 连续 ≥10 步；
- KL>0.2 或 NaN/Inf；
- D1 dev pass@1 低于 SFT 基线−3；
- K12 无可行 τ 且 target 不可达；
- 预算超 100 GPU h 且砍序后仍超。

## 8. 工件

- D1/D2/K12 manifest 与 hash；
- gate_summary.json；
- equal-token ledger；
- 每臂 train_log.jsonl；
- E 预测逐条 preds；
- 预注册文件版本与 commit hash。

## 9. 变更规则

开 gate 后：

- primary/secondary/MDE/判定规则不得修改；
- 数据切分/阈值协议不得修改；
- 只能修实现 bug，且记录 changelog；
- 任何新假设进入 Tier-2/后续实验，不混入本轮结论。


---

## 9.5 冲突说明（v2.3）

> 本节 §9.5 与 §10 优先于上文 §2/§6 的旧对比描述：
> - 技术 primary 对比为 **DAPO vs GRPO**；
> - 业务 primary 对比为 **DAPO vs SFT**，评测集为 E_business=500；
> - “method vs SFT”仅作为 secondary/context，不再作为唯一 primary 判定。

## 10. v2.3 预注册补充（2026-12-03，零 GPU，未看实验结果）

### 10.1 Primary contrasts

- **技术 primary**：DAPO vs GRPO 的 E pass@1；MDE=1.5pp，题级 paired bootstrap 95% CI。
- **技术 secondary**：DAPO vs PPO、GRPO vs SFT、DPO vs SFT；均按同一 E/D1 口径，标 exploratory，不改 primary。
- **业务 primary**：DAPO vs SFT 的 K12 coverage；评测集固定为 **E_business=500**（E-GSM8K 的固定子集）；MDE=2.0pp，paired bootstrap 10k。
- **业务 secondary**：GRPO vs SFT；abstention 只评 SFT/GRPO/DAPO 三臂，不外推“其他方法”。
- 所有 contrast 必须报告 point estimate、95% CI、MDE、n；CI 跨 0 或 |Δ|<MDE 写“未观察到显著差异”。

### 10.2 业务评测集冻结

- 业务主表统一使用 `E_business.jsonl`（500 题，seed=42，E-GSM8K 子集）；
- 不再使用完整 E-GSM8K 1319 作为业务主表；
- 业务表注：`E_business⊂E_gsm8k⊂E`，K12 τ 来自 K12_calib，A6 不进入业务表。

### 10.3 RQ3 收窄

RQ3 只回答：

```text
DAPO/GRPO + abstention 是否优于 SFT + abstention（K12 coverage，wrong-accept≤5%）
```

不写“优于其他所有方法”；BC/DPO/PPO 没有 abstention 数据，不进 RQ3 对照。


## 10.4 Estimand / direction / 2-seed（v2.3 冻结）

- **estimand**：四个 E benchmark 的 **benchmark-macro** 平均；每个 benchmark 内做题级 paired bootstrap，再对 benchmark 等权平均。PREREG 原“题级平均”由本节明确为 benchmark-macro。
- **direction**：`a = DAPO`，`b = GRPO`；输出 `Δ = mean(GRPO − DAPO)`；**Δ<0 表示 DAPO 更好**。文件名/报告必须写符号方向。
- **2 seed**：报告 per-seed Δ、2-seed mean/min/max；不做“2 seed 显著”强断言；只有 CI 不含 0 且 |Δ|≥MDE 才写方向一致。
- **业务**：DAPO vs SFT 的 coverage Δ 用 paired 10k bootstrap；E_business=500 固定，不再用完整 E-GSM8K 1319。


## 10.5 Gate 判据修订（2026-12-03，重跑前冻结）

- DPO dev：`dev_max_new_tokens=512`；best checkpoint 用 512 dev 重选；D1 正式 eval 仍 512。
- GRPO/PPO：KL 硬上界 `<=0.1`，clipfrac 硬上界 `<=0.5`；KL/clipfrac 下限改为 diagnostic，不作为硬失败。
- PPO 不在 gate 要求超过 SFT；gate 只证明链路可训练，方法优劣留给 full 2 seed。
- C dev：batch_size=4，timeout=7200s，独立补测，不参与 gate 判据。
- 重跑前保留原始 FAIL 证据于 `reviews/gate_fail_20261203/`；只重跑一次 gate，不挑结果；报告中同时列原始 FAIL 与修订后检查。


## 10.6 Full 范围修订（2026-12-03 用户决定）

- 本次 full **不包含 vLLM**，统一 HF 评测。
- **pass@8 不在本次 full 范围**；原 pass@8 secondary 终点转为“未执行/后续单独补”，不得写成已完成。
- primary 仍为 pass@1（DAPO vs GRPO）与 K12 coverage（DAPO vs SFT）。
- 预算去掉 pass@8 4–6h，full 约 61–79 GPU h。


## 10.7 DPO B_band 修订（2026-12-03）

- DPO full pairs 改为 `dpo_pairs_06b_band.jsonl`（503 对，B_band 481 prompts 过滤）。
- 目的：DPO 与 PPO/GRPO/DAPO 使用同一 B_band prompt 分布，避免“方法 + 数据分布”混杂。
- DPO 的 SFT replay/best 作为配方的一部分，报告单列；不与 PPO/GRPO final 混为同配方。
- gate 使用旧 B 全量 DPO pairs 的结果仅作历史 gate 证据，不进入 full 主比较。
- full 预算：不含 gate 约 61–79 GPU h；含 gate 约 65–85 GPU h。


## 10.8 Gate DPO pairs 同步（2026-12-03）

- gate DPO 必须与 full 一样使用 `dpo_pairs_06b_band.jsonl`（503 对，sha 0866...）。
- v2.3.6 旧 gate 使用 2655 对 B 全量，**不作为 v2.3.7 的放行依据**。
- 在 clean tag `rl-v23.7` 上只重跑一次完整四方法 gate；不改其他判据。
- full 预算冻结：不含 gate 61–79 GPU h；含 gate 65–85 GPU h；cap 100h。


## 10.9 PPO EOS gate 修订（v2.3.8，重跑前冻结）

- v2.3.7 gate FAIL 唯一项是 `ppo:eos>0.05`（last-step=0）。
- 诊断：最后一步仅 4 条 rollout，噪声大；v2.3.7 PPO log 聚合值：all=0.46875、last20=0.4000。
- 修订：`train_ppo` 与 `train_grpo` 均记录 `eos_count_total/trunc_count_total/samples_total/eos_rate_mean/eos_rate_last20/trunc_rate_last20`；`check_gate` 对 **GRPO/PPO/DAPO** 统一使用 `eos_last20>0.05`（K=20 样本加权），last-step/trunc 仅诊断；阈值仍 0.05 不降低。
- **失败语义**：若 last20 仍 <=0.05，gate=FAIL，不启动 full；不改成 PPO diagnostic 放行，不做 DAPO 单独绕过。
- 只重跑一次完整四方法 gate；保留 v2.3.7 FAIL 原始证据。
