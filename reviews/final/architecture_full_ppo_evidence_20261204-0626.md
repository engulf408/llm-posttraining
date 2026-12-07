# 监控核验：PPO raw evidence / runner 连续性（2026-12-04 06:26）

- 审核人：项目架构师 / architect（task-77 持续工件职责；**只读**、未跑 GPU、未操作 full）
- 时间：2026-12-04 06:26（Asia/Shanghai）
- 快照：`HEAD=6ac84b1`（`docs(reviews): archive PPO alert countersigns`）；worktree 仅 1 个 untracked 审计文件；`launch tag rl-v23.9=52badc0` 未移动；full PID 1060586/launch 记录未变；raw evidence 目录 `reviews/full_monitoring/20261204_0625/`。
- 关联：`reviews/final/full_alert_ppo_20261204_0622.md`、`VERSIONS_MANIFEST.full` alert/protocol_deviation/ppo_s43_decision。

## 0. 结论

**PPO s42 退化确认；DPO s42 正常完成；但 raw evidence 快照结束时 PPO s42 仍在 step439/500——PPO 正常退出与 runner 向 GRPO/DAPO 的连续性尚不能确认，需等下一次同步。** full 未停止/未重启（launch tag/PID 未变、无第二条 launch 记录）。**后续独立 arm 逻辑上不受 PPO 影响；但若 PPO 非 0 退出将因 runner `set -euo pipefail` 阻断 GRPO/DAPO/seed43——这是当前唯一未排除的执行级风险。**

## 1. raw evidence 核验

| 文件 | 核验 |
|---|---|
| `dpo_s42_train_record.json` | steps=62、best_dev_acc=0.2133、best_step=25、seconds=2876、nan=false；run log 有 `dpo s42 -> /workspace/outputs/rl_full/dpo_06b_full_s42` → **DPO s42 正常完成/退出** ✅ |
| `ppo_s42_train_log.jsonl` | **439 行，step 1→439**；最后 20 步加权 EOS=0.0125、trunc=0.9875；step439 `eos=0/trunc=1/kl≈1.09/avg_len=512`；与告警一致（reward≈0–0.75、KL≈0.6–1.4、clipfrac≈0）→ **PPO s42 退化确认**；无 NaN；**未到 500 步/无 train_record**，说明快照时仍在训练 |
| `run_rl_full_v239.log` | 150 行；含 `BC reuse`、`dpo s42 ->`、PPO 启动；**末尾为 PPO step435**；没有 `ppo s42 ->`，也没有 GRPO/DAPO s42 行 → **不能证明 PPO 已正常退出，也不能证明 runner 已进入下一 arm** |
| 追踪状态 | `git ls-files reviews/full_monitoring/20261204_0625` 仅 `dpo_s42_train_record.json`、`ppo_s42_train_log.jsonl`；**`run_rl_full_v239.log` 被 `*.log` 忽略、未入库** → runner 连续性证据不在 git（P1，见 §3） |

- full 未重启/未停止：launch tag `rl-v23.9=52badc0` 不变；VERSIONS `full.status=running` 且 launch/PID/log/out 与 `FULL_LAUNCH_20261204.md` 一致；`runs_index` 仍只有一条 `full_launch_v239_52badc0_20261204-0147`，无第二次 launch 条目。
- `VERSIONS.full` 已记录 `alert`、`protocol_deviation`、`ppo_s43_decision=diagnostic only`；`FULL_LAUNCH` 已记录 PPO s43 事前决定与 deviation（2026-12-04 06:35 前后）✅。注：`protocol_deviation` 字符串有编码异常（“PREREG ��7 stop rule”，应为 §7），P1 修正。

## 2. runner 连续性 / PPO s42 正常退出

**当前不可确认，需下一次同步以下任一证据：**

1. `run_rl_full_v239.log` 出现 `ppo s42 -> /workspace/outputs/rl_full/ppo_06b_full_s42`（说明 PPO 正常退出且 runner 继续）；
2. 随后出现 GRPO s42 的 loading/steps 或 final `grpo s42 -> ...`；
3. 或出现 `full training done`（若时序到后期）。

**若出现以下任一情况，立即按执行级异常报：**

- PPO 已到 500 步但 `ppo s42 ->` 未出现、GRPO s42 未启动（runner 可能因 PPO 非 0 退出被 `set -euo pipefail` 阻断）；
- PID 1060586 消失/日志长时间无新 step；
- GRPO/DAPO/seed43 均未在预期时间出现。

在 PPO 正常退出后，后续 arm 无共享训练状态，PPO s42 退化不会污染 GRPO/DAPO/seed43；PPO 仅自身 arm 作废。

## 3. P0/P1

### P0（当前监控必须）

