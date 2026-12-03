# v2.3.8 EOS 修订最终复核更新（tag rl-v23.8 / 42a69dc）— auditor3 / task-78

- 确认人：**auditor3（task-78 持续角色）**；只读、未跑 GPU、未启动 full、未重跑 gate/C。
- 时间：2026-12-03 22:40（Asia/Shanghai）
- 快照：`HEAD = 9d32129`（docs/reviews；worktree clean）；**tag `rl-v23.8` = `42a69dc`（release；已从 5f6c256 移到 release commit，含 raw log/BOM 修复）**；canonical `reports/gate/` 为空；v2.3.7 FAIL 已归档；**gate v2.3.8 已启动（Lead 报 GATE_PID=1022655，GATE_COMMIT=7bfe04f/GATE_TAG=rl-v23.8，运行中；本角色无法本地核 PID）；full 未启动**。
- 本报告是对 `audit_20261203-2240_v238_eos_final_auditor3.md` 的收尾更新（该报告快照在 db5f56f，未含 7bfe04f/5f6c256/4ac9bd4/42a69dc 的冻结、contract pin、日志入库、BOM/ tag release）。

## 0. 结论

> **通过（附 P1；修订本身通过；gate 已在运行）。**
> 诊断/统计、三方法对称 last20、阈值不降、FAIL 归档、失败语义、文档三方法一致、contract tag/commit pin、raw log 入库、BOM 去除均已独立核验通过。**原 P0 全部关闭**：v2.3.7/v2.3.6 原始 log 由 `4ac9bd4` force-add；BOM 由 `42a69dc` 去掉；tag `rl-v23.8` 已移到 release commit `42a69dc`。剩余仅 P1（初始 v2.3.5 FAIL log 仍未跟踪、40→46 checks 文案、tag/source commit 映射、VERSIONS/runs_index 事后更新、eos count 取整/CI）。**gate 运行中；full 仍未启动。**
> 待 gate 产物到位后需核：46 checks（非 48；见 §3）、三方法 eos_last20、versions tag/commit/pairs/B_band、contract 接受新 PASS、runs_index/VERSIONS、旧 FAIL/PASS archive；若 gate FAIL，full 继续阻断，不得无新会签改判据。

## 1. 本轮新增变更的独立核验

### 1.1 文档冻结（7bfe04f）

- `PREREG §10.9`、`FROZEN` v2.3.8 条目、`current v2.3 §20` 已从 PPO-only 更新为 **GRPO/PPO/DAPO 三方法统一 last20**：
  - 硬判据 `*:eos_last20 > 0.05`（阈值 0.05 不降）；last-step/trunc 仅诊断；
  - `train_ppo`/`train_grpo` 均记录 `eos_count_total/trunc_count_total/samples_total/eos_rate_mean/eos_rate_last20/trunc_rate_last20`；
  - 失败语义：若 last20 仍 ≤0.05，gate=FAIL、不启动 full、不改成 PPO diagnostic 放行、不做 DAPO 单独绕过；保留 FAIL、只重跑一次完整四方法 gate。
- 结论：我 2240 报告的 P0-1（文档 PPO-only）**关闭**；标题仍可写 PPO EOS（P2 文案），正文已一致。

### 1.2 contract tag/commit pin（5f6c256）

- `run_rl_gate.sh`：`GATE_TAG=rl-v23.8`、`GATE_COMMIT=7bfe04f`（source amendment commit）；
- `run_rl_full.sh`：contract `--tag GATE_TAG_EXPECTED=rl-v23.8`、`--commit GATE_COMMIT_EXPECTED=7bfe04f`；
- `VERSIONS_MANIFEST`：`status=gate_rerun_ready`、`git={commit:7bfe04f, tag:rl-v23.8, note:"source amendment commit; release tag rl-v23.8"}`、DPO band 503/sha0866。
- **CPU contract 测试**：
  - 对归档 v2.3.7 versions（tag=rl-v23.7/commit=9d1bec6）运行当前 contract → **FAIL**（decision/tag/commit 不匹配）；
  - 合成本轮 v2.3.8 versions（tag=rl-v23.8/commit=7bfe04f/pairs 0866/B_band 04c8）+ PASS decision → **GATE_CONTRACT_PASS**；
  - 结论：P0-2（contract 默认未更新）**关闭**；gate PASS 后 full guard 可接受新 PASS、拒绝旧 v2.3.7/v2.3.6 PASS。
- 注意（P1）：`rl-v23.8` tag 现指向 **42a69dc**（release，含 4ac9bd4 raw log、42a69dc BOM 修复与 5f6c256 contract pin），而 gate/versions 记录 `commit=7bfe04f`（source amendment）。最终报告应明确“gate source commit=7bfe04f / release tag commit=42a69dc”；两者的差异仅为 docs/log/contract 元数据与评测脚本 BOM，不含训练逻辑。这样才能避免再次出现“tag 与 commit 不一致”的审计争议。

### 1.3 代码/check count 复核（db5f56f 已核，本轮无变化）

