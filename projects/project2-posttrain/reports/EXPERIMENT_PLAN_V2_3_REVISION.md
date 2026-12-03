# 项目 2.0 RL 方案 v2.3：完整性修订（零 GPU）

> 状态：**revise only / no experiments**。  
> 触发：2026-12-03 联合评审（auditor/auditor2/architect）指出 2 类 P0 + 执行/工件 P1。  
> 规则：**在 auditor、auditor2、architect 一致通过 + 二次评估通过之前，不启动 gate/full/任何 RL 训练。**  
> 当前已停止 gate 自动启动；只保留已有 SFT 评测收尾。

## 1. RQ 与假设

| RQ | 假设 | 主指标 / 判定 |
|---|---|---|
| RQ1 | 0.6B 数学任务上，DAPO 相对 GRPO/PPO 的 pass@1 提升 ≥MDE | pass@1；Δ≥1.5pp 且 paired 95% CI 不含 0 |
| RQ2 | DAPO 四机制中存在可归因贡献，但可能有 no-op/负结果 | LOO：DS / clip-higher / token-level / overlong；Δ≥MDE 且 CI 不含 0 |
| RQ3 | 在 wrong-accept≤5% 下，DAPO/GRPO 的 K12 coverage 优于 SFT/其他方法 | K12 coverage；Δ≥2pp 且 CI 不含 0 |
| RQ4 | 0.6B 结论不能直接外推到 1.7B | 1.7B 仅 Tier-2；不进入 Tier-1 主结论 |

每个 RQ 只对应预注册 primary/secondary；secondary 只作 exploratory，不改主结论。

## 2. 数据与 prompt 口径冻结

- B：RLHF prompt 池；
- B_band：N1 过滤后的 prompt；
- **PPO / GRPO / DAPO full 全部使用 B_band**；
- DPO 使用 B 构造的偏好对；BC 使用 B chosen；
- D1：RL 选型/早停；D2：通用对照，不做模型选择/阈值；
- K12_calib：K12 阈值；E_business：固定 500 题；
- E：只评一次；A6 不进入 K12 业务表。

## 3. 方法矩阵与对照

| 方法 | 数据 | 关键配置 | 作用 |
|---|---|---|---|
| SFT A2 | A | 3 seed 已有 | 起点 |
| BC | B chosen | 复用 | 离线对照 |
| DPO | B pairs | lr5e-6, β0.3, replay0.3, D1 early stop | 离线偏好 baseline |
| PPO | **B_band** | G=4, ref/KL, GAE | actor-critic baseline |
| GRPO | **B_band** | G=8, KL=0.02 | critic-free baseline |
| GRPO + KL=0 | B_band | G=8, KL=0 | 拆 DAPO KL 混杂 |
| GRPO + DS control | B_band | 同 DS 过滤/同 generated-token；KL=0.02；clip=0.2；overlong off | 拆“筛题/采样”混杂 |
| DAPO full | B_band | DS fill、clip-higher、token-level、overlong、KL=0 | 主方法 |
| DAPO LOO | B_band | −DS / −clip / −token / −overlong | 机制归因 |
| abstention | 推理层 | SFT/GRPO/DAPO × K12 τ × k=8 | 业务 baseline |

说明：

- DS control 只控制 prompt 过滤 + generated-token，不把 DAPO 全部机制混入；
- DAPO vs GRPO 的 KL 差异由 GRPO+KL=0 控制；
- LOO 只做 1 seed 诊断，主方法 2 seed；
- 不宣称“四机制全部有效”；no-op/负结果如实报告。

## 4. 执行链

```text
0. 方案 v2.3 一致通过 + 二次评估通过
1. gate：DPO/PPO/GRPO/DAPO 40–50 步
2. gate PASS → full 5 方法 ×2 seed
3. DAPO LOO 4 臂 ×1 seed
4. abstention 三臂
5. E 只评一次 + pass@8 + PPL
6. 汇总/CI/报告
```

停止条件：

- gate FAIL → 不进入 full；
- reward 恒 0 / EOS=0 / NaN / KL 爆；
- D1 dev 低于 SFT−3；
- 预算 >100 GPU h 且砍序后仍超。

## 5. 预算

Tier-1 cap 100 GPU h：

| 项 | 估计 |
|---|---:|
| gate | 4–6 |
| full 训练 | 28–36 |
| E 评测 | 15–20 |
| pass@8 | 5–8 |
| DAPO LOO | 10–14 |
| LOO 评测 | 4–6 |
| GRPO+KL0 | 2–4 |
| GRPO+DS control | 2–4 |
| abstention | 3–4 |
| 预检/分析 | 4 |
| **小计** | **77–106** |

超出 100h 砍序：

1. LOO 4→2 臂；
2. LOO 评测 GSM8K only；
3. abstention 300→200；
4. 最后才动主方法 seed。

## 6. 工件闭环

必须新增/补齐：

```text
reports/VERSIONS_MANIFEST.json
  base repo/revision, tokenizer sha, adapter sha256, SFT config/commit/tag, pairs sha

reports/gate/
  versions.json, gate_summary.json, gate_decision.json, band_stats.json

results/runs/runs_index.json
  run_id = <method>_<stage>_s<seed>_<git7>_<timestamp>
```

gate/full/LOO/abstention runner：

