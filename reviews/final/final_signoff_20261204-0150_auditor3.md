# v2.3.8 gate / full-launch final sign-off（auditor3 / task-78，2026-12-04）

- 签署人：**auditor3（持续角色 task-78）**；只读、未跑 GPU、未训练、未启动 full。
- 时间：2026-12-04 01:50（Asia/Shanghai）。
- 快照：`HEAD = 22cead7`（`docs(rl): record v2.3.8 gate PASS artifacts and status`）；tag **`rl-v23.8` = `7bfe04f`（gate source）**，tag **`rl-v23.9` = `22cead7`（full launch release）**；worktree clean（仅 auditor/auditor2 的未跟踪 final sign-off 文档与本文件）；canonical `reports/gate/` 已入库；**full 未启动**。
- 依据：`reports/gate/`（decision/summary/versions/B_band_manifest/4 records/`run_rl_gate_v238.log`）、`VERSIONS_MANIFEST.json`、`results/runs/runs_index.json`、`PREREG/FROZEN/current v2.3.8`、`BUDGET_FREEZE.md`、`run_rl_full.sh` contract、C 证据、gate 历史 FAIL 归档、同行 final sign-off。

> ## 结论：**通过（gate / full-launch final sign-off）**
> 独立核验：**gate PASS 46/0、contract PASS、provenance/canonical 工件/raw log/tag 已收口、worktree clean、full 未启动**。P0 已无。
> **放行范围**：gate 结果与 full 启动条件通过；**full 启动仍需用户明确授权**。这是 gate/full-launch sign-off，**不是项目最终结果 sign-off**（full 完成后另做）。
> **结论边界**：gate 不能证明 DAPO 显著；DAPO .22 vs GRPO .20 的 2pp 是单 seed、40–50 步 gate、n=150 的初步信号；full 2 seed + paired CI/MDE 才是主结论。

---

## 1. Gate 独立核验（逐项）

### 1.1 decision / checks

- `reports/gate/gate_decision.json`：**`gate_decision=PASS`，46 checks，0 failed**。
- 硬判据（摘）：
  - DPO：`best_dev_acc=0.213333 >= 0.153333`；`margin_last20=0.1584>0`；`acc_last20=0.5>0`；no NaN。
  - GRPO：`eos_last20=0.7125>0.05`；reward/KL/clipfrac/zero-var/NaN 通过；last-step 0.75/trunc 0.2875 仅诊断。
  - PPO：`eos_last20=0.5375>0.05`；reward 0.3；KL/clipfrac/NaN；`value_loss_reduction=0.4484 >= 0.3` 通过；EV=-13.45 仅诊断。
  - DAPO：`eos_last20=0.7125>0.05`；reward/KL=0/NaN；`batch_filled=1.0`；`token_level=True`；`overlong_shaping=True`。

### 1.2 D1（gate dev，n=150）

| 方法 | pass@1 | format |
|---|---:|---:|
| SFT | 0.1733 | 0.6467 |
| DPO | 0.1600 | 0.6400 |
| GRPO | 0.2000 | 0.7200 |
| PPO | 0.1800 | 0.5533 |
| DAPO | 0.2200 | 0.7333 |

- **gate 只证明链路/初步信号**：DAPO .22 vs GRPO .20 = 2pp；单 seed、40–50 步 gate、n=150，不能声称显著；full 2 seed + paired CI/MDE 才可判。
- DPO .16 < SFT .1733；PPO .18 > SFT 但仅弱 baseline；不得写“DPO/PPO 有效/优于 SFT”。
- 独立附注（P1）：DPO train record 的 `best_dev_acc=0.2133`（best step 50）与外部 D1 eval `.16` 不一致；两者都高于 gate 阈值 `.1533`，不影响 46/0 结论，但 full 报告需解释 dev/eval 协议差异或改用 eval 一致口径，不能把 .2133 当作 D1 对外数字。

### 1.3 provenance / 工件 / tag

- `reports/gate/versions.json`：
  - top-level 与嵌套 `provenance` 一致：`git_commit=7bfe04f`、`git_tag=rl-v23.8`、`git_dirty=0`；
  - DPO pairs=`dpo_pairs_06b_band.jsonl`、sha=`086627fad89bcca89095099158c44ac4f0ae316e7803188e2af6be4adc86f9d5`、rows=503；
  - `B_band sha=04c853365af1f4af7eb6dc6a48041a489377f57463f846ce3fa31ef9f2c89d30`（rows 481）；D1/D2 sha 已记；config_sha 已记。
- gate 工件 9 件已入库（decision/summary/versions/B_band_manifest/四方法 record/`run_rl_gate_v238.log`）；worktree clean；`_gate_decision_tmp.json` 已不存在。
- tag：
  - `rl-v23.8` → `7bfe04f`（gate source；contract 期望 tag/commit = rl-v23.8/7bfe04f）；
  - `rl-v23.9` → `22cead7`（full launch release，含 gate 工件/raw log/status 文档）。
