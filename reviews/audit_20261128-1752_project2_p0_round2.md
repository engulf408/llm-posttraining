# P0 复审（点验）：B1–B6 修复（2026-11-28 17:52）

- 审计人：审核智能体（只读项目、只写 `reviews/`；**未跑 GPU**，CPU 单测可跑）
- 对象：commit `556bb08`（P0 audit fixes B1–B6），工作区 clean
- 方法：只核修复项 + 新引入问题：读 diff/文件、CPU 跑 `pytest tests -q`（199）、独立模拟 N1 行为、比对 smoke JSON 与报告、
  检查 hash JSON 与生成脚本一致性
- 结论先行：**B1/B2/B3/B5/B6 已闭环；B4 部分闭环；新增 B7（hash 证据不可复现）与 B8（relaxed_band 未预注册）**。
  **有条件通过**：P1 的 SFT/调参/1h 冒烟可准备，**N1 与任何 build_splits 重建前必须关闭 B7/B8**。

---

## 1. B1–B6 点验结果

| # | 修复要求 | 点验结果 | 证据 |
|---|---|---|---|
| **B1** | 只选 band 内非 zero-var；不静默补 band 外；relaxed_band 显式；source 对齐；测试真触发 | ✅ 功能通过（但 relaxed_band 未预注册 → B8） | `src/n1_sampling.py:46-47,60-105`：默认 `relaxed_band=None`，band 内不足返回 shortfall；仅显式 relaxed_band（且必须包含 band）才补，按 `deepmath→math_train→gsm8k_train`，记录 relaxed_selected/relaxed_sources。`tests/test_n1_sampling.py:28-56` 新增两条：无 relaxed 时目标 5 只选 3、shortfall=2、relaxed=0；relaxed (0.1,0.9) 时按 deepmath 补 1。独立模拟：无 relaxed 不混入 band 外；非法 relaxed band 抛 ValueError。`pytest tests -q` → **199 passed**。 |
| **B2** | 重跑 smoke；报告与 JSON 一致；删除 smoke_all；P0_verifier 188→199 | ✅ | `results/smoke/*.json`：LoRA 3 步/1.61GB/1.3s（loss 0.5548→0.6553）、QLoRA 3/1.35GB/1.2s（0.6145→0.7472）、DPO 3/2.77GB/1.9s（0.6931→0.4098）、GRPO 2.71GB/2.3s、PPO 2.71GB/2.2s；`reports/P0.md:51-55` 数字与 loss 首末值逐项一致；`smoke_all.json` 已删除、脚本不再生成；`reports/P0_verifier.md:12,151,275` 均为 **199 passed**；CPU 实跑 199 passed。 |
| **B3** | math_verify 冻结 0.9.0 + deps | ✅ | `configs/global_frozen.yaml:87-88`：`math_verify_version: "0.9.0"` + deps（latex2sympy2_extended 1.11.0 / antlr4 4.13.2 / sympy 1.14.0）。 |
| **B4** | DATA_CARD 明确 A6′⊂A 设计内；hash JSON 增 A/B/G/H vs A6P + design_note | ⚠️ 部分（文档/JSON 改对，但生成脚本未改、`extra_nonzero_pairs` 为空 → B7） | `data/DATA_CARD.md:126-131` 已写"A6′ 是 A 的子采样臂（设计内派生）；A∩A6′=1599，不是泄漏"；`hash_intersection.json` `extra_pairs` 已含 `A&A6P=1599`、`B/G/H&A6P=0`、`design_note`。但同文件 `extra_nonzero_pairs`/`question_extra_nonzero_pairs` 仍为 `{}`（与 A&A6P=1599 自相矛盾）；`scripts/build_splits.py:479-489,509-530` 未更新（仍不会写 A6P extras/design_note，且 `extra_nonzero` 一非零就 `SystemExit`）→ 重新 build 会还原旧 JSON。 |
| **B5** | 删旧 fallback 残留；P0_data 引用改权威文件 | ✅（文件已删；生成脚本残留见 §3-S1） | `data/processed/contamination_word13.json`、`data/raw/_download_report.json` 已不存在；`reports/P0_data.md:29` 已改为"17:07 早期 fallback 文件已清理，权威文件以 … 为准"。 |
| **B6** | P0 wall-clock + ¥0 | ✅ | `reports/P0.md:100-101`：wall-clock 约 2h（16:57–17:50，未精确分摊），未租卡、租金 ¥0。 |

