# 最终联合评估 · auditor3 交叉确认（task-69/70/71）

- 确认人：**auditor3**（只读；**未跑 GPU、未训练、未启动 full**）
- 时间：2026-12-03 18:38（Asia/Shanghai）
- 快照：`HEAD = 82b5c41`（`docs(rl): remove vllm from RL full scope, defer pass@8`）；**HEAD 无 tag**（最后 tag `rl-v23.5` → 2f416f4）；工作区 **dirty**：`M scripts/eval_c_after_gate.sh` + 6 个 untracked reviews（含本轮 task-69/70/71 三份报告）。
- 已读并交叉核对：`audit_20261203-1840_dapo_mechanisms.md`（auditor）、`joint_review_20261203-1835_dpo_ppo_grpo_design.md`（auditor2）、`architecture_audit_20261203-1836_full_preflight_artifact.md`（architect）、`FULL_PREFLIGHT_20261203.md`、`reviews/gate_fail_20261203/`、current v2.3/PREREG、`src/train_grpo.py`/`dapo.py`/`grpo.py`/`train_dpo.py`/`train_ppo.py`、full/gate configs、runners、VERSIONS/B_band manifest、SFT 3seed 结果。
- 本次**未启动 full**；本地无 `outputs/rl_full` 结果。

---

## 0. 总判断（直接回答）

| 任务 | 结论 | 摘要 |
|---|---|---|
| **task-69 DAPO 四机制实现** | **通过（实现层面）** | 四机制均为真实代码路径，非只解析 flag；已有 gate FAIL-run 记录证明 overlong/KL=0/dapo_token_level/batch_filled 实际生效。**不得声称“四机制均有效”**；DS/token-level/clip-higher 的 LOO 贡献需 full 报告。附 P1 边界（见 §2）。 |
| **task-70 DPO/PPO/GRPO 设计** | **有条件通过** | 单方法配方基本合理；但 **DPO 用 B 全量 pairs、PPO/GRPO/DAPO 用 B_band**，跨方法比较（DPO vs PPO/GRPO）会混入 prompt 分布差异 → P0；预注册 primary/secondary 中 DPO 仅 vs SFT，不受该混杂直接影响，但报告中任何跨方法 DPO 结论必须先修/界定。附 P1（replay/best/final/PPO 500/PPO D1/B_band 范围等）。 |
| **task-71 Full Preflight** | **不通过（NOT READY）** | 同意 architect：技术配置/本地数据基本通过，但 **gate PASS 不可审计、VERSIONS/provenance 未闭环、C 14/14 证据矛盾、无 clean tag、无 final sign-off/用户授权、server-only 断言无证据**；另发现 **gate decision 路径不一致**（见 P0-2）与预算三套数字不一致。 |
| **联合结论** | **不通过（当前不得启动 full）** | task-69 实现可保留；task-70 需 P0 决策；task-71 的 P0-1~P0-7 未关闭前，`run_rl_full.sh` 不应执行；本次未启动 full（符合要求）。 |

---

## 1. 交叉核对结果（三份报告 vs 独立复核）

### 1.1 task-69（auditor）——**实现层面通过，我补充边界**

- 复核确认四机制真实路径：
  - DS：`train_grpo.py:115`（while 补采）、`:162`（`0<sum<G` 过滤）、`:163-169`（dropped/accepted 计数）；`dapo_max_attempts=4`。
  - clip-higher：`grpo.py:47-52`（非对称 clamp）、`:60-61`（clipfrac 按 low/high）；`train_grpo.py:82-84,241-243` 传参；configs gate/full `clip_low=0.2, clip_high=0.28`。
  - token-level：`train_grpo.py:227`（total_tokens）、`:246`（`weight=mask.sum()/total_tokens`）、`:247` backward；`grpo.py:51-53` 先按 token 均值再乘权重 → 数学上等于 `Σtoken_loss/N`。
  - overlong：`dapo.py:22-39`（len>max_len 线性 soft penalty，不判 EOS）；`train_grpo.py:145-157,282-283,315-316` 记录/生效。
  - KL=0：configs `kl_coef=0.0`；`grpo.py:54-57` 仅 `kl_coef>0` 时加 KL。
