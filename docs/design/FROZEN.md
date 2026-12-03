# 设计冻结声明（FROZEN）

> **冻结日期：2026-11-28**（架构重排 commit：`arch: freeze design + reorg directory structure`）
> **设计变更：2026-12-02**——用户明确授权更新 C1 以纳入 DAPO/dynamic sampling，v2.2 曾晋升 current。
> **设计变更：2026-12-03**——v2.3 完整性修订晋升 current candidate；技术/统计 P0 已清，流程/版本/安全 P0 待关闭；**最终 sign-off 前不跑 gate/full**。
> 本文件是**唯一权威声明**：`docs/design/current/` 为冻结设计区；变更须按 §4 流程。

---

## 1. 冻结的权威文档

| # | 文档（`docs/design/current/`） | 角色 | 设计审计状态 |
|---|---|---|---|
| 1 | `项目2.0_v2.3_RL实验方案_20261203.md` | **RL 阶段主方案 v2.3**：RQ1–4、全 B_band、GRPO+KL0、GRPO+DS control、full/LOO/abstention/eval、预注册、预算 | ⚠️ 条件通过（auditor/auditor2/architect/auditor3 2026-12-03；final sign-off pending） |
| 1b | `项目2.0_v2.2_完整实验方案_20261202.md` | v2.2 历史基线；与 v2.3 冲突处以 v2.3 为准 | 归档引用 |
| 2 | `项目2.0_PlanB3c_逻辑驱动_100h_v2.md` | Plan B3c v2：RQ1–RQ4、A1/A2/A3/A4/A6/A6′、D/G/P/BC、D1、1.7B DPO/GRPO、100h 预算与砍序 | ✅ 通过（`projects/project2-posttrain/archive/audits/eval_20261128-1543_planB3c_logic_100h_v2.md`） |
| 3 | `项目2.0_PlanB3c_调参协议_v4.md` | 等 GPU 预算调参协议 v4：每方法 2.5 GPU-h ±10%、G/H 调参集、150×k=2 + CI、1.7B 迁移 pilot、软上限 116h | ✅ 通过（`projects/project2-posttrain/archive/audits/eval_20261128-1556_planB3c_tuning_v4.md`） |
| 4 | `项目2.0_PhaseC_RLAIF与整体架构_v1.6.md` | Phase C（RLAIF pilot，Tier-2）+ 五层架构/阶段/接口定义 | ✅ 通过（`projects/project2-posttrain/archive/audits/eval_20261127-2335_phaseC_architecture_v16.md`） |

> 原 `项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md` 已按 §4 移入 `docs/archive/design/`，仅作历史基线；其 C1 中“禁止 DAPO/dynamic sampling”由 v2.2 §3/§4 的 C1 修订取代。

**同时冻结的关联资产**

| 资产 | 路径 | 说明 |
|---|---|---|
| 项目 1（已完成） | `projects/sft-peft-lab/` | 两轮审计通过；**路径保持不变、只读**；报告/README 引用多，禁止移动或改写 |
| 项目 1 实验手册 | `projects/sft-peft-lab/docs/项目1_PEFT_SFT消融_实验手册.md` | 项目 1 的配套手册（归档引用） |

## 2. 版本谱系与阅读优先级

```
新数据主线（数学）：v0.1 → … → v0.5.3 → PlanB2 v1 → PlanB3c v2 → v2.3（RL 主方案，current candidate；最终确认后转正）
Phase C（Tier-2，独立）：v1 → … → v1.6                                                          ← current
```

阅读/执行优先级：

1. **RL 阶段以 v2.3 为准**；v2.2 仅作历史基线；v2.3 未覆盖的 SFT 阶段仍按 B3c v2 + 调参协议 v4。
2. 原 v0.5.3 已归档，仅作历史基线；其与 v2.3 冲突处（C1、DAPO、D dev 复用、预算）以 v2.3 为准。
3. **Phase C v1.6** 是 Tier-2 扩展（整段可砍），不与 Tier-1 混跑；臂编号差异以各自文档为准。

## 3. 冻结规则（禁止事项）