**CPU 实跑**：`E:\anaconda\envs\qwen\python.exe -m pytest tests -q -p no:cacheprovider` → **199 passed in 4.28s**。

---

## 2. 新阻塞项（修复点验中发现）

### B7 [中/证据] hash_intersection 与生成脚本不一致，B4 修复不可复现

- 位置：`data/processed/hash_intersection.json`：`extra_pairs["A&A6P"]=1599`，但 `extra_nonzero_pairs` /
  `question_extra_nonzero_pairs` 仍为 `{}`；`scripts/build_splits.py:479-489,509-530` 未更新（无 A6P extra、无 design_note；
  `extra_nonzero` 非零会 `SystemExit`），`tests/test_splits.py` 也未断言 A6P extras。
- 影响：当前 JSON 看起来是手工编辑的；**当 LiveMathBench access 到位、重跑 `build_splits.py` 重建 E 时**，A6P extras/design_note
  会丢失、`extra_nonzero_pairs` 会回到旧语义，B4 的文档声明失去证据；其他审计可能再次把 A6P 当泄漏。
- 期望：更新 `build_splits.py`：把 `A&A6P` 作为**预期非零**（不触发失败），把 `B/G/H/E&A6P` 纳入 zero 断言，输出
  `design_note` 与 `expected_nonzero_pairs`；`tests/test_splits.py` 增加对 A6P extras 的断言；重跑 build 生成 JSON，确认
  A&A6P=1599、B/G/H/E&A6P=0、design_note 一致。

### B8 [低/口径] `relaxed_band` 未在冻结设计/配置中预注册

- 位置：`src/n1_sampling.py:47` 新增 `relaxed_band` 参数；但全仓 `docs/design/current/` 与 `configs/global_frozen.yaml`
  **没有任何 relaxed_band 定义**（独立 grep 为空）。代码 docstring 称"预注册的 relaxed_band"，实际未冻结。
- 影响：P1/P2 的 N1 实现将自行决定是否放宽、放宽到多少；违反 C3"只允许预注册变量变化"，也影响 zero-var/band 报告口径。
- 期望：在冻结设计/配置中显式写 `n1.relaxed_band`（建议默认 `null`，即不足就报 shortfall；若允许 fallback，写死值如
  `(0.1, 0.9)`、来源顺序、允许的 source 集合与报告字段）；如默认 None，P1 报告 shortfall 而非静默补题。

---

## 3. 非阻塞建议

- **S1**：`scripts/check_contamination.py:57` 仍会写出旧 schema 的 `contamination_word13.json`（B5 的文件删了，但脚本仍会
  重新生成）；建议删除该脚本或改为写 `data/processed/_legacy/` 并标注非权威。
- **S2**：`P0.md:54-55` GRPO/PPO 行只写"loss/backward；无 rollout"，未列 smoke JSON 中的首末 loss；建议补数值或写"loss 见
  smoke_grpo/ppo.json"。
- **S3**：`P0.md:80` 写 1.7B "model.safetensors 0 字节"，当前目录实际无 safetensors 文件；建议改为"权重未就绪（下载中断）"。
- **S4**：P0 wall-clock 约 2h，而 P0 验收曾写"本地 10–18h"；建议注明"2h 为实际 wall-clock，10–18h 为含等待/重跑的预算估计"，
  避免 P1 人时规划误差。
- **S5**：`smoke_grpo/ppo.json` 的 `losses` 为 toy 负值（如 GRPO -0.9998），报告可加一句"toy loss 不代表训练趋势"。

---

## 4. P1 放行结论

**有条件放行 P1。**
- **可以开始**：等用户开优云权限后，P1 的 1h 环境冒烟 / 0.6B SFT 调参 / Phase A 数据准备可先行（不依赖 B7/B8）。
- **必须前置**：**N1 选择实现前关闭 B8**（冻结 relaxed_band 口径）；**任何 `build_splits.py` 重建（尤其 LiveMathBench
  补 200 时）前关闭 B7**（否则 B4 证据丢失）。两处均无需 GPU，预计 20–30 分钟可改完；改完我 10 分钟点验即可。
- 外部待办不变：LiveMathBench HF access、1.7B 权重恢复（P0 非阻塞/待补）。

**结论：有条件通过**（B1/B2/B3/B5/B6 闭环；B4 待 B7 补生成脚本；B8 待预注册）。修复 B7/B8 后即可正式 P1。