- gate FAIL-run 证据（`reviews/gate_fail_20261203/dapo_06b_gate_train_record.json`）：reward 0.335、zero_var 0.0125、batch_filled 1.0、overlong 248/EOS 146、dapo_token_level true、last_kl 0、nan false → 机制在真实 gate 运行中执行过，非 no-op 解析。
- **我补充的 P1 边界**（auditor 未覆盖或只部分覆盖）：
  1. **DS 有效性用 shaped reward**：`valid = 0<sum(group_rewards)<G` 使用的是 overlong 罚后的 reward；“全对但部分超长”的 group sum 仍可能 <G 且 >0 → 被当作有效 group。即 DS 过滤与 overlong 机制耦合，LOO −overlong 会同时改变 DS 接受率；报告必须写此边界。
  2. **`batch_prompts=1`**（gate/full config）使“填满 batch”退化为“填 1 个 group”；`batch_filled_rate=1.0` 不能证明论文式 batch-level DS；`dapo_max_attempts=4` 可能 underfill（代码不报错，只在 record 记 False）。
  3. `dapo.py:11-19 dynamic_sample_keep()` 在训练路径中**未被调用**（train_grpo 用内联 valid），是 dead helper/单测对象；单测不覆盖内联 DS 与 token-level 权重，建议补单测或删 helper。
  4. gate train_record 缺 `attempts`/`dropped_groups`/`dropped_groups_tokens`/`clip_low/high` 汇总（train_log 有每步值）；新 gate PASS 记录未归档（见 P0-1）。
  5. clip-higher 在 gate 上 clipfrac≈0.00095，upper 0.28 几乎不触发；token-level 相对现有 GRPO sample-level 是否真正有差异，需 LOO/full 实测，不得先验声称有效。
- 结论：**“四机制已实现”可写，“四机制均有效/显著”不可写**；与 auditor 报告一致。

### 1.2 task-70（auditor2）——**有条件通过；P0 有效，我补充范围与实现细节**

- 确认 DPO/PPO/GRPO 单方法配方：
  - DPO：`dpo_06b_gate/full.yaml` β=0.3、lr=5e-6、replay 0.3、dev 512、max_steps 100/300、best/early-stop；`train_dpo.py` 有 ref/policy 同 A2、labels mask、dev evaluate、best save。
  - PPO：`ppo_06b_full.yaml` G=4、max_steps 500、ppo_epochs 2、clip 0.2、value/entropy、kl_coef 0.02；`train_ppo.py:146` rollout eval、`:173` old logprob、`:208` train、`:233` new logprob、GAE/value loss；500 步对齐 GRPO/DAPO 2000 rollout（4×500=8×250）。
  - GRPO：`grpo_06b_full.yaml` G=8、max_steps 250、kl 0.02、clip 0.2；`train_grpo.py` group advantage + k3 KL + sample-level（dapo_token_level=false）。
  - 同 A2/同 verifier/同 E/2 seed/控制 1 seed/LOO 1 seed 与 PREREG/设计原则一致。
