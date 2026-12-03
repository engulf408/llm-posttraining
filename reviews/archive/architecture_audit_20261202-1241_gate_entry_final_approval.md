# Gate-entry 最终批准：v2.2 clean tag → 0.6B gate

- 审批人：项目架构师 / architect（task-49；**只读**：只写本文件，未改代码/设计/数据、未跑 GPU）
- 审批时间：2026-12-02 12:41（Asia/Shanghai）
- 快照：`HEAD = 0efdb71`（`chore(rl): close gate-entry P0 and freeze gate protocol`）；tag `rl-v22-gate` 当前指向 `0efdb71`；**工作区有 1 处未提交修复**（`scripts/check_gate.py`：`dpo:acc>=0.5` → `dpo:acc>0`）+ 2 份其他评审报告 untracked（本轮评审报告为第 3 份）。
- 本地验证（只读/CPU）：`pytest tests -q` → **212 passed**；`check_links.py` → **PASS**；tag 与 HEAD 一致；git 在 `0efdb71` 时 clean。

## 0. 结论

**有条件允许 gate-entry**：4 个 P0 已在 `0efdb71` 修复并核验通过；**但当前 tag `rl-v22-gate` 不包含正在修的最后一行 DPO 判据（`acc_last20>0`），因此在 tag 更新前不允许用它跑 gate**。把该一行提交、将 tag 移到包含它的新 commit（并确认 clean + link PASS）后，**允许在 SFT P5 结束、GPU 空闲、B_band≥300 时跑 DPO/PPO/GRPO/DAPO 0.6B gate**。本审批不是 final sign-off；gate PASS 后再 full/1.7B 和 final sign-off。

## 1. 四个 P0 核验（通过）

| # | P0（上轮） | 现状 |
|---|---|---|
| 1 | GRPO/DAPO NaN 检查是 no-op | ✅ `train_grpo.py:317` 最终 `train_record` 已写 `nan_detected`（`log_rows[i]["loss"]` 是 float：`total_loss` 为 `float(loss.detach())*weight` 累加，NaN 可检出）；`check_gate.py:64/90` 读取该字段；DPO/PPO 的 `nan_detected` 已在各自 `train_record` |
| 2 | DAPO clipfrac 名为诊断、实为硬门；DPO acc 阈值未预注册 | ✅ `check_gate.py:85` 已改为 `pass=True` 的 `dapo:clipfrac_diagnostic`（真正不参与硬失败）；PREREG:51/65、FROZEN:58、current v2.2:107-109、FINAL_PLAN 已同步"clipfrac 仅诊断"；DPO 判据同步为 `margin_last20>0`、`acc_last20>0`（PREREG:51/FROZEN:58）；**注意**：`check_gate.py` 的 `acc>=0.5`→`acc>0` 这最后一行仍在工作区未提交（见 §2 P0-1） |
| 3 | B_band 只有本地 smoke manifest，gate 不生成 | ✅ 新增 `scripts/make_band_manifest.py`；`run_rl_gate.sh:104-111` 在 band 校验后写 `data/manifests/B_band_manifest.json`（rows/sha256/limit/n1/band/seed/model/adapter/commit，含 `band_stats_sha256`）；`data/manifests/README.md` 已区分 smoke（32 行）与 gate（≥300）版本；gate 会重写为 server B_band |
| 4 | 冻结流程/clean tag 留痕 | ✅ FROZEN 头部已改为 gate-entry → gate → PASS → final sign-off/full；FROZEN:58 已记录 "smoke 后、gate 前；current v2.2 修改例外依据（用户 C1 授权 + gate-entry 审批修订，未看 gate 结果）"；PREREG:51 有 gate 前修订 changelog；current v2.2 头部改为 "current（gate-entry 审批中）"；`rl-v22-gate` tag 已创建于 `0efdb71` |

其他已核：DAPO 20 步 B_band smoke 通过（batch_fill=1.0、zero_var=0、EOS=0.75、KL=0、overlong_eos_penalized=71、token_level=true；B_band 32<300 已声明不替代 gate）；manifests 10/10 本地 sha 一致；server_block 与本地 canonical 序列化一致（本审批按 `json.dumps(ensure_ascii=False)` 重算 5/5 命中）；`pytest 212 passed`；link PASS。

## 2. 放行条件（P0，最小）