```text
scripts/run_rl_gate.sh      已有
scripts/run_rl_full.sh      新增
scripts/run_rl_loo.sh       新增
scripts/run_rl_abstention.sh 新增
```

pass@8 / equal-token / aggregate：

- pass@8 覆盖全部主方法 + BC + LOO；
- equal-token 计入 DPO/BC 离线生成 + rollout + DAPO 丢弃 group；
- aggregate_stats 支持 pass@1/pass@8/coverage/多 seed CI。

## 7. 安全

- 已删除本地 `_venv_check.py`；
- `.gitignore` 增加 `_venv_check.py` / `.env` / `*.secret`；
- **必须轮换服务器密码**；
- gate/full 产物只回传不含凭证的 JSON/日志。

## 8. 一致性判定

- 三方（auditor/auditor2/architect）一致通过；
- 二次评估通过；
- 才允许开 gate/full；
- 任何 P0 未关闭，不跑实验、不写结果。


## 9. 本轮零 GPU 落地物

新增 full 配置：

```text
configs/server/tuning/rl_fix/ppo_06b_full.yaml
configs/server/tuning/rl_fix/grpo_06b_full.yaml
configs/server/tuning/rl_fix/dpo_06b_full.yaml
configs/server/tuning/rl_fix/dapo_06b_full.yaml
```

新增控制配置：

```text
configs/server/tuning/rl_fix/grpo_06b_kl0.yaml
configs/server/tuning/rl_fix/grpo_06b_ds_control.yaml
```

新增 runner（草案，未执行）：

```text
scripts/run_rl_full.sh
scripts/run_rl_loo.sh
scripts/run_rl_abstention.sh
scripts/collect_gate_artifacts.py
```

新增工件模板：

```text
reports/VERSIONS_MANIFEST.json
```

约束：本文件所有 runner 在“三方一致通过 + 二次评估通过”前不得执行；`run_rl_full.sh` 中 PPO/GRPO/DAPO 均使用 B_band。


## 10. P0-F 返修（2026-12-03）

- full runner 已补 BC、GRPO+KL0、GRPO+DS control；PPO/GRPO/DAPO 全 B_band；
- 新增 E 评测 runner：`scripts/run_rl_eval.sh`（E 四 benchmark pass@1、GSM8K/MATH pass@8、F PPL）；
- LOO runner 已补 GSM8K/MATH 评测；
- equal-token ledger 已接 PPO `generated_tokens_total` 与 full runner；
- 新增 `scripts/aggregate_v23.py` 汇总 pass@1/pass@8/coverage；
- `run_rl_gate.sh` 末尾调用 `collect_gate_artifacts.py`；
- `VERSIONS_MANIFEST.json` 的 git 字段置 null，待 v2.3 commit/tag 后填。

预算：77–106h 上界超 cap100；执行时先按以下砍序：
LOO 4→2 臂（-5~7h）→ LOO 评测 GSM8K only（-2~4h）→ abstention 300→200（-1~2h）。
砍后必须记录 total≤100；主方法 2 seed 不砍。


## 11. Equal generated-token 对齐（v2.3 补充）

- PPO G=4，250 步 ≈ GRPO/DAPO G=8，125 步；
- 为保持主口径 equal generated-token，PPO full 设为 **500 步**，GRPO/DAPO 保持 250 步；
- 实际 token 由 `generated_tokens_total` / equal-token ledger 校验；
- PPO 500 步的额外训练时间计入预算，超出 cap 时按砍序处理；
- 这是“近似等 token”，不宣称精确等算力；报告 actual tokens。


## 12. 预算重算（v2.3，2026-12-03）

未砍上界（含 PPO 500 步、8 个 E arm、SFT 双 seed 的旧假设）约 **115–126h**。执行前必须按下表砍到 **≤100h**：

| 项 | 未砍 | 砍后 |
|---|---:|---:|
| gate | 4–6 | 4–6 |
| full 训练（PPO 500） | 32–40 | 32–40 |
| E 评测 | 18–24 | 12–16（控制臂只评 GSM8K/MATH） |
| pass@8 | 6–9 | 4–6 |
| DAPO LOO | 10–14 | 5–7（4→2 臂） |
| LOO 评测 | 5–7 | 2–3（GSM8K only） |
| KL0/DS control | 4–6 | 4–6 |
| abstention | 3–4 | 2–3（300→200） |
| 分析 | 4 | 4 |
| **合计** | **86–114** | **69–91** |

执行时以实测 step time 重算；若仍 >100，先砍 LOO 第二臂，再砍 pass@8 到 GSM8K，主方法 2 seed 不砍。

注：上表把 full 训练按 PPO 500 步计入；如果实测超 40h，按 PPO 250 步 + report actual tokens 的 secondary 协议处理，不静默改 primary。


## 13. 设计经济性硬约束

见 `reports/EXPERIMENT_DESIGN_PRINCIPLES.md`：每实验一个 RQ、预设结论、不重复、消融最小充分、数据集角色唯一；总计 ≤15 个训练/评测单元。


## 14. 2026-12-03 full 去掉 vLLM

- 本次 full 不使用 vLLM，不跑 pass@8；全部 HF。
- pass@8 移出 full 主计划，后续单独补。
- 预算去掉 pass@8 4–6h，full 约 61–79h。