- **P0 交叉确认（auditor2）**：DPO full 的 pairs 来自 **B 全量**（2,655 对，`dpo_06b_full.yaml:4`），PPO/GRPO/DAPO 用 **B_band**（gate/full configs）。任何 DPO vs PPO/GRPO 的跨方法比较会混入 prompt 分布/难度；修法二选一：① pairs 过滤到 B_band（推荐）或② DPO 明确标“B 全量数据条件”的单独 baseline，不进入同分布跨方法比较。**注意**：PREREG §10.1 预注册 primary=DAPO vs GRPO、secondary=DAPO vs PPO/GRPO vs SFT/DPO vs SFT，DPO vs SFT 不受该混杂直接影响；但 full 主表若并列比较 DPO/PPO/GRPO，必须在报告中先界定，否则 P0 成立。
- **我补充的 P1（实现细节，其他报告未提）**：`a2_lora_r64` adapter dropout=0.05；`train_grpo.py:124`（policy.eval 生成）→`:215`（old_lp，eval 模式）→`:223`（policy.train）→`:230`（new_lp，train 模式，dropout 开启）；`train_ppo.py:146/173/208/233` 同样模式。old/new logprob 使用不同 dropout 状态，PPO/GRPO/DAPO 的 ratio 含 dropout 噪声，影响 clipfrac/KL/梯度。建议 logprob 前向统一 eval 模式或 RL 适配器 dropout=0，并在 full 报告注明。
- **PREREG §7 一致性**：§7:104 仍写“D1 dev pass@1 低于 SFT 基线−3”为停止条件；PPO gate D1=0.12 < 0.173−0.03=0.143。v2.3.5 只把 gate criteria 改为“PPO 不要求超 SFT”，未逐字澄清 §7。若 final sign-off/报告称 gate PASS，必须同时单列 PPO D1 并说明 §7 在 gate/PPO baseline 的适用性（P0 文档项，见 §2-8）。
- 其他 P1：DPO 30% replay 与 PPO/GRPO 配方不同、DPO best vs PPO/GRPO final、PPO 500 近似等 token、PPO D1 弱、B_band 结论限 band 内、equal-token ledger 需含 DPO 数据生成/训练 token——与 auditor2 §5 一致。

### 1.3 task-71（architect）——**同意 NOT READY；补充 gate 路径与预算**

- 复核同意 architect 的 P0-1~P0-6：
  - gate PASS 仅 `FULL_PREFLIGHT` 文字（40 checks/0 failed，16:52），仓库无 PASS 的 decision/summary/versions/records/run log；`reports/gate/`、`results/runs/runs_index.json` 不存在；FAIL 有归档、PASS 没有 → 不可审计。
  - VERSIONS：`status=pending_gate`、`git.tag=rl-v23.4`、`git.commit=""`、`dpo_pairs.sha256=null`、base revision 仍是 repo 名、sha_target 本地 `D:/`；`B_band_manifest.json` 只有本地 smoke 32 行，而 preflight 宣称 server B_band=481；A2/BC adapter 无 server sha。
  - C：`SFT_3SEED_RESULTS.md:44` 写 C 已补齐 14/14，但 `figures/sft_3seed/sft_3seed_metrics.json` 的 note 仍写“C dev missing d1 seed44”；仓库无 C JSON/marker/log（full guard 依赖该文件）。
  - 无 clean tag：HEAD 无 tag、工作区 dirty（M eval_c + 6 untracked reviews，包含三份 task 报告与本报告）。
  - final sign-off/用户 full 授权缺失。
  - server-only 断言（GPU 空闲 1MiB/0%、full 目录不存在、E marker 未触发）无 `nvidia-smi`/ls/marker 证据回传。
- **我补充的 P0**：**gate decision 路径不一致**。`eval_c_after_gate.sh`（未提交改动）默认 `GATE=/workspace/outputs/rl_fix_v235/gate_decision.json`，而 `run_rl_full.sh:5`、`run_rl_eval.sh:5`、`run_rl_loo.sh:4`、`run_rl_abstention.sh:4`、`start_full_after_c.sh:9` 默认 `/workspace/outputs/rl_fix/gate_decision.json`。若 gate 重跑使用新 RL_GATE_OUT=v235（会签建议 + C 脚本未提交默认强烈暗示），则 full/eval/LOO/abstention 会在 guard 读旧 FAIL 路径而失败（或误用旧文件）；必须统一导出/写入 v235 或更新默认并写进 preflight。`FULL_PREFLIGHT` 未覆盖此项。
- **我补充的 P1**：预算三套数字不一致——current §12 表仍 86–114→69–91（pass@8 已置 0，表未重算；按分项实为未砍 80–105、砍后 65–85）；§17/PREREG §10.6 写 61–79；`FULL_PREFLIGHT:58` 写 65–85。需统一并写入最终报告。另 `FULL_PREFLIGHT:51` 仍建议“pass@8 改 PASS8_REQUIRED”，与 v2.3.6 已删除 pass@8 矛盾（P2 文案）。
- 结论：**Full Preflight NOT READY**；技术配置/本地数据项通过（本地 D1/D2/K12/E_business/E_gsm8k/E_math500/E_gsmsymbolic/E_livemathbench/F 行数与 preflight 一致；HF-only/pass@8 移出已在 PREREG §10.6/current §17 记录；C guard/E marker/HF-only runner 存在），但 P0 未闭环。

