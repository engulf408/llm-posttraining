# v2.3.8 EOS 修订（db5f56f）独立二次确认 — auditor3 / task-78

- 确认人：**auditor3（持续角色 task-78）**；只读、未跑 GPU、未训练、未启动 full、未重跑 gate/C。
- 时间：2026-12-03 22:40（Asia/Shanghai）
- 快照：`HEAD = db5f56f`（`fix(rl): unify EOS last20 gate and archive v237 FAIL`）；worktree clean；tag 仍 `rl-v23.7`（尚未打 v2.3.8）；canonical `reports/gate/` 为空；v2.3.7 FAIL 已归档 `reviews/gate_v237_fail_20261203/`；**full 未启动**。
- 对象：`db5f56f` 全部改动（check_gate/train_ppo/train_grpo、amendment v2.3.8、v2.3.7 FAIL archive、PREREG/FROZEN/current 文档）、`reviews/final/ppo_eos_diagnosis_20261203.md`、auditor2 会签、auditor/architect 报告。

> **结论：有条件通过。**
> 诊断、聚合口径、三方法对称、FAIL 归档、失败语义均通过独立核验；修订本身可接受。但 **tag v2.3.8 + 重跑 gate 前必须关闭 3 个零 GPU 的 P0：① 冻结文档仍写 PPO-only（与三方法实现不一致）；② gate→full contract 的 tag/commit 默认仍为 rl-v23.7/9d1bec6（v2.3.8 新 PASS 会被 full guard 拒绝）；③ v2.3.7 原始 gate log 被 `*.log` ignore、未入库（amendment 声称已归档）。** 三个修完即可 tag+重跑；full 仍未启动。

---

## 1. 诊断独立核验：**成立**

### 1.1 机械原因（代码层）

- `check_gate.py`（v2.3.7 版）PPO 硬判据是 `last_eos_rate > 0.05`；`last_eos_rate` 来自 `train_ppo.py` **最后一个 training step 的 4 条 rollout**（`batch_prompts=1`、`group_size=4`；`rec["samples"]=len(samples)`；`recs[-1]["eos_rate"]`）。
- 4 样本二项噪声：p=0.5 时 4/4 全截断概率 6.25%；p=0.1 时 65.6%。诊断/会签的统计陈述正确；我另用本地 smoke records（`outputs/rl_smoke/{ppo,grpo}/train_record.json` 的 `last_eos_rate=0`）旁证 last-step 0 是常见噪声。

### 1.2 v2.3.7 FAIL 原始证据（现已归档，我已独立复核）

`reviews/gate_v237_fail_20261203/`（已提交、共 8 个文件）：

| 证据 | 我核到的值 |
|---|---|
| `gate_decision.json` | **FAIL**，40 checks，唯一失败 `ppo:eos>0.05`，actual=0.0 |
| `gate_summary.json` D1 | SFT 0.1733 / DPO 0.2067 / GRPO 0.2333 / **PPO 0.1667** / DAPO 0.1933 |
| PPO record | last_eos=0.0、trunc=1.0、reward=0.29375、value_loss_reduction≈0.697、nan=false |
| `versions.json` | tag=`rl-v23.7`、commit=`9d1bec6`、git_dirty=0、pairs sha=`086627fa…`（band） |
| PPO train log | 40 行；每 step samples=4 |

### 1.3 聚合值独立复算（与 amendment §2.3 完全一致）

我用归档的 `ppo_06b_gate_train_log.jsonl` 独立复算（按 samples 加权）：

```text
all 40 steps : 160 samples, eos_count≈75, eos_mean=0.46875
last 20      :  80 samples, eos_mean=0.4000
last 10      :  40 samples, eos_mean=0.3750
last 5       :  20 samples, eos_mean=0.3000
```

