# v2.3.8 EOS 修订会签：工件与版本链一致性

- 会签人：项目架构师 / architect（task-77 持续工件职责；**只读**、未跑 GPU、未启动 full）
- 时间：2026-12-03 22:49（Asia/Shanghai）
- 快照：`HEAD = db5f56f`（`fix(rl): unify EOS last20 gate and archive v237 FAIL`，**尚未打 tag**；最新 tag `rl-v23.7`→9d1bec6）；`git status` clean（写入本报告后仅新增本文件）；full 未启动。
- 对象：`db5f56f`、`e82b643`、`GATE_CRITERIA_AMENDMENT_V238.md`、`PREREG`/`FROZEN`/current v2.3、`reviews/gate_v237_fail_20261203/`、`check_gate.py`、`train_grpo.py`/`train_ppo.py`。

## 结论：**有条件通过**

EOS 修订的**代码与 FAIL 归档**已达到会签要求：GRPO/PPO/DAPO 已统一 last-20 加权 EOS 硬判据（阈值不变），last-step/trunc 仅诊断；train_grpo/train_ppo 补齐聚合字段；v2.3.7 FAIL 原始证据完整归档；失败仍拒绝 full。**但权威预注册文档仍只写 PPO-only**，且 tag/VERSIONS/contract 尚未切换——这两项是 gate 重跑前必须关闭的工件/版本链 P0。**不得开始 gate 重跑前的 final sign-off；full 仍不启动。**

## 1. 已核通过（commit 内容）

| 项 | 证据 |
|---|---|
| 三方法统一 last20 | `check_gate.py:61-96`：GRPO/PPO/DAPO 均为 `*:eos_last20>0.05` 硬判据；`*:eos_last_step`/`*:trunc_last20` 为 `pass=True` diagnostic；K=20、阈值 0.05 未降 ✅ |
| 聚合字段 | `train_grpo.py:314-340`、`train_ppo.py:305-324` 均写 `eos_count_total/trunc_count_total/samples_total/eos_rate_mean/eos_rate_last20/trunc_rate_last20` ✅ |
| 保留其他硬判据 | reward>0.1、no NaN、kl≤0.1、clipfrac≤0.5、value_loss_or_ev 等仍保留 ✅ |
| FAIL 归档 | `reviews/gate_v237_fail_20261203/`：decision=**FAIL**（40 checks）、summary、versions（commit 9d1bec6/tag rl-v23.7、band pairs sha 0866…）、四方法 train_record、PPO train_log、run log ✅ |
| 失败语义 | amendment §4 + PREREG §10.9：last20 仍 ≤0.05 → gate FAIL、不启动 full、不改 diagnostic 放行、不做 DAPO 绕过；与 PREREG §6 一致 ✅ |
| docs/代码结构 | V238 amendment 已写“三方法统一”并记录 v2.3.7 聚合值（all=0.46875/last20=0.4000）；`docs/FROZEN`/current/PREREG 有 v2.3.8 变更条目（但内容仅 PPO，见 P0-1） |

## 2. P0（gate 重跑前必须关闭）

| # | P0 | 现状 | 关闭条件 |
|---|---|---|---|
| P0-1 | **权威预注册文档仍是 PPO-only，与可执行判据不一致** | `PREREG §10.9:209` 只写 `ppo:eos_last20`；`FROZEN:62` 只写 PPO；current v2.3 §20:296-297 只写 `train_ppo`/`ppo:eos_last20`。但 `check_gate` 实际对 GRPO/DAPO 也改用 last20，且 train_grpo 已补字段。**文档未记录 GRPO/DAPO 的估计器变化与样本加权口径** | 更新 PREREG §10.9、FROZEN 2026-12-03 记录、current §20：明确 **GRPO/PPO/DAPO 统一 last-20 样本加权 EOS**、字段名、K=20、阈值 0.05 不变、last-step/trunc 仅诊断、train_grpo 字段；与 V238 amendment 一致后再 tag/重跑 |
| P0-2 | **版本链未切换** | `db5f56f` 未 tag；`VERSIONS_MANIFEST` 仍 `status=gate_rerun_in_progress`、`git={commit:9d1bec6,tag:rl-v23.7}`；`run_rl_full` 的 `GATE_TAG_EXPECTED=rl-v23.7`、`GATE_COMMIT_EXPECTED=9d1bec6`；`runs_index` 仍 v2.3.6 run | Lead 按计划建 clean tag（如 `rl-v23.8`@db5f56f）；更新 VERSIONS commit/tag/status、`run_rl_full` 期望 tag/commit；gate 重跑时 `GATE_COMMIT/GATE_TAG` 写入 gate versions；重跑后 runs_index 追加新 run |
| P0-3 | **gate 重跑后 canonical 工件替换** | `reports/gate/` 当前为空；v2.3.7 FAIL 已归档（勿覆盖） | v2.3.8 gate 重跑一次全四方法（禁止只重跑 PPO/拼旧结果）；collector 写入新 `reports/gate/{decision,summary,versions,B_band_manifest,4 records,log}`；decision PASS、checks 明细（新增 diagnostics，数量不再固定写 40）、DPO band pairs/B_band sha 与 versions 对齐 |
| P0-4 | **full 仍不得启动** | `outputs/rl_full` 不存在；contract guard 未更新到新 tag | 新 gate PASS + VERSIONS/contract 更新 + 用户 final sign-off/授权后，才允许 full；本轮不启动 |

## 3. P1（不阻断会签，gate 后/full 前）

1. `eos_count_total/trunc_count_total` 仍用 `round(rate*samples)` 反推，4/8 样本粒度有舍入偏差；建议每步直接记录整数 `eos_count/trunc_count`（不影响判据方向）。
2. gate checks 数量随新增 diagnostics 变化；preflight/文档中“40 checks”需改为实际数量（或写“以 gate_decision 为准”）。
3. PREREG/GATE amendment 的“PPO EOS”标题与“三方法统一”正文需统一措辞（避免搜索/审计误读）。
4. PPO 仍应报告 D1=0.1667< SFT 0.1733、format 0.4933、trunc；只写“弱 baseline / gate 链路通过”，不得写 PPO 有效。
5. v2.3.7 FAIL 归档的 `run_rl_gate_v237.log` 已入 reviews；full 报告/证据索引需引用该归档与新 v2.3.8 PASS 工件，避免混用。

## 4. 直接回答

- **通过/有条件/不通过：有条件通过。**
- **本 commit 的代码/归档/失败语义：通过**（三方法统一 last20、聚合字段、FAIL 归档、拒绝 full 均核验）。
- **允许 gate 重跑的前提**：P0-1（权威文档同步为三方法）+ P0-2（new tag/VERSIONS/contract）关闭；然后只重跑一次全四方法 gate，collector 回传 P0-3，PASS 后才 final sign-off/full。Lead 可按计划处理 tag/gate 重跑；本轮未跑 GPU、未启动 full。

> 本报告写 `reviews/final`；task-77 持续工件审计保持 in_progress。