---

## 2. 剩余 P0（full 启动/final sign-off 前必须关闭）

1. **Gate PASS 不可审计**：仓库无 PASS 的 `gate_decision.json/gate_summary.json/versions.json/四方法 train_record/run log`；`reports/gate/`、`results/runs/runs_index.json` 不存在。→ 从服务器 `RL_GATE_OUT` collector 回传入库（建议 `reviews/gate_pass_20261203/` 或 `reports/gate/`），核对 40 checks/0 failed。
2. **Gate decision 路径不一致（新发现）**：`eval_c_after_gate.sh:17`（未提交）默认 `rl_fix_v235` vs `run_rl_full/eval/loo/abstention/start_full` 默认 `rl_fix`。→ 确认 gate PASS 实际 OUT；统一 `GATE_DECISION`/export 或改默认，并在 preflight 记录；full/LOO/abstention 启动前用实际 PASS 文件 smoke guard。
3. **VERSIONS/provenance 未闭环**：tag 仍 rl-v23.4、commit 空、dpo_pairs sha null、B_band manifest 本地 32 vs server 481、A2/BC adapter 无 server sha、base/tokenizer 本地 sha_target。→ gate PASS/full 前由 collector/fill 回填当前 tag/commit、B_band 481 rows/sha、dpo_pairs 2655 sha、adapter sha、base/tokenizer server sha；status 更新。
4. **C 14/14 证据矛盾**：SFT 表 14/14 vs `sft_3seed_metrics.json` note“missing d1 seed44”；无 C JSON/marker/log。→ 提交/回传 C 结果与 marker/log，修 metrics note/重新生成图。
5. **无 clean versioned tag**：HEAD 82b5c41 未打 tag；工作区 dirty（M eval_c_after_gate.sh + 6 untracked reviews 含三份 task 报告）。→ 提交全部 v2.3.6/preflight 改动与评审，确认 clean/link PASS，打 tag（如 `rl-v23.6`）；full 只从 clean tag 启动。
6. **final sign-off / 用户 full 启动授权缺失**：`FULL_PREFLIGHT` 自述 BLOCKED；需 auditor/auditor2/architect/auditor3 一致 + 用户明确授权并记录。
7. **DPO prompt 分布 P0（task-70）**：DPO pairs B 全量 vs PPO/GRPO/DAPO B_band；跨方法 DPO 结论前必须修（pairs 过滤到 B_band）或把 DPO 降为“B 全量数据条件”的单独 baseline，不进入同分布跨方法比较。
8. **PREREG §7 与 PPO D1**：§7 D1<SFT−3 与 gate PPO D1=0.12<P<0.143 的关系需在 final sign-off/gate 报告明确（gate 诊断 vs full 停止；单列 PPO D1，不写“PPO 有效”）。
9. **server-only 断言证据**：GPU 空闲/目录不存在/E marker 未触发/BC adapter 存在等，需服务器检查日志/截图/lead 书面背书（不含凭据）。

---

## 3. 剩余 P1/P2（不阻断启动，但 full 报告/首次 run 前）