1. **等 PPO s42 正常退出 + 下一 arm 启动证据**：确认 run log 有 `ppo s42 ->` 且 GRPO s42 已开始；否则按 runner 阻断告警。
2. **PPO s42 完成后补齐工件**：`ppo_06b_full_s42/train_record.json`、完整 train_log、run log tail；`runs_index` 追加 PPO arm 状态（degraded/invalid）；不得用 gate PPO 指标替代。
3. **PPO 结论排除**：s42 invalid；s43 仅 diagnostic（不替换/不挑 seed）；E 的 PPO 结果只作 appendix；primary DAPO vs GRPO 不变。
4. **raw runner log 入库**：`reviews/full_monitoring/20261204_0625/run_rl_full_v239.log` 需 `git add -f`（或等 PPO/下一 arm 完成后补带 tail）；否则“runner 连续性”无法在仓库审计。

### P1

- `VERSIONS.full.protocol_deviation` 的“§7”被写成乱码“��7”，修正编码/文本。
- `runs_index` 仍只有 gate/full_launch，无 per-arm；full 完成后统一追加 arm 完成/失败记录（含 PPO s42 degraded、PPO s43 diagnostic）。
- PPO full 后做单独诊断（KL/长度/EOS/value head/500 步不稳定），不重跑 full 500、不改 gate/primary。
- 预算按 PPO s42 实际 439+/500 步与 s43 决策更新。
- 文档中“full 未停/未重启”目前只由 launch tag/PID/单 launch 记录支持；仍应以下一 arm 启动日志闭环。

## 4. 结论

- **PPO s42 退化：确认；DPO s42 完成：确认；PPO s42 正常退出/runner 连续性：暂未确认（快照在 step439/500）。**
- **不停止/不重启 full 仍然正确**；后续独立 arm 不受 PPO 退化污染；唯一风险是 PPO 退出码导致 runner 停止，需下一次同步核 `ppo s42 ->` 与 GRPO s42 启动。
- 本轮未跑 GPU、未操作 full；task-77 保持 in_progress。

## 5. P0/ledger 修正核验（2026-12-04 06:50，commit 366690e/34b6a28/ad71b23）

### 5.1 ledger 修正：可接受

- `run_rl_full.sh:83` 已改为 `--pairs "$DATA/dpo_pairs_06b_band.jsonl"`（band 503）；`equal_token_ledger.py` 用它计算 DPO offline tokens；`VERSIONS.full.ledger_note` 记录“运行中 full 用的是旧 server snapshot（dpo_pairs_06b.jsonl 2655），结束后必须用 band 503 重算并覆盖” ✅。
- 注意：运行中的 full 不会被本地脚本改动追溯；full 结束后用修正脚本重算，旧 ledger 必须归档/标注作废，不得与新 ledger 混用（P1）。
- 残余 P1：`run_rl_full.sh:39-42` 的 BC 数据构建仍用 `dpo_pairs_06b.jsonl`（2655）生成 `bc_06b.jsonl`，而 ledger `--bc-data` 用该旧文件；full DPO 已改 band 503。需确认 BC 口径（BC 复用旧 adapter 的 token 账）并在报告中写明，避免 DPO/BC offline tokens 口径混淆。

### 5.2 deviation 起始步：当前记录仍有 P0 错误

`FULL_LAUNCH`/`VERSIONS.protocol_deviation` 写“reward step168 / EOS step170 / KL step187；PPO 超出约 250–270 步”。按 `reviews/full_monitoring/20261204_0625/ppo_s42_train_log.jsonl`（439 行）独立复算：

| 规则（PREREG §7） | 实际 |
|---|---|
| reward=0 连续≥10 步 | 首次连续窗口 **159→168**；**168 是第 10 步触发点，159 是起始步** |
| EOS=0 连续≥10 步 | 首次连续窗口 **161→170**；**170 是触发点，161 是起始步** |
| **KL>0.2**（PREREG 原文：`KL>0.2 或 NaN/Inf`，无“连续≥10”要求） | **首次单步 KL>0.2 = step64（KL 0.2294）**；step90 有 KL=3.1387 尖峰；187 只是“KL>0.2 连续10步窗口 178→187”的第10步，不是 PREREG 的首次触发 |
| 停止规则超跑步数 | 若按 PREREG 单步 KL 规则，自 **step64** 起即应停止；当前 full 继续到500，超跑约436步，不是250–270步；若只按 reward/EOS 连续10步，最早触发168/170，也超跑330–332步 |

- **结论**：168/170 若标为“触发步（第10步）”正确；标为“起始步”应写159/161。**KL 的187不符合 PREREG §7**（PREREG 无连续≥10要求）；应按 **首次 KL>0.2 step64** 记录，并可附注“持续10步窗口178→187”作为次级观察。
- 影响：当前 deviation 记录低估了协议偏离的起始时间和幅度；不改变“PPO s42 invalid、full 继续”的结论，但 **P0 记录准确性未关闭**，需修正 `FULL_LAUNCH`、`VERSIONS.protocol_deviation`，并在 full 报告中按实际 start/trigger 写。

### 5.3 raw log/runner 连续性