结论：**若按 last20 聚合，v2.3.7 的 PPO EOS=0.40 > 0.05，原 FAIL 的直接原因确为 last-step 噪声**（不是 PPO 全程没有 EOS，也不是 tokenizer 配置错误）。
边界：PPO D1 0.1667 < SFT 0.1733、format 0.4933、trunc 高 → 即使修订后 gate PASS，PPO 只能写“弱 baseline/链路通过”，不得写“PPO 有效/优于 SFT”。

---

## 2. 修订独立核验：**实现/口径通过**

### 2.1 代码（db5f56f）

- `check_gate.py`：GRPO/PPO/DAPO 三方法统一为
  - 硬判据 `*:eos_last20 > 0.05`（阈值不降）；
  - `*:eos_last_step_diagnostic`、`*:trunc_last20_diagnostic`，pass=True 仅记录；
  - 其他 reward/zero-var/KL/clipfrac/NaN/DAPO 机制/DPO dev 检查保留。
- `train_ppo.py`：新增 `eos_count_total/samples_total/eos_rate_mean/eos_rate_last20/trunc_rate_last20`（PPO 每 step samples=4）。
- `train_grpo.py`：新增同名字段；`log_rows` 有 `valid_samples`（accepted 数），DAPO 复用 train_grpo，故 GRPO/DAPO 的 last20 可以正常计算（PPO 的 `samples` 字段也已在）——**不存在“samples 缺失导致 last20=None”的实现 bug**。
- **CPU 独立测试**（不改仓库）：
  - 用 v2.3.7 归档 gate_summary 补 `eos_rate_last20` 后跑当前 `check_gate.py` → **decision PASS，46 checks，0 failed**；新增 9 个 EOS 相关检查（3 硬 + 6 诊断）全部按预期出现；
  - 把 PPO `eos_rate_last20` 改为 0.04 → **decision FAIL，唯一失败 `ppo:eos_last20>0.05`**。语义与“失败仍拒绝 full”一致。
  - 检查数由 40 变为 **46**（3 个旧 EOS check 替换 + 6 个新诊断），preflight/报告需同步这个数字（见 P1）。

### 2.2 Amendment/归档/失败语义

- `GATE_CRITERIA_AMENDMENT_V238.md` 已更新为 **三方法统一 last20**、阈值 0.05 不变、实际聚合值、last-step/trunc 诊断、保留其他判据；
- v2.3.7 FAIL 证据已归档并提交（decision/summary/versions/四 records/PPO train_log）；
- 失败语义已明确：last20 仍 FAIL → **gate=FAIL、不启动 full、不改成 PPO diagnostic 放行、不做 DAPO 单独绕过**；保留原始 FAIL；只重跑一次完整四方法 gate，禁止只重跑 PPO/拼接旧结果；
- 方向符合 auditor2（last-K，K=20 在其 10–20 建议内；不用全 40 mean）与 auditor 2235 会签；跨方法对称性也满足。
- 未发现凭据泄漏：此前工作区出现的 `_archive_v237fail.py`（含服务器连接信息）已删除且未进入 git 历史；建议继续保持不入库。

---

## 3. tag v2.3.8 + 重跑 gate 前必须关闭的 P0

1. **冻结文档仍写 PPO-only，与三方法实现不一致**
   - 当前 `PREREG §10.9`、`current v2.3 §20`、`FROZEN` 的 v2.3.8 条目均只写 `ppo:eos_last20`/`train_ppo`；实际代码与 amendment 是 **GRPO/PPO/DAPO 三方法统一**。
   - tag v2.3.8 之前必须把三处同步为：“GRPO/PPO/DAPO 统一 `*:eos_last20>0.05`，last-step/trunc 仅诊断，阈值 0.05 不变，60/80/160 样本口径，46 checks”，并写明 v2.3.7 FAIL 已归档、失败仍拒绝 full；否则冻结协议与实现不一致。
