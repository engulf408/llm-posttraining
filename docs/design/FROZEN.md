# 设计冻结声明（FROZEN）

> **冻结日期：2026-11-28**（架构重排 commit：`arch: freeze design + reorg directory structure`）
> 执行状态：**项目暂停中**（不租卡、不跑 GPU；等用户开放算力后按本冻结版本执行）。
> 本文件是**唯一权威声明**：`docs/design/current/` 为冻结设计区，内容不可改动。

---

## 1. 冻结的权威文档

| # | 文档（`docs/design/current/`） | 角色 | 设计审计状态 |
|---|---|---|---|
| 1 | `项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md` | **数学主线基线**：数据主表、题级切分、统一口径、评测标准、预算方法论 | ✅ 通过（`projects/project2-posttrain/reports/audits/eval_20261127-2157_project2_0_design_v53.md`） |
| 2 | `项目2.0_PlanB3c_逻辑驱动_100h_v2.md` | **当前主实验方案（Plan B3c v2）**：RQ1–RQ4、A1/A2/A3/A4/A6/A6′、D/G/P/BC、D1、1.7B DPO/GRPO、100h 预算与砍序 | ✅ 通过（`projects/project2-posttrain/reports/audits/eval_20261128-1543_planB3c_logic_100h_v2.md`） |
| 3 | `项目2.0_PlanB3c_调参协议_v4.md` | **等 GPU 预算调参协议（v4）**：每方法 2.5 GPU-h ±10%、G/H 调参集、150×k=2 + CI、1.7B 迁移 pilot、软上限 116h | ✅ 通过（`projects/project2-posttrain/reports/audits/eval_20261128-1556_planB3c_tuning_v4.md`） |
| 4 | `项目2.0_PhaseC_RLAIF与整体架构_v1.6.md` | **Phase C（RLAIF pilot，Tier-2）+ 五层架构/阶段/接口定义** | ✅ 通过（`projects/project2-posttrain/reports/audits/eval_20261127-2335_phaseC_architecture_v16.md`；v1.6 内容落地后的复审见 task-14） |

**同时冻结的关联资产**

| 资产 | 路径 | 说明 |
|---|---|---|
| 项目 1（已完成） | `projects/sft-peft-lab/` | 两轮审计通过；**路径保持不变、只读**；报告/README 引用多，禁止移动或改写 |
| 面试防守文档 | `docs/interview/面试防守_联合评估_v1.md` | 两位 auditor 联合评估汇总 v1，冻结 |
| 项目 1 实验手册 | `docs/project1/项目1_PEFT_SFT消融_实验手册.md` | 项目 1 的配套手册（归档引用） |

## 2. 版本谱系与阅读优先级（架构建议，不改变设计）

```
新数据主线（数学）：v0.1 → … → v0.5 → v0.5.1 → v0.5.2 → v0.5.3 ──→ PlanB2 v1 ──→ PlanB3c v1 ──→ PlanB3c v2   ← 主线（current）
                                                                                                └→ 调参协议 v3 → v4
Phase C（Tier-2，独立）：v1 → v1.1 → … → v1.5 → v1.6                                                          ← current
```

阅读/执行优先级：
1. **主实验按 B3c v2 + 调参协议 v4 执行**；两者是 v0.5.3 之上的收窄/增补，冲突时以范围更具体、版本更新者为准。
2. **数据/评测/口径的基线定义**以 v0.5.3 为准（B3c v2 未覆盖的章节继续有效）；v0.5.3 中被子孙文档明确取消的项（如 A5、A0 基线口径、1.7B `C1` 命名）以新文档为准。
3. **Phase C v1.6** 是 Tier-2 扩展（整段可砍），基于 v0.5.3；其臂编号（C0/C1/C2/C3/BC/C1′）与 B3c v2 的 `D1` 命名有差异，**跨文档引用时以各自文档为准**，差异已在 `docs/architecture/项目架构审查_v1.md` §8 登记（D1–D3）。
4. `docs/roadmap/`、`docs/project1/`、`docs/notes/` 为**参考资料/历史规划**，不是执行权威；其中路线图的"项目 2 = DPO/GRPO"内容已被取代（文档内已有横幅说明）。

## 3. 冻结规则（禁止事项）

1. **禁止修改** `docs/design/current/` 下 4 份文档的任何内容——包括数字、措辞、章节、文件名、以及文档内的路径引用；也禁止原地"顺手修正"。
2. **禁止** 在 `current/` 中新增未审计文档；新版本一律以**新文件名**写入 `archive/` 或（经审计通过的）替代 `current/` 成员，并同步更新本文件。
3. **禁止** 修改 `projects/sft-peft-lab/`（项目 1，已完成只读）、根 `reviews/` 与各项目 `projects/<proj>/reports/audits/` 下任何已有报告（历史证据不可篡改；`reviews/INDEX.md` 仅更新索引）。
4. **禁止** 在无审计通过的情况下把实验方案变更写进任何 current 文档（流程见 §4）。
5. 当前暂停：**不租卡、不跑 GPU**；不得以"验证冻结内容"为由执行训练/评测。

## 4. 变更流程（需要改设计时）

1. 在 `docs/design/` 下**新建**版本文件（保留全部历史版本，不覆盖）；
2. 跑设计审计（`auditor2` / 外部评审），拿到"通过 + 无阻塞项"的报告（跨项目写根 `reviews/`，项目级写 `projects/<proj>/reports/audits/`）；
3. 更新本文件（权威表 + 日期 + 变更记录）与 `reviews/INDEX.md`；
4. 若涉及新版本晋升 `current/`：旧 current 文档移入 `archive/`（git mv），新版本放入 `current/`，并在本文件记录迁移；
5. 若涉及目录/接口变更：同步 `docs/architecture/项目架构审查_v1.md` 与 `docs/00_index.md`。

## 5. 旧版本归档说明

- `docs/design/archive/` 现存 **18 份**历史版本：新数据主线 v0.1–v0.5.2（7）、Phase C v1–v1.5（6）、PlanB2 v1（1）、PlanB3c v1（1）、调参协议 v3（1）、RLHF 对比 DPO vs GRPO v0.1/v0.2（2）。
- 归档文档**只读**：不作为执行依据、不再更新、不修正其内部旧路径引用（历史链接债由迁移映射表与 `reviews/INDEX.md` 兜底）。
- 历史审计报告（根 `reviews/` + 各项目 `reports/audits/`，共 38 份）中引用的旧 `docs/…` 路径同样保留原样；旧→新路径见 `docs/architecture/项目架构审查_v1.md` §5 与 `reviews/INDEX.md`。

## 6. 入口

- 新人 / 新会话：`docs/00_index.md`（5 分钟入口）→ 本文件 → 对应设计文档。
- 工作区说明：`README.md`；协作规则：`TEAM.md`；命令/路径：`docs/notes/对话上下文.md`。
- 项目 2 代码骨架：`projects/project2-posttrain/`（当前仅骨架，无实验代码/结果）。

---

*本文件由 architect 创建于 2026-11-28；冻结对象为上述设计内容，不含本文件自身的后续维护更新。*
