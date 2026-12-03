# 审计与评估报告索引

> 最后更新：2026-12-03。  
> 结构：`final/` 只放最终有效审计；`archive/` 放过程轮次/历史审计。  
> 历史报告正文不修改；路径迁移后以本索引为准。

## 1. 当前最终审计（`reviews/final/`）

| 文件 | 作用 |
|---|---|
| [`audit_20261203-1840_dapo_mechanisms.md`](final/audit_20261203-1840_dapo_mechanisms.md) | DAPO 四机制实现审计 |
| [`joint_review_20261203-1835_dpo_ppo_grpo_design.md`](final/joint_review_20261203-1835_dpo_ppo_grpo_design.md) | DPO/PPO/GRPO 设计审计 |
| [`architecture_audit_20261203-1855_v236_final_preflight.md`](final/architecture_audit_20261203-1855_v236_final_preflight.md) | Full Preflight 工件审计 |
| [`final_crosscheck_20261203-1845_v236_v237_auditor3.md`](final/final_crosscheck_20261203-1845_v236_v237_auditor3.md) | auditor3 最终交叉确认 |
| [`hr_interview_score_20261203-2030.md`](final/hr_interview_score_20261203-2030.md) | 面试官百分制评分 |

## 2. 当前结论摘要

```text
DAPO 四机制：实现通过
DPO/PPO/GRPO：单方法设计基本合理；DPO B_band P0 已修
Full Preflight：技术侧接近 READY
Gate：v2.3.7 重跑中
Full：未启动
面试评分：72/100
```

## 3. 过程/历史审计（`reviews/archive/`）

包含：

```text
v2.3 secondary round1–6
gate entry 多轮确认
旧架构/整改审计
旧实验计划审计
```

这些是历史证据，不再作为当前结论入口。

## 4. 项目级审计

- 项目 1：`projects/sft-peft-lab/archive/audits/`
- 项目 2：`projects/project2-posttrain/archive/audits/`

## 5. 维护规则

1. 新最终审计写 `reviews/final/`；
2. 过程轮次写 `reviews/archive/`；
3. 不删除历史审计正文；
4. 本索引只列当前有效入口。
