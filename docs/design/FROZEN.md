# 设计冻结声明（FROZEN，2026-12-07 FINAL）

> 本文件是设计层的唯一权威声明。
> 当前结论：项目 2 已按 v2.3 方案完成；E primary null；决策不上线 DAPO。

## 1. 当前权威文档

`docs/design/current/` 保留：

| 文档 | 角色 |
|---|---|
| `项目2.0_v2.3_RL实验方案_20261203.md` | **RL 主方案 v2.3：最终执行版本** |
| `项目2.0_PlanB3c_逻辑驱动_100h_v2.md` | SFT 阶段主方案 |
| `项目2.0_PlanB3c_调参协议_v4.md` | SFT 调参协议 |
| `项目2.0_v2.2_完整实验方案_20261202.md` | v2.3 前置历史基线 |
| `项目2.0_PhaseC_RLAIF与整体架构_v1.6.md` | Phase C Tier-2；未执行 |

规则：

```text
v2.3 为最终执行版本
v2.2 仅历史基线，冲突处以 v2.3 为准
Phase C 未执行，不进入主结论
```

## 2. 冻结规则

1. `docs/design/current/` 不得修改；新版本另建文件；
2. 项目 1 `projects/sft-peft-lab/` 已完成、只读；
3. 历史设计版本不删除，归档到外部 archive；
4. 任何设计变更必须有审计报告 + 用户确认。

## 3. 最终结果口径

```text
E primary：DAPO 40.84 / GRPO 40.62
Δ = GRPO − DAPO = -0.22pp（DAPO 高 0.22pp）
CI 跨 0，不显著
```

```text
B_band held-out：描述性提升，未迁移到 E
pass@k：无稳定优势
abstention：无业务优势
1.7B：方向性，不证明容量
PPO：invalid + protocol deviation
```

## 4. 历史归档

旧设计版本 / 旧架构审查 / 旧评审：

```text
C:\Users\33709\Desktop\大模型后训练实习_archive_20261207
```

归档只读，不作为执行依据。

## 5. 入口

```text
docs/00_index.md
projects/project2-posttrain/README.md
projects/project2-posttrain/reports/final/FINAL_RESULTS_SUMMARY_20261207.md
```

---

*本文件 2026-12-07 按最终状态重写；历史增量记录见外部 archive。*
