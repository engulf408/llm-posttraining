# 项目 2.0 当前状态（2026-12-03）

## 1. 一句话

```text
SFT 多 seed 已完成；RL v2.3.7 gate 重跑中；full 未启动、未放行；C 14/14 已完成。
```

## 2. 当前阶段

| 项 | 状态 |
|---|---|
| 项目 1（SFT/PEFT） | 已完成、审计通过 |
| 项目 2 SFT 多 seed | 训练完成；P5 24/24、A6 4/4 |
| SFT 结果口径 | seed43/44 两个 seed；不是严格 3 seed |
| RL 方案 | v2.3.7；DPO/PPO/GRPO/DAPO 均在 B_band |
| Gate | v2.3.7 重跑中；`reports/gate/` 现存 **v2.3.6 旧 PASS**（DPO pairs=旧 B 全量 2655，非 band 503）→ **已作废**，不得作 v2.3.7 full 放行依据 |
| Full 放行 | **未放行**：auditor3 最终交叉确认（2026-12-03 18:45）明确 v2.3.6/v2.3.7 均不放行，待 v2.3.7 gate 重跑 PASS 后替换工件 |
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
- Gate 工件（v2.3.6 旧 PASS，待重跑替换）：`reports/gate/`
- Gate 首次 FAIL 原始证据：`reviews/gate_fail_20261203/`
- C 证据：`reports/evidence/`
- 最终交叉确认（full 放行结论）：`reviews/final/final_crosscheck_20261203-1845_v236_v237_auditor3.md`
- 面试评分：`reviews/final/hr_interview_score_20261203-2030.md`
- 文档维护记录：`reviews/final/doc_maintenance_20261203.md`