| # | 条件 | 说明 |
|---|---|---|
| P0-1 | **tag 必须包含 DPO acc 判据修复** | 当前 `check_gate.py:55` 在 tag `0efdb71` 中仍是 `acc_last20>=0.5`，与 PREREG:51/FROZEN:58 的 `acc_last20>0` 不一致（若 gate 用旧 tag，冻结协议与可执行判据不符）。工作区已有修复（`acc>0`）：提交它，**移动/重建 `rl-v22-gate`** 指向新 commit（或新 tag 名 `rl-v22-gate2` 并声明取代 `0efdb71`），并报告最终 tag SHA；**不得用当前 `0efdb71` tag 开 gate**。 |
| P0-2 | **clean 状态与 tag 一致性** | 提交时一并包含 3 份 gate-entry/最终评审报告；提交后确认 `git status --short` 为空、`git rev-parse HEAD == git rev-parse rl-v22-gate`（或新 tag 指向正确 commit）、`check_links.py` PASS、`pytest 212 passed`。 |

> 满足 P0-1/P0-2 后：**允许**在 SFT P5 结束（`ALL_SEEDS3_DONE`）、GPU 空闲、server B_band≥300 时，用 `run_rl_gate.sh` 按 tag 跑 DPO/PPO/GRPO/DAPO gate；gate 结果必须由 `check_gate.py` 判 PASS 后（gate_decision.json）才进入 full。gate 失败按 PREREG 不进入 full，不用 full 反推 gate。

## 3. P1（不阻塞 gate-entry，gate 后/final sign-off 前）

1. **DAPO overlong-EOS 证据**：v2.2 §6 要求 gate 验证 "overlong 带 EOS 也生效"；`check_gate.py` 目前只检 `dapo_overlong_shaping` 配置布尔，未校验 record 的 `overlong_eos_penalized_total`（smoke=71）。建议 gate 后在 gate_summary/decision 里补一条 diagnostic/断言（>0 或按实际样本说明），避免"配置开但未生效"。
2. **B_band manifest 入库方式**：`run_rl_gate.sh` 把 `B_band_manifest.json` 写到 repo 的 `data/manifests/`（服务器 tag checkout），gate 后会使服务器工作区 dirty；gate 结束需把该 manifest + `versions.json`/`gate_summary.json`/`gate_decision.json`/`band_stats.json` 回传并提交（或 collector），否则仓库无 gate 证据。
3. **versions 仍可补**：`data_sha256` 只有 D1/D2；建议补 B/B_band/E、`band_stats_sha256`、`run_id`（固定 `$OUT` 下 2 seed 会覆盖）；服务器无 `.git` 时 `git_commit=unknown`/`git_dirty=0`，建议 `GIT_COMMIT/GIT_DIRTY` env 兜底。
4. **gate 产物路径**：`reports/gate/`、`results/runs/runs_index.json`、`reports/figures/INDEX.md` 仍不存在（v2.2 §11）；建议 gate 后建 collector。
5. **命名/文档小项**：eval 文件名 `*_D.json` 实评 D1（建议 D1）；`run_rl_gate.sh` 步标签 `[1/5]` 与 `[2/6]` 不一致；root README/PROJECT_STRUCTURE/reports INDEX/reviews INDEX/data README/DATA_CARD 未登记 v2.2/manifests/D1/K12/E_business；server_block 建议补 canonical sha 口径说明。
6. **equal-token ledger / aggregate_stats / pass@8 / full+LOO runner** 尚未接入（full/sign-off 前补，不阻塞 gate）。

## 4. 明确回答

- **是否允许 clean tag→gate-entry：有条件允许。** 4 个 P0 已核通过；**唯一阻塞是 tag `0efdb71` 未包含正在提交的 `acc>0` 一行修复**。把该修复 + 3 份评审报告提交、tag 移到新 commit、确认 clean/link PASS/tag=HEAD 后，**允许**按预注册在 SFT P5 结束后跑 0.6B gate。
- **条件**：P0-1（tag 含 acc 修复）+ P0-2（clean/tag 一致、link PASS、pytest 通过）；gate 后回传 B_band/versions/gate_summary/gate_decision 证据并提交。
- **不是 final sign-off**：gate PASS 后另行 final sign-off；本次只批准 gate-entry 与 tag 使用。
