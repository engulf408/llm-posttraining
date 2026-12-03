# v2.3.8 EOS 修订最终复核更新（tag rl-v23.8 / 5f6c256）— auditor3 / task-78

- 确认人：**auditor3（task-78 持续角色）**；只读、未跑 GPU、未启动 full、未重跑 gate/C。
- 时间：2026-12-03 22:42（Asia/Shanghai）
- 快照：`HEAD = 5f6c256`（`chore(rl): pin v2.3.8 tag/commit contract`）；**tag `rl-v23.8` = 5f6c256**（annotated；`git tag --points-at HEAD` 已确认）；worktree clean；canonical `reports/gate/` 为空；v2.3.7 FAIL 已归档 `reviews/gate_v237_fail_20261203/`；**full 未启动**。
- 本报告是对 `audit_20261203-2240_v238_eos_final_auditor3.md` 的收尾更新（该报告快照在 db5f56f，未含 7bfe04f/5f6c256 的冻结与 contract pin）。

## 0. 结论

> **有条件通过（修订本身通过；tag 已建立；仅 1 个证据入库 P0 + 若干 P1）。**
> 诊断/统计、三方法对称 last20、阈值不降、FAIL 归档、失败语义、文档三方法一致、contract tag/commit pin 均已独立核验通过。**剩余 P0：v2.3.7 原始 gate log 仍未入库（被 `*.log` ignore；amendment 声称已归档）**。该文件本地存在，不影响 gate 重跑启动，但 final sign-off 前必须 force-add 或记录明确的 ignore 决策；v2.3.8 重跑 log 同理。
> 其余为 P1（BOM、40→46 checks 文案、tag/source commit 映射说明、VERSIONS/runs_index 事后更新）。full 仍未启动。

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
- 注意（P1）：`rl-v23.8` tag 指向 `5f6c256`，而 gate/cversions 记录 `commit=7bfe04f`（父 commit，source amendment）；5f6c256 只改 contract/VERSIONS/评审文件，不含训练逻辑。报告/最终工件应明确“gate source commit=7bfe04f, release tag commit=5f6c256”，避免再次出现“tag 与 commit 不一致”审计争议；若严格要求，也可把 gate versions 也记 tag commit 并在 note 说明。

### 1.3 代码/check count 复核（db5f56f 已核，本轮无变化）

- `check_gate.py`：GRPO/PPO/DAPO 均 `*:eos_last20>0.05` 硬判据 + `*:eos_last_step`/`*:trunc_last20` 诊断；其他判据保留。
- `train_grpo.py`：`valid_samples` 存在（accepted 数），DAPO 复用；`train_ppo.py` `samples=4`；加权 last20 可正常计算。
- CPU 合成测试：v2.3.7 归档 summary 补 last20 后 → PASS **46 checks**；PPO last20=0.04 → FAIL 仅 `ppo:eos_last20>0.05`。
- 真实值复核：从归档 PPO train_log 复算 all=0.46875、last20=0.4000、last10=0.3750、last5=0.3000，与 amendment 完全一致。
- 结论：修订实现真实、语义正确；PPO 仍只可写“弱 baseline/trunc 高”（D1 .1667<SFT .1733、format .4933）。

## 2. 剩余 P0（final sign-off / 重跑前）

1. **v2.3.7 原始 gate log 未入库**：`reviews/gate_v237_fail_20261203/run_rl_gate_v237.log`（38KB）本地存在，但 `git check-ignore` 命中根 `.gitignore:*.log`，`git ls-files` 不含；amendment §2.5 宣称已归档。需 force-add（推荐，small file）或在 amendment/INDEX 明确“log 本地保留、不入 git”的决策；v2.3.8 重跑 log 同样处理。FAIL decision/summary/versions/records/PPO train_log 已入库，仅缺原始 log。

## 3. P1（不阻断 gate 重跑，但 final 报告前）

1. `run_rl_gate.sh`/`run_rl_full.sh` 开头被 5f6c256 引入了 UTF-8 BOM（`EF BB BF`）。`bash -n` 能通过、`bash scripts/...` 可运行，但若直接 `./scripts/run_rl_gate.sh` 由内核执行 shebang 会失败；建议下一次提交去掉 BOM 或明确只以 `bash scripts/...` 启动。
2. 检查数已从 40→**46**（3 EOS 硬判据 + 6 诊断）；`FULL_PREFLIGHT_FINAL` 仍写 `checks=40`，需在 gate PASS 后同步为 46（或注明按版本）。
3. tag/commit 映射：见 §1.2 注意；final 报告写清 7bfe04f（source amendment）与 5f6c256（release tag）关系。
4. gate PASS 后更新 `VERSIONS.status/tag/commit`、canonical `reports/gate/`（新 46-check 工件）、`runs_index`；保留 v2.3.7 FAIL archive 与 v2.3.6 old PASS archive；旧 PASS 不得放回 canonical。
5. `eos_count_total/trunc_count_total` 当前用 `round(rate*samples)` 反推（PPO 4/GRPO DAPO 8 样本下可精确，但建议以后直接累计整数 count）；报告附样本数与 Wilson/Clopper–Pearson CI；PPO trunc/avg_len 在 full 报告列。
6. 工作区 clean、tag 已建；本报告为 untracked 新增（doc-maintainer 放入 `reviews/final/` 即可）；tag rl-v23.8 不含本报告不影响 gate。

## 4. 最终判定与顺序

- **修订：通过（有条件）。** 条件仅剩“raw gate log 入库/决策 + P1 文案”；核心科学/统计/实现/失败语义均已核。
- **gate 重跑**：可在强制归档 raw log 后启动（clean tag rl-v23.8，服务器 checkout 该 tag；`GATE_TAG=rl-v23.8`、`GATE_COMMIT=7bfe04f`；只重跑一次完整四方法，不部分、不拼接）；重跑后我核新 gate 工件（46 checks、三方法 last20、versions/contract、旧 FAIL 归档、VERSIONS/runs_index）。
- **full：未启动**；gate PASS + final sign-off + 用户授权后才允许。
- task-78 保持 in_progress。