1. **禁止修改** `docs/design/current/` 下 current 文档（含 v2.3）的任何内容——包括数字、措辞、章节、文件名、以及文档内的路径引用；也禁止原地“顺手修正”。
2. **禁止** 在 `current/` 中新增未审计文档；新版本一律以**新文件名**写入 `docs/archive/` 或（经审计通过的）替代 `current/` 成员，并同步更新本文件。
3. **禁止** 修改 `projects/sft-peft-lab/`（项目 1，已完成只读）、根 `reviews/` 与各项目 `projects/<proj>/archive/audits/` 下任何已有报告（历史证据不可篡改；`reviews/INDEX.md` 仅更新索引）。
4. **禁止** 在无审计通过的情况下把实验方案变更写进任何 current 文档（流程见 §4）；v2.2 的 C1 变更以用户 2026-12-02 书面授权 + 条件审计为登记依据。
5. **2026-12-03 状态**：v2.3 为 current candidate；四方技术/流程一致 + 二次确认已通过。用户明确表示**不再要求密码轮换书面确认**，视为用户接受风险；**不代表密码已轮换**。gate 可继续，full 要等 gate PASS + final sign-off。

## 4. 变更流程

1. 在 `docs/design/` 下**新建**版本文件（保留全部历史版本，不覆盖）；
2. 跑设计审计（auditor / auditor2 / architect），拿到“通过 + 无阻塞项”的报告；
3. 更新本文件（权威表 + 日期 + 变更记录）与 `reviews/INDEX.md`；
4. 涉及新版本晋升 `current/`：旧 current 移入 `docs/archive/`（git mv），新版本放入 `current/`，并在本文件记录迁移；
5. 涉及目录/接口变更：同步 `docs/architecture/项目架构审查_v1.md` 与 `docs/00_index.md`。

## 5. 变更记录

### 2026-12-03

- Gate v2.3.8：GRPO/PPO/DAPO EOS 判据统一改为 last20 样本加权聚合（K=20，阈值 0.05 不变）；train_ppo/train_grpo 补聚合字段；last-step/trunc 仅诊断；失败仍拒绝 full；只重跑一次完整四方法 gate。

- Gate 判据 v2.3.5：DPO dev 256→512；GRPO/PPO KL/clipfrac 下限转 diagnostic；PPO gate 不要求超 SFT；C batch4/timeout7200；原始 FAIL 证据归档 `reviews/gate_fail_20261203/`。冻结后只重跑一次 gate。

- v2.3 晋升 current candidate（`docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`）；技术/统计 P0 已清；流程/版本/安全 P0 关闭中；**密码轮换确认 + final sign-off 前不跑 gate/full**。

### 2026-12-02

- **2026-12-02（smoke 后、gate 前；current v2.2 修改例外依据：用户 C1 授权 + gate-entry 审批修订，仅改 gate 预注册，未看 gate 结果）**：DAPO clipfrac 从 GRPO 的 [0.02,0.5] 改为 **诊断项**（0.02 是 GRPO 阈值，不适用 DAPO）；DPO 判据改为 margin/acc 非退化（acc_last20>0）；未查看任何 gate 结果，属预注册修订。
- 用户授权 C1 放宽：DAPO full（dynamic sampling / clip-higher / token-level loss / overlong shaping）纳入白名单；仍不训练 RM、不做自研 loss。
- 新增 v2.2 主方案：K12 business proxy、D1/D2/K12 数据角色、DAPO full、预注册、Tier-1 cap 100h。
- 旧 v0.5.3 移入 `docs/archive/design/`。
- 未完成：final sign-off、DAPO gate 实测、pass@8/equal-token/gate 工件闭环。

## 6. 旧版本归档说明

- `docs/archive/design/` 现存历史版本（含 v0.5.3）；归档文档**只读**，不作为执行依据。
- 历史审计报告保留原路径；旧→新路径映射见 `docs/architecture/项目架构审查_v1.md` 与 `reviews/INDEX.md`。

## 7. 入口

- 新人 / 新会话：`docs/00_index.md` → 本文件 → 对应设计文档。
- 项目 2：v2.2 方案 + `projects/project2-posttrain/reports/archive/EXPERIMENT_PLAN_FINAL_20261202.md`；SFT 旧结果见 `projects/project2-posttrain/reports/archive/FINAL_RESULTS_20261130.md`。
- 项目 1：`projects/sft-peft-lab/`（只读）。

---

*本文件由 architect 创建于 2026-11-28；2026-12-02 按用户授权与 FROZEN §4 更新 v2.2 变更；2026-12-03 更新 v2.3 current candidate。*
