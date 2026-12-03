# 项目 2.0 当前状态（2026-12-03）

## 1. 一句话

```text
SFT 多 seed 已完成；RL v2.3.7 gate 重跑中；full 未启动；C 14/14 已完成。
```

## 2. 当前阶段

| 项 | 状态 |
|---|---|
| 项目 1（SFT/PEFT） | 已完成、审计通过 |
| 项目 2 SFT 多 seed | 训练完成；P5 24/24、A6 4/4 |
| SFT 结果口径 | seed43/44 两个 seed；不是严格 3 seed |
| RL 方案 | v2.3.7；DPO/PPO/GRPO/DAPO 均在 B_band |
| Gate | v2.3.7 重跑中；旧 v2.3.6 PASS 已作废（DPO pairs 不一致） |
| C dev | 14/14；D1 1.7B seed44 pass@1=13.33% |
| Full | 未启动 |
| 面试官评分 | 72/100（full 结果后预计 78–82） |

## 3. 当前方案关键点

```text
DAPO：DS / clip-higher / token-level / overlong / KL=0 已实现
DPO：B_band 过滤后 503 pairs，与 PPO/GRPO/DAPO 同分布
PPO：G=4，500 步近似 equal-token
GRPO：G=8，B_band，KL=0.02
本次 full：不跑 vLLM，不跑 pass@8
预算：full package 61–79 GPU h；含 gate 65–85 GPU h
```

## 4. 重要边界

```text
DAPO 四机制：已实现，不代表四机制均有效
2 seed / 1 seed LOO：只能方向性，不能强显著
K12：GSM8K 代理，不是线上用户数据
RLVR：final answer reward，不是人类偏好对齐
```

## 5. 当前入口

- 方案：`docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`
- 预注册：`reports/PREREGISTRATION_RL_20261202.md`
- Preflight：`reports/FULL_PREFLIGHT_FINAL_20261203.md`
- SFT 结果：`reports/SFT_3SEED_RESULTS.md`
- Gate 证据：`reports/gate/`
- C 证据：`reports/evidence/`
- 最终审计：`reviews/final/`