1. DAPO 机制边界：DS shaped-reward 过滤与 overlong 耦合、batch_prompts=1 使 batch fill 退化、max_attempts=4 underfill、helper `dynamic_sample_keep` 未用于训练；gate record 缺 attempts/dropped/clip 汇总；token-level/clip-higher 在 gate 低触发（须 LOO/full 判）。
2. PPO/GRPO/DAPO old/ref logprob 与 new logprob 的 dropout 状态不一致（adapter dropout=0.05）；建议 logprob 前向统一 eval 或 dropout=0，报告注明。
3. DPO 30% replay、best checkpoint vs PPO/GRPO final、300 vs 500/250 步；报告 actual tokens/steps，DPO final 可作 secondary；equal-token ledger 补 DPO 训练 token。
4. PPO 500 近似等 token、PPO D1 弱、EV 负；PPO 作为 baseline，不写“有效”；预算/实际 wall-clock 记录。
5. B_band 结论只适用 band 内；报告 zero-var/dropped/kept。
6. 预算数字统一（当前三套：§12 表 86–114/69–91、§17/PREREG 61–79、PREFLIGHT 65–85；按分项应为未砍 80–105、砍后 65–85）。
7. `FULL_PREFLIGHT:51` 的 PASS8_REQUIRED 与 v2.3.6 删除 pass@8 矛盾；改为“pass@8 不在本次 full”说明。
8. BC 复用协议核对（旧 P3 BC vs v2.3 A2+B chosen）、`run_rl_full` sed dry-run、VERSIONS base revision 不可变、`eval_c_after_gate.sh` 顶部注释 batch1 过期、三份 task 报告 untracked 需提交。
9. `run_rl_eval.sh`/`run_rl_loo.sh` 中 gate PASS 依赖、E marker、C guard 已具备；但 full 实际启动应使用 clean tag/新 OUT，且 `run_rl_eval` 的 `METHODS`/`SEEDS` 与 17-run 冻结一致需 dry-run 核对。

---

## 4. 已独立确认通过的技术项

- 本地数据行数：D1 150/D2 150/K12 200/E_business 500/E_gsm8k 1319/E_math500 500/E_gsmsymbolic 500/E_livemathbench 200/F 2000/B 5000，与 preflight 一致；E 子集 manifest/哈希此前已核。
- full/gate configs：BC/DPO/PPO/GRPO/DAPO full 存在；PPO/GRPO/DAPO B_band；DPO pairs+D1；控制 GRPO+KL0/DS control；17-run/2-seed 规则在 `EXPERIMENT_DESIGN_PRINCIPLES.md:105-123` 与 runner 一致。
- HF-only / no-pass@8：`run_rl_eval.sh` 已删 vLLM/pass@8；`run_rl_loo.sh` 已删 optional pass@8；PREREG §10.6/current §17 已记录“pass@8 移出本次 full，后续补，不写成已完成”。
- guards：`run_rl_full.sh:5-7` gate PASS guard、`:27-28` C 文件 guard、`E_EVAL_DONE` marker、`start_full_after_c.sh` C+gate 双检查；full 未启动（本地无 rl_full 输出）。
- 静态：63 py `ast.parse`、7 runner `bash -n`、`check_links.py` PASS；未跑 pytest（本机无 torch；architect 记录 212 passed 未独立复跑）。

---

## 5. 放行判定

- **full：不放行（NOT READY）**。关闭 §2 P0-1~P0-9 后，从 clean tag 启动；先确认 gate PASS 工件与 C 证据，再 final sign-off/用户授权。
- **task-69：实现层面通过**（保留；full/LOO 报告按 §3 边界写）。
- **task-70：有条件通过**（P0-7 先决策；P1 按清单写报告口径）。
- **task-71：不通过（NOT READY）**（P0-1~P0-6 + 路径/预算补充）。
- 联合结论：**不通过（当前不得启动 full）**；本次未启动 full、未跑 GPU。

---

## 6. 限制

1. 只读本地快照（HEAD 82b5c41，untagged；工作区 dirty，6 份 task 报告 untracked）；未跑 GPU/训练/gate/full。
2. **未独立运行 pytest**（本机 Python 无 torch）；静态检查与代码审阅替代；architect 记录 212 passed，未复跑。
3. 服务器 `/workspace` 不可达：gate PASS 工件、C JSON/marker、server B_band=481、DPO pairs=2655、adapter sha、GPU 空闲等只能依据 `FULL_PREFLIGHT` 文本；这正是 P0-1/2/3/9 所在。
4. 本报告只新增本文件，不修改项目代码/配置/数据。
