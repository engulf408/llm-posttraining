# 过程文档清理准备：必要 / 非必要分类与优先级

> 目的：为最终报告、面试材料和仓库清理做准备。  
> 本文件只做分类，不删除任何文件。  
> 当前基线：v2.3.7 gate 重跑中，full 未启动；本地面试官评分 72/100。

## 0. 现状规模

```text
docs/ 文件：34
reviews/ 文件：55
projects/project2-posttrain/archive/audits：37
project2 reports 文件：25+
```

问题不是“文档不够”，而是：

```text
同一件事有多个版本
过程评审太多，最终结论不突出
公开 README/INDEX 仍停在旧状态
```

---

## 1. S 级：必须保留（最终交付/审计证据）

| 优先级 | 文件/目录 | 作用 | 处理 |
|---|---|---|---|
| S0 | `README.md` | 项目总入口 | 保留，重写为当前状态 |
| S0 | `docs/design/FROZEN.md` | 版本权威声明 | 保留，最终对齐 v2.3.7 |
| S0 | `docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md` | 当前 RL 主方案 | 保留，清理旧预算/旧 gate 描述 |
| S0 | `projects/project2-posttrain/reports/PREREGISTRATION_RL_20261202.md` | 预注册 | 保留，最终冻结 |
| S0 | `projects/project2-posttrain/reports/FULL_PREFLIGHT_FINAL_20261203.md` | full 前检查 | 保留，gate 后更新为最终版 |
| S0 | `projects/project2-posttrain/reports/gate/` | gate PASS/FAIL 证据 | 保留，**禁止删除** |
| S0 | `projects/project2-posttrain/reports/evidence/` | C 14/14 证据 | 保留，**禁止删除** |
| S0 | `projects/project2-posttrain/reports/VERSIONS_MANIFEST.json` | 版本/manifest | 保留，最终 commit/tag 对齐 |
| S0 | `projects/project2-posttrain/data/manifests/` | 数据切分/manifest | 保留，**禁止删除** |
| S0 | `data/DATA_CARD.md`（若存在） | 数据 license/来源 | 保留 |
| S0 | `projects/project2-posttrain/reports/SFT_3SEED_RESULTS.md` + `reports/figures/sft_3seed/` | SFT 结果与图 | 保留 |
| S0 | `reviews/hr_interview_score_20261203-2030.md` | 面试官评分 | 保留 |
| S0 | `reviews/audit_20261203-1840_dapo_mechanisms.md` | DAPO 四机制审计 | 保留 |
| S0 | `reviews/joint_review_20261203-1835_dpo_ppo_grpo_design.md` | DPO/PPO/GRPO 设计审计 | 保留 |
| S0 | `reviews/architecture_audit_20261203-1855_v236_final_preflight.md` | 最终 preflight 审计 | 保留 |
| S0 | `reviews/final_crosscheck_20261203-1845_v236_v237_auditor3.md` | 最终交叉确认 | 保留 |

---

## 2. A 级：保留但合并/归档（历史版本/中间稿）

| 优先级 | 文件/目录 | 原因 | 处理 |
|---|---|---|---|
| A1 | `reports/EXPERIMENT_PLAN_V2_3_REVISION.md` | 已被 current v2.3 取代 | 归档到 `reports/archive/`，不删 |
| A1 | `reports/EXPERIMENT_PLAN_FINAL_20261202.md` | v2.2 旧版 | 归档 |
| A1 | `reports/FULL_PREFLIGHT_20261203.md` | 被 `FULL_PREFLIGHT_FINAL` 取代 | 归档/删除候选 |
| A1 | `reports/GATE_CRITERIA_AMENDMENT_20261203.md` | gate 判据历史证据 | 归档，不删 |
| A1 | `reports/DAPO_FULL_SMOKE.md` | 技术证据 | 保留（可归档） |
| A1 | `reports/BUGS_AND_LESSONS.md` | 面试可用踩坑 | 保留，精选后放 docs |
| A1 | `reports/RL_FORMULAS_OBSIDIAN.md` | 学习/面试公式 | 保留 |
| A1 | `reports/RL_METHOD_COMPARISON_OBSIDIAN.md` | 方法对比 | 保留 |
| A1 | `reports/EXPERIMENT_DESIGN_PRINCIPLES.md` | 设计原则 | 保留，合并进 current 附录 |
| A2 | `reports/EXPERIMENT_PLAN_V2.md` | 旧计划 | 归档 |
| A2 | `reports/RL_FIX_PLAN.md` | 旧修复计划 | 归档 |
| A2 | `reports/RL_DIAGNOSIS_20261130.md` | 旧诊断 | 归档 |
| A2 | `reports/P0.md` / `P0_data.md` / `P0_verifier.md` | 早期 P0 过程 | 归档 |
| A2 | `reports/FINAL_RESULTS_20261130.md` | 旧批次结果 | 归档/明确标旧 |
| A2 | `reports/LOCAL_DEBUG.md` | 本地调试记录 | 归档 |
| A2 | `reports/ALL_4090_EXPERIMENTS_DONE.json` | 旧批次标记 | 归档 |
| A2 | `reviews/INDEX.md` | 旧索引 | 重写 |
| A2 | `reports/INDEX.md` | 旧索引 | 重写 |