- `check_gate.py`：GRPO/PPO/DAPO 均 `*:eos_last20>0.05` 硬判据 + `*:eos_last_step`/`*:trunc_last20` 诊断；其他判据保留。
- `train_grpo.py`：`valid_samples` 存在（accepted 数），DAPO 复用；`train_ppo.py` `samples=4`；加权 last20 可正常计算。
- CPU 合成测试：v2.3.7 归档 summary 补 last20 后 → PASS **46 checks**；PPO last20=0.04 → FAIL 仅 `ppo:eos_last20>0.05`。
- 真实值复核：从归档 PPO train_log 复算 all=0.46875、last20=0.4000、last10=0.3750、last5=0.3000，与 amendment 完全一致。
- 结论：修订实现真实、语义正确；PPO 仍只可写“弱 baseline/trunc 高”（D1 .1667<SFT .1733、format .4933）。

## 2. 原 P0 关闭记录

1. **v2.3.7 原始 gate log（已关闭，4ac9bd4）**：`reviews/gate_v237_fail_20261203/run_rl_gate_v237.log`（785 行）与 `reports/archive/gate_v236/run_rl_gate.log`（814 行）已 force-add 并 commit；`git ls-files` 已确认跟踪。amendment §2.5 的归档声明现在成立。
   - 注意：2026-12-03 首次 gate FAIL（v2.3.5）的 `reviews/gate_fail_20261203/run_rl_gate.log` 仍未跟踪（P1，见 §3-1）；gate 重跑不依赖它，但最终审计链建议一并 force-add 或记录 ignore 决策。

## 3. P1（不阻断 gate 重跑，但 final 报告前）

1. **初始 v2.3.5 FAIL 原始 log 仍未跟踪**：`reviews/gate_fail_20261203/run_rl_gate.log`（约 33KB）本地存在，但被 `*.log` ignore、`git ls-files` 无记录；v2.3.7/v2.3.6 的 log 已由 4ac9bd4 跟踪，建议对初始 FAIL log 一并 force-add 或记录 ignore 决策（S 级历史证据一致性）。
2. **BOM（已关闭，42a69dc）**：`run_rl_gate.sh`/`run_rl_full.sh` 原被 5f6c256 写入 UTF-8 BOM；42a69dc 已去掉，实测首字节 `#!/usr/b`，`bash -n` 通过；tag rl-v23.8 已移到含该修复的 42a69dc。
3. **初始 v2.3.5 FAIL 原始 log（P1，仍开放）**：`reviews/gate_fail_20261203/run_rl_gate.log`（约 33KB）本地存在，但被 `*.log` ignore、`git ls-files` 无记录；v2.3.7/v2.3.6 log 已由 4ac9bd4 跟踪，建议对初始 FAIL log 一并 force-add 或记录 ignore 决策（S 级历史证据一致性）。
4. 检查数：代码当前为 **46 checks**（CPU 合成：3 EOS 硬判据 + 6 诊断，其余 37 项），Lead 提到“48 检查/46 checks”，**以 gate_decision 实际为准**；若是 48，需先解释多出的 2 项再放行。`FULL_PREFLIGHT_FINAL` 仍写 40，需在 PASS 后同步。
5. tag/commit 映射（P1）：`rl-v23.8` tag 现指向 **42a69dc**（release，含 raw log/BOM），但 `VERSIONS.git.commit=7bfe04f`（source amendment）、`run_rl_gate GATE_COMMIT=7bfe04f`、full contract 期望 commit=7bfe04f。最终报告需写清“gate source commit=7bfe04f / release tag commit=42a69dc”，并说明两者差异仅 docs/logs/contract 元数据（无训练逻辑）。
6. gate PASS 后更新 `VERSIONS.status/tag/commit`、canonical `reports/gate/`（46-check 工件）、`runs_index`；保留 v2.3.7 FAIL archive 与 v2.3.6 old PASS archive；旧 PASS 不得放回 canonical。
7. `eos_count_total/trunc_count_total` 当前用 `round(rate*samples)` 反推（PPO 4/GRPO DAPO 8 样本下可精确，但建议以后直接累计整数 count）；报告附样本数与 Wilson/Clopper–Pearson CI；PPO trunc/avg_len 在 full 报告列。
8. 工作区 clean、tag 已建；本报告为 untracked 新增（doc-maintainer 放入 `reviews/final/` 即可）；tag rl-v23.8 不含本报告不影响 gate。

## 4. 最终判定与顺序

- **修订：通过（有条件）。** 条件仅剩“raw gate log 入库/决策 + P1 文案”；核心科学/统计/实现/失败语义均已核。
- **gate**：已启动（Lead 报 `GATE_PID=1022655`，服务器运行中；本角色无法本地核 PID，未启动 full）；**full 未启动**。gate 产物到位后我核（46 checks、三方法 last20、versions/contract、旧 FAIL 归档、VERSIONS/runs_index）。
- **full：未启动**；gate PASS + final sign-off + 用户授权后才允许。
- task-78 保持 in_progress。