- `run_rl_full_v239.log` 已在 34b6a28 被 force-add 入库（`git ls-files reviews/full_monitoring/20261204_0625` 含 dpo record、ppo train_log、run log）✅。
- 快照仍只到 PPO step439/500，无 `ppo s42 ->`、无 GRPO/DAPO s42 行 → **PPO 正常退出/runner 连续性仍需下一次同步确认**（同 §2）。
- PPO s43 diagnostic-only/deviation 已记录；full 未停/未重启（launch tag/PID/单 launch 记录一致）；PPO s42 train_record 待完成后补。

## 6. 87ac066 修正核验（2026-12-04 06:34）

- `VERSIONS.full.protocol_deviation` 已改为正确表述：`reward window 159->168 (start159/trigger168)`、`EOS 161->170`、`KL>0.2 single-step first step64=0.2294 (peak step90=3.1387)`；`FULL_LAUNCH` 主 deviation 段（第68/70行）也已改正，超跑步数 436/330–332 正确 ✅。
- **但 `FULL_LAUNCH_20261204.md` 底部“P0 修正（2026-12-04 06:45）”块（第144–146行）仍是旧文本**：
  - `deviation 起始步：reward=0 连续≥10 首步 168`
  - `EOS=0 连续≥10 首步 170`
  - `KL>0.2 连续≥10 首步 187`
  这与主段/VERSIONS/PREREG 冲突（KL 是单步，首次 step64；168/170 是触发步不是起始步）。**P0 记录一致性未完全关闭**，需删除/改写该底部块，保持全文一处口径。
- 当前 Lead 报告：PPO s42 收尾中 step450，**尚无 GRPO 行**；raw evidence 快照仍到439；`ppo s42 ->`/GRPO s42 未出现 → PPO 正常退出/runner 连续性仍未确认。PPO s42 train_record 待补。
- full 未停/未重启；launch tag/PID 不变；raw log 已 tracked；ledger 修正 note 仍在（结束后按 band503 重算并覆盖）。

## 7. 59da609 最终统一核验（2026-12-04 06:38）

- `FULL_LAUNCH_20261204.md` 底部旧块已替换为与主段一致的文本（reward 窗口159→168 start/trigger；EOS 161→170；KL 单步 step64=0.2294 / step90 峰值3.1387；超跑436/330–332）；全文不再出现“KL连续10首步187”等旧误述 ✅。
- `VERSIONS.full.protocol_deviation` 与 FULL_LAUNCH 一致；**deviation 记录 P0 关闭**（只剩 P2：同一事实在 FULL_LAUNCH 主段与 P0 修正段重复出现，可后续合并）。
- full 状态（Lead 06:37 更新）：PPO s42 **step460/500，尚无 GRPO 行**；full 未停/未重启；launch tag `rl-v23.9=52badc0`、PID 1060586 未变；raw evidence 快照仍为 439 行（未更新）。
- **runner 连续性/PPO s42 正常退出仍未确认**：需等 `ppo s42 -> ...` 与 GRPO s42 行；若到500仍无 transition 或 PID/日志停止，按 runner 阻断告警。
- PPO s42 train_record/完整 train_log 待完成后补；PPO s43 diagnostic-only/deviation 已记录；ledger 结束后用 band503 重算并覆盖。

## 8. PPO s42 退出 / runner 连续性确认（2026-12-04 06:58，commit a6b732e）

- **PPO s42 已正常退出**：`run_rl_full_v239_after_ppo.log` 第191行 `ppo s42 -> /workspace/outputs/rl_full/ppo_06b_full_s42`；`ppo_s42_train_record.json` steps=500、eos_rate_last20=0.0、trunc_rate_last20=1.0、last_kl=0.7296、nan=false、seconds=15684.6；500 行 `ppo_s42_train_log_final.jsonl` 已入库 ✅。
- **runner 连续性确认**：transition 行之后紧接 transformers loading（第192–195行），与 Lead 报告“GRPO s42 已启动（train_grpo.py）”一致；**但该快照尚无 GRPO step 行**，GRPO 进度需下一次同步确认（不构成阻断）。
- **PPO 标记/账目**：`runs_index` 新增 `ppo_06b_full_s42_52badc0`（kind=arm/status=degraded/invalid、eos last20=0、trunc=1、last_kl=.7296、note=implementation unstable）；`VERSIONS.full.ppo_s42_status=completed degraded/invalid`、`grpo_s42_status=started` ✅。
- **full 未停/未重启**：launch tag `rl-v23.9=52badc0`、PID 1060586、单 launch 记录均未变；full primary GRPO/DAPO 不受影响。
- **P1（证据入库）**：`run_rl_full_v239_after_ppo.log` 已被 commit `3eeb1be`（HEAD）force-add 入库（178 行），runner transition 证据已可审计 ✅（原 P1 关闭）；剩余 P1：PPO arm 的 `runs_index` 条目建议补 `log`/`record` 路径。
- 后续：GRPO s42 步进 → DPO/GRPO/DAPO 其余 arm；PPO s43 若随 full 跑只 diagnostic；full 结束后补 PPO train_record/log（已补）、ledger band503 重算、per-arm runs_index/E-once。