---

## 3. B 级：非必要，归档或删除候选

### 3.1 重复的 preflight/plan

```text
reports/FULL_PREFLIGHT_20261203.md
reports/EXPERIMENT_PLAN_V2_3_REVISION.md
reports/EXPERIMENT_PLAN_V2.md
```

处理：归档，保留一份最终版。

### 3.2 中间评审轮次

`reviews/` 55 份里，以下中间轮次可归档：

```text
v2.3 secondary r2/r3/r4/r5/r6
v2.3 初版/复审/会签重复轮次
gate entry 的多轮确认
```

保留：

```text
DAPO 机制审计
DPO/PPO/GRPO 设计审计
Final preflight 审计
auditor3 最终交叉确认
HR 评分
gate FAIL 诊断/修订
```

### 3.3 旧设计版本

`docs/archive/design/`、`docs/archive/roadmap/` 已是 archive：

```text
保留，不参与当前阅读路径
```

### 3.4 旧项目审计

`projects/project2-posttrain/archive/audits/` 37 份：

```text
保留为历史证据，不从当前 INDEX 链接
```

---

## 4. 清理优先级排序

### P0：final sign-off / 面试前必须做

1. **更新根 README / 项目2 README / docs/00_index / reports INDEX / reviews INDEX**  
   当前状态必须写：
   ```text
   v2.3.7 gate 重跑中
   full 未启动
   SFT 结果 2 seed
   C 14/14
   面试评分 72
   ```

2. **合并 preflight**  
   只保留 `FULL_PREFLIGHT_FINAL_20261203.md`；旧版归档。

3. **合并 plan**  
   只保留 `docs/design/current/v2.3`；`EXPERIMENT_PLAN_V2_3_REVISION` 归档。

4. **统一预算**  
   文档只保留：
   ```text
   full package：61–79 GPU h
   含 gate：65–85 GPU h
   cap 100h
   ```
   旧 §12 表标历史。

5. **gate 后替换 gate PASS 工件**  
   旧 v2.3.6 PASS 与新 v2.3.7 PASS 分目录，不能混。

6. **VERSIONS/tag/runs_index 最终对齐**。

### P1：报告前

1. 把 `BUGS_AND_LESSONS` 精选为 `docs/LESSONS.md`。
2. 建立 `reviews/final/`，只放 5–6 份最终审计。
3. 建立 `reviews/archive/`，放其余过程评审。
4. 更新 `reports/INDEX.md` / `reviews/INDEX.md`。
5. 旧批次结果统一标 `20261130`。

### P2：仓库整理

1. 归档旧 plan/preflight。
2. 归档中间 review 轮次。
3. 保留 archive/audits，不删。
4. 不删除：PREREG、FROZEN、current、gate/evidence、DATA_CARD/manifests。

---

## 5. 建议的最终目录

```text
docs/
  design/FROZEN.md
  design/current/项目2.0_v2.3_RL实验方案_20261203.md
  LESSONS.md
  archive/

projects/project2-posttrain/
  reports/
    PREREGISTRATION_RL_20261202.md
    FULL_PREFLIGHT_FINAL_20261203.md
    SFT_3SEED_RESULTS.md
    gate/                  # 最终 PASS
    evidence/              # C 14/14
    figures/sft_3seed/
    archive/               # 旧 plan/preflight/smoke
  data/manifests/
  results/runs/runs_index.json

reviews/
  final/                   # 5–6 最终审计
  archive/                 # 过程评审
  hr_interview_score_20261203-2030.md
```

---

## 6. 红线

```text
不删 gate FAIL/PASS 原始证据
不删 PREREG / FROZEN / current
不删 data manifests / DATA_CARD
不删最终审计/HR 评分
不删旧版本，只归档
```

## 7. 一句话

> **S 级是“最终交付与审计证据”，A 级是“可归档的历史版本”，B 级是“中间轮次/重复文档”；先做 P0 的索引/口径/预算/gate 证据收口，再做 P1/P2 的归档。**