2. **gate→full contract 的 tag/commit 默认未更新**
   - 当前 `run_rl_gate.sh` 默认 `GATE_TAG=rl-v23.7、GATE_COMMIT=9d1bec6`；`run_rl_full.sh` contract 期望默认同为 `rl-v23.7/9d1bec6`。
   - 若 tag `rl-v23.8` 后重跑 gate 并以 `GATE_TAG=rl-v23.8/新 commit` 写入 versions，**full guard 仍按默认期望 rl-v23.7/9d1bec6 → 新 PASS 会被拒绝**（与上次 afef893 修复的同类问题）。
   - tag/重跑前需：更新两处默认值或改为从 gate versions 读取/显式 env；并用合成 rl-v23.8 versions 测试 contract 能接受新 PASS、拒绝 v2.3.7/v2.3.6 旧 PASS；`VERSIONS_MANIFEST` 在 tag 后更新 status/commit/tag（当前仍是 `gate_rerun_in_progress/rl-v23.7`）。
3. **v2.3.7 原始 gate log 未入库**
   - `reviews/gate_v237_fail_20261203/run_rl_gate_v237.log`（38KB）本地存在，但被根 `.gitignore` 的 `*.log` 忽略，`git ls-files` 不含；amendment §2.5 却宣称已归档。
   - tag 前需 force-add（或明确记录 ignore 决策）；同时 v2.3.8 重跑 log 也按同样方式归档。FAIL decision/records 已入库，但原始日志缺失会使“FAIL→修订”审计链不完整。
4. （随 tag）clean tag + 冻结：当前 HEAD db5f56f 尚无 v2.3.8 tag；修完 1–3 后在 clean tree 打 tag，再从 tag 重跑一次完整四方法 gate；禁止只跑 PPO；PASS 后才 final sign-off/用户授权，再 full。

**P1（不阻断 tag，但 full 报告前）：** 检查数 40→46 需同步 `CURRENT_STATUS`/`FULL_PREFLIGHT_FINAL`（当前仍写 40 checks）；`eos_count_total` 用 `round(rate*samples)` 反推（建议直接记整数 eos_count）；报告应附 Wilson/Clopper–Pearson CI 与样本数；PPO trunc/avg_len 在 full 报告列；v2.3.8 重跑后更新 VERSIONS/runs_index/canonical gate 并保留 v2.3.7 FAIL archive。

---

## 4. 同行意见与我的差异

- **auditor2**：诊断/统计正确，要求 last-K（K=10–20）而非全 40 mean；当前 K=20 满足。其“若仍 FAIL 标记 PPO unstable”在 v2.3.8 amendment 中已被改为 **gate FAIL/不启动 full/不绕过**，符合 PREREG §6，无异议。
- **auditor 2235**：诊断成立、方向可接受、要求先冻结/保留 FAIL/只重跑一次；已被 db5f56f 大部分落实；我确认其 P0 关闭，剩余 docs/contract/log 三项。
- **architect 2236**：指出 PPO-only 不对称、FAIL 归档、版本链/contract、失败语义；db5f56f 已修对称/归档/失败语义；版本链 contract 与 docs 仍是剩余项。
- 我的前一份 2238 报告指出“仅 PPO 改变/实际 last20 值缺失/§4 语义”等，db5f56f 已解决（对称、实际值 .4 复算、失败语义 global FAIL）；本报告为其最终确认版。

---

## 5. 限制

1. 只读；未跑 GPU/训练/gate/full；CPU only（合成 check_gate 测试）。
2. 本机无法独立运行 v2.3.7 训练日志之外的服务器产物；FAIL 归档已提供 decision/records/PPO log，其他方法无 train_log，last20 只能待重跑验证（GRPO/DAPO v2.3.7 的 last20 未在本归档中提供）。
3. 未独立运行 pytest（本机无 torch）；`check_gate.py` 语法/合成测试通过，`train_grpo`/`train_ppo` 静态审阅。
4. 本报告只新增本文件；task-78 保持 in_progress，full 未启动。