- 历史证据未覆盖：v2.3.7 FAIL `reviews/gate_v237_fail_20261203/`；v2.3.6 PASS `reports/archive/gate_v236/`（已作废）；v2.3.5 首次 FAIL `reviews/gate_fail_20261203/`；raw logs 已跟踪。
- `runs_index`：新增 `gate_gate_s42_7bfe04f_20261204-0112`（PASS/46/0/tag/commit）；旧 `…2f416f4…` 40-check 条目保留为历史，最终报告应标历史/失效，不作当前依据。

### 1.4 full guard / full 状态

- `run_rl_full.sh` 调用 `check_gate_contract.py`：decision PASS + tag `rl-v23.8` + commit `7bfe04f` + DPO band pairs sha `086627fa` + B_band sha `04c85336` + `git_dirty` 检查；合成测试与实工件均 **GATE_CONTRACT_PASS**（exit 0）；旧 v2.3.7/v2.3.6 PASS 会被拒绝。
- `outputs/rl_full` 本地不存在；无 full 训练/产物；full 未启动。**full 启动仍需用户明确授权**，并建议从 clean tag `rl-v23.9` 启动、记录 gate source tag `rl-v23.8`/commit `7bfe04f` 与 full 启动 tag/HEAD 两者。
- C 证据仍在 `reports/evidence/`（C JSON n=300、pass@1=13.33%、format=52.67%、timeouts=0）；C 14/14。
- `BUDGET_FREEZE.md`：不含 gate 61–79h、含 gate 65–85h、cap 100h；E 只评一次、不跑 vLLM/pass@8。

---

## 2. 结论边界（写入 final sign-off）

1. **DAPO 显著与否由 full 决定**：gate DAPO .22 vs GRPO .20（2pp）仅单 seed/40–50 步/n=150 的初步信号；full 主分析=DAPO vs GRPO 的 E 四 benchmark macro pass@1，2 seed、paired 10k CI、MDE 1.5pp；不得用 gate 数字替代 primary。
2. **PPO/DPO 只写弱 baseline**：DPO .16 < SFT .1733；PPO .18 高于 SFT 但 trunc/format 弱；gate 仅证明链路/可训练，不能写“有效/优于 SFT”。
3. **DAPO 四机制“已实现”不等于“均有效”**：DS/token-level/clip-higher 的 LOO 贡献需 full 报告；negative/no-op 如实。
4. **范围/数据边界**：B_band 内结论；K12 为 GSM8K 代理、非线上；pass@8 本次不做、后续补，不写“已完成”；2 seed/1 seed LOO 只作方向。
5. **gate 不是方法比较实验**：46/0 只用于放行 full；不得从中提取方法排序。

---

## 3. 剩余 P1/P2（不阻断本次 sign-off，full 启动/报告前）

1. **DPO dev/eval 不一致**：record `.2133`（step 50）vs eval `.16`；前者是 gate 检查值、后者是对外 D1；full 报告应解释两套协议或统一，不得混用。
2. **VERSIONS 的 release tag/commit**：当前 `VERSIONS.git` 仅记 gate source `rl-v23.8/7bfe04f`（另有 `release_commit/tag_target=7bfe04f`）；full launch tag `rl-v23.9/22cead7` 未在 VERSIONS 记录。full 启动前建议补 `release_tag=rl-v23.9`/`release_commit=22cead7`，或至少在 launch 日志/报告中记录；VERSIONS 的 note 仍写“release tag target 42a69dc”，与字段不一致，建议清理。
3. **runs_index 旧 40-check 条目**：保留但应标历史/作废，避免被误读为 v2.3.8 当前 gate；可加 `superseded=true` 或注释。
4. **FULL_PREFLIGHT_FINAL §9 仍是 v2.3.6 结论段**（VERSIONS PARTIAL/clean tag PENDING），文件顶部已有状态注记但正文尾部旧；full 报告前同步。
5. **architect 的 0140 final sign-off 是修复前快照**（当时判不通过，针对未提交/旧 provenance）；当前 e0976f5/22cead7 已关闭其 P0。若团队要求四方最新 sign-off，需 architect 基于当前 HEAD 重签；auditor/auditor2 已在 01:45–01:48 给出最终通过（本文件为我方）。
6. **full guard 未校验 full launch tag/HEAD**：只校验 gate contract（rl-v23.8/7bfe04f）；启动时另记 `rl-v23.9/22cead7` 与 clean worktree，避免 full 产物来源歧义。
7. `sft_commit=null`；`eos_count_total` 仍 round(rate*samples) 反推；初始 v2.3.5 FAIL log 已跟踪、无遗留 temp——均为记录性项。

---

## 4. 最终签署

- **Gate：PASS（46/0）**。
- **Contract：PASS**（gate tag rl-v23.8/commit 7bfe04f/pairs sha 0866/B_band sha 04c8/git_dirty=0）。
- **Full 启动前条件：已满足（除用户明确授权）**；full 未启动，本角色未跑 GPU/未启动 full。
- **Final sign-off：通过（gate / full-launch）**；**项目最终结果 sign-off 待 full 完成**（按 PREREG 主表/CI 另做）。
- **task-78 保持 in_progress**。
