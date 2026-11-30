# 项目 2.0 4090 实验：问题与 Bug 归因总结

> 用途：复盘/评审复习。记录 P0→P1→P3→P4→P5 过程中实际踩过的坑、根因、修法与验证。
> 状态（2026-11-30 更新）：4090 P0–P5 与 A100 1.7B GRPO 已全部结束、实例已关停；最终数字见 `FINAL_RESULTS_20261130.md`。本文为过程记录。
> 环境：RTX 4090 24G（Compshare），Python 3.12，PyTorch 2.13/2.14，vLLM 0.34（独立 venv），transformers 5.24 / vLLM venv 5.22。

## 一、影响结果正确性的严重问题

### B1. P5 评测 `pass@1` 全 1.0：`verify()` 返回值被误当 bool

- **症状**：P5 第一轮所有 benchmark、所有 arm 的 pass@1 都是 1.0，明显不可能。
- **根因**：`eval_vllm.py` 写成 `oks = [bool(verify(...))]`；但 `eval_verifier.verify()` 返回的是 `(bool, normalized_gold)` 二元组。非空 tuple 恒为 `True`，所以所有答案都被判对。
- **修法**：
  ```python
  def _ok(pred, gold):
      r = verify(pred, gold)
      return bool(r[0]) if isinstance(r, tuple) else bool(r)
  ```
  并删除第一轮所有 `results/p5_*.json`，重新评测。
- **验证**：修复后 selected SFT（A2）GSM8K pass@1=0.6156，format=0.98；DPO/GRPO/BC 分数恢复正常，不再全 1。
- **教训**：验证器/打分函数必须写单测或断言；任何“全 1/全 0”先怀疑 evaluator，不要先写结论。

### B2. LiveMathBench 评测崩溃：sympy 大整数 4300 位限制

- **症状**：P5 跑到 `p3_bc_livemathbench` 时 `ValueError: Exceeds the limit (4300 digits) for integer string conversion`。
- **根因**：`math_verify`/sympy 在打印超大整数时触发 Python 3.11+ 的 int→str 安全限制。
- **修法**：在 `eval_vllm.py` 顶部加：
  ```python
  sys.set_int_max_str_digits(0)
  ```
- **验证**：BC LiveMathBench 重跑成功（pass@1=0.08，format=0.76）。
- **教训**：数学 verifier 在真实数据上可能遇到极端整数/符号，必须做 overflow 防护。

### B3. PPO 实现未验证：评测输出全空、四项全 0

- **症状**：PPO 训练 131 个有效更新步、loss 在 0 附近；评测时 vLLM/HF 输出空字符串，GSM8K/MATH-500/GSM-Symbolic/LiveMathBench 全部 pass@1=0、format=0。
- **已确认**：
  - PPO adapter 权重文件存在、无 NaN，max_abs≈0.057，与 A2/DPO/BC adapter 同量级；
  - 不是 P5 verifier bug（同一条链路 DPO/GRPO/BC 正常）；
  - 不是 vLLM LoRA 加载报错（模型能加载，输出为空/EOS）。
- **可能根因（尚未最终归因）**：
  1. PPO 在 B 组 DeepMath 上 reward 长期为 0，策略塌缩到 EOS；
  2. entropy 项/advantage 估计导致过早确定性；
  3. PPO 训练步数（有效 131 步）和 lr 1e-5 的组合不适合该数据；
  4. value head 与 token-level GAE 的实现仍需逐项复核。
- **处理**：不写成“PPO 方法失败”；明确写“**PPO 实现与冻结设计不一致、实验未验证**”（设计要求 G=4/KL=0.02；代码无 ref/KL、每 prompt 单样本）。
- **教训**：RL 的“跑通”不等于“有效”；必须检查 reward、输出长度/格式、EOS 率，而不只看 loss。

### B4. A1 全量 SFT OOM：micro-batch 4 × max_len 1024 超出 24G

- **症状**：A1 全量训练开始即 `CUDA out of memory`，显存占用 23.7GB/24GB。
- **根因**：A1 用 batch4 × grad_accum 8；C 组/训练数据响应较长，1024 max_len 下激活值远大于 smoke；4090 24G 不足。
- **修法**：所有 Phase A 配置改为 **batch_size=2 × grad_accum=16**（有效 batch 仍 32），并设 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`。
- **验证**：A1/A2/A3/A4/A6/A6′/D1 全部训练成功，A1 峰值 5.45GB，A3 5.46GB，A4 7.6GB。
- **教训**：smoke 的 batch 不代表长序列全量；先按 token 长度和 max_len 估算，不要直接沿用 smoke 配置。

### B5. Phase A 队列 `$3: unbound variable` 导致 A2 后停跑

- **症状**：A2 评测完成后队列退出，A3 没有启动；`nohup` 日志报 `scripts/run_phase_a_queue.sh: line 20: $3: unbound variable`。
- **根因**：`run_arm` 定义接收 3 个参数（`name/cfg/out`），但调用只传 2 个；`set -u` 下访问 `$3` 直接退出。
- **修法**：把 `run_arm` 改为只接收 `name/cfg`；新建 `run_phase_a_rest.sh` 从 A3 续跑；源脚本同步修复。
- **验证**：A3→A4→A6→A6′→D1 全部完成，`PHASE_A_DONE` 写入。
- **教训**：长队列脚本必须 `shellcheck`/dry-run；关键脚本加 `set -euo pipefail` 前先确认所有参数有默认值。

### B6. vLLM 初始化显存断言：其他进程释放/占用导致 profiling 失败

- **症状**：
  - `AssertionError: Initial free memory ... current free memory ...`，vLLM 启动失败；
  - 1.7B 用 `gpu_memory_utilization=0.12` 与 A3 训练并发时，`Available KV cache memory: -1.03 GiB`。
- **根因**：
  1. vLLM 初始化 profiling 期间，A2 刚好结束释放显存，前后 free memory 不一致；
  2. vLLM 启动需要预留 KV cache，0.12 在 A3 占 7GB 时不够；1.7B 需要更高比例；
  3. 一次失败后残留 `VLLM::EngineCore` 进程占用 20GB，导致后续 all-zero/无法启动。
- **修法**：
  - `enforce_eager=True`；
  - vLLM 评测/采样尽量在 **无其他训练任务** 时跑；
  - 1.7B 用 0.5–0.85 显存比例；
  - 失败后 `nvidia-smi` 查 `VLLM::EngineCore`，kill 残留进程再启动。
- **验证**：0.6B vLLM 采样/评测/pass@k 均成功；1.7B vLLM 在独立 GPU 空闲时 0.5 比例成功。
- **教训**：vLLM profiling 对“同容器其他进程释放显存”很敏感；GPU 上不要一边训练一边初始化 vLLM。

## 二、P0/数据/审计阶段的问题

### B7. `_fix_p0_audit.py` ROOT 路径写错，修复脚本找不到 `reports/P0.md`

- **症状**：脚本运行失败，找不到 `projects/reports/P0.md`。
- **根因**：脚本按“位于 scripts/ 下”写 `Path(__file__).resolve().parents[1]`，实际脚本放在项目根，`parents[1]` 指到了 `projects/`，应为项目根 `parents[0]`/`cwd`。
- **修法**：用 `Path.cwd()` 或 `parents[0]`，并加 `assert path.exists()`。
- **教训**：项目根脚本的 `parents` 索引一定先验证；路径错误会让“批量修复”静默失败。

### B8. LiveMathBench `gated=auto` 403

- **症状**：HF `opencompass/LiveMathBench` 下载 403，E 组少 En 200。
- **根因**：HF gated repo，无授权 token。
- **修法**：使用官方 **ModelScope 镜像** `opencompass/LiveMathBench`（CC-BY-4.0）；取 202412 英文 5 文件 140 + 202505/all_en 100，去重后 seed42 抽 200；E=2,519。保留 HF pin 与来源记录，不伪造。
- **教训**：gated 不是“数据不存在”；先查官方镜像/许可证，再决定是否记录 blocker。

### B9. 1.7B 权重下载停滞（HF/ModelScope）

- **症状**：HF/ModelScope 下到 2.25/3.44GB 后停滞，无 `model.safetensors`。
- **修法**：用 `curl -C -` 对 HF mirror 断点续传补齐 3,441,185,608 B；1.7B 前向通过（3.22GB/0.56s）。
- **教训**：大模型下载必须有断点续传 + size 校验；不要反复重启下载。

### B10. 旧 fallback 文件/旧 schema 污染

- **症状**：P0 早期 fallback 生成的 `contamination_word13.json`、`_download_report.json` 与权威 JSON 不一致。
- **修法**：删除旧文件；`check_contamination.py` 输出改名 `contamination_word13_recomputed.json`；DATA_CARD/P0_data 引用统一。
- **教训**：数据处理脚本升级后必须清理旧产物，否则审计会读到过期数字。

## 三、训练/评测工程问题

### B11. HF 自采样太慢、偏好对产出低 → 改 vLLM

- **症状**：`sample_pairs.py` 1000 prompts 预计 2h+，8 prompts 要 216s；A1 低正确率/格式率导致对子少。
- **修法**：写 `sample_pairs_vllm.py`；实际 5000 prompts × k=8 只花 1,232s，产出 2,655 对（format-matched），满足 2–3k 目标。
- **教训**：RL 数据生成优先 vLLM；HF generate 在采样阶段吞吐太低。

### B12. `eval_ppl.py` 读错 F 组 schema

- **症状**：F 行只有 `text` 字段，脚本按 `prompt+response` 取到空串。
- **修法**：`text = r.get("text") or (prompt+response)`；验证 ppl=12.7（4 条 smoke）。
- **教训**：数据 schema 要在脚本入口 assert 字段，不要默认所有组同构。

### B13. `run_p3p4p5.py` 未等待 vLLM 安装完成

- **症状**：Phase A 完成时 vLLM 可能还在 pip 安装，orchestrator 直接调用会失败。
- **修法**：加 `wait_vllm()`：每 30s 跑一次 `venv-vllm/bin/python -c "import vllm"`，成功再继续。
- **教训**：长流水线要显式等待依赖就绪，不要用“文件存在”判断。

### B14. P5 一次性重跑成本高 → 加 resume skip

- **症状**：P5 中途因 sympy 崩溃，重跑会重复已完成 arm。
- **修法**：`run_p5_only.py` 对已存在且有效的 `p5_*.json` 直接 SKIP；只补缺失项。
- **教训**：长时间评测要做幂等/resume，按输出文件跳过。

### B16. vLLM 不支持 DoRA：A3 评测报 `vLLM does not yet support DoRA`

- **症状**：P5 评到 `a3_dora_r16` 时 vLLM 启动/加载 adapter 失败：
  `ValueError: vLLM does not yet support DoRA.`
- **根因**：A3 是 DoRA（`use_dora=True`），vLLM 0.34 的 LoRA 加载器只支持普通 LoRA；之前 0.6B 的 DPO/GRPO/BC 都是普通 LoRA，所以没暴露。
- **修法**：
  1. 写 `scripts/merge_adapter.py`，用 PEFT `merge_and_unload()` 把 A3 DoRA 合并进 `Qwen3-0.6B-Base-ms`，输出 `/workspace/models/Qwen3-0.6B-Base-ms-a3-merged`；
  2. P5 对 A3 用 merged base、不传 `--adapter`；
  3. 其他非 DoRA 臂仍用 vLLM LoRA。
- **验证**：merged 目录 1.2GB，A3 GSM8K 评测正常启动；P5-only 续跑。
- **教训**：PEFT 方法要区分 LoRA/DoRA；vLLM 评测前先确认 adapter 类型，DoRA 先 merge 再评。

### B17. P5 重跑时旧 vLLM EngineCore 残留 20GB

- **症状**：P5 第一次失败后重跑，GPU 仍有 20.9GB 被 `VLLM::EngineCore` 占用，新 eval 报 “No available memory for the cache blocks”。
- **根因**：vLLM 子进程异常退出时 EngineCore 没被父进程回收，显存未释放；`nvidia-smi` 仍显示旧 PID。
- **修法**：`nvidia-smi` 查 PID，`kill` 残留 EngineCore，确认显存回到 ~1MiB 再启动新 eval；P5-only 前先确保 GPU 空闲。
- **教训**：vLLM 失败后必须做 GPU 清理检查，不能直接重跑。

### B18. 平台侧容器重启，kill 掉所有 nohup 任务（P5 中断）

- **症状**：P5 在 13:10（UTC）还在跑 A3 LiveMathBench；13:33 再看时 `ps` 显示容器 `START 13:33`，`run_p5_only`、watchdog 全部消失，P5 中断、`ALL_4090_EXPERIMENTS_DONE` 未写。
- **根因**：Compshare **平台侧容器重启**（主机维护/迁移/重启），不是训练脚本崩溃；容器内 `nohup` 不能跨容器重启存活。
- **修法**：
  1. 用 API `RunCompShareInstanceCommand` 重启 `run_p5_only.py`（幂等 skip 已有结果）与 watchdog；
  2. 用 `setsid` + 绝对路径 `/usr/local/miniconda3/envs/py312/bin/python` 启动，避免 API shell 退出时清理同进程组；
  3. P5 输出文件都在 `/workspace`，重启后不丢，靠 `run_p5_only` 的 SKIP 续跑。
- **验证**：`pgrep -af run_p5_only` 与 `auto_shutdown_watchdog` 均存在；P5 从 A3 LiveMathBench 继续，已有结果未重跑。
- **教训**：长实验必须有**幂等 resume + 结果落盘**；不要假设 `nohup` 跨平台重启；平台重启后先查 `ps START` 和 marker，再判断任务是否还在。

### B19. Compshare `RunCompShareInstanceCommand` 的参数/引号坑

- **症状**：
  - 用 `UHostId` 调 API 报 `request is invalid`；实际参数是 **`InstanceId`**；
  - 带单引号的复杂命令（`pgrep -af 'a|b'`、`bash -c 'source ...'`）被 API shell 解析后引号丢失，报 `eval_vllm: command not found`、`source: filename argument required`；
  - 普通命令（`echo`/`date`/`tail`）正常。
- **根因**：API 的 command 执行 shell 对引号/多行处理与本地 SSH 不同；`source` 需要 bash 交互环境，直接绝对路径 python 更稳。
- **修法**：
  - 参数用 `InstanceId`；
  - 避免引号：用 `pgrep -af run_p5_only`、直接 Python 绝对路径、简单单行；
  - 后台启动用 `setsid nohup ... &`，并验证 `pgrep`。
- **教训**：远程命令 API 不是 SSH；复杂脚本先写文件再 `bash script.sh`，不要塞多层引号。

### B20. 自动关机失败：`StopCompShareInstance` 需要 `Region=cn-bj2` + `Zone=cn-bj2-03`

- **症状**：P5 完成、`ALL_4090_EXPERIMENTS_DONE` 写入后，watchdog 调 `StopCompShareInstance` 失败：
  - 只传 `UHostId`：`ValidationException: ['the field Zone is required']`；
  - 用 client 的 `Region=cn-wlcb` + `Zone=cn-bj2-03`：`Params [Zone] not available`；
  - watchdog 退出，实例继续空转约 11 小时（直到人工发现并停止）。
- **根因**：Compshare 实例实际在 **cn-bj2 / cn-bj2-03**；SDK client 的 `Region=cn-wlcb` 是文档默认值，但 Stop 的 Zone 校验必须与 Region `cn-bj2` 匹配；只传 UHostId 又不满足必填 Zone。
- **修法**：
  ```python
  cl = Client({"region": "cn-bj2", ...})
  cl.ucompshare().stop_comp_share_instance(
      {"UHostId": id, "Zone": "cn-bj2-03"})
  ```
  watchdog / `compshare_ctl.py` 都改为 `Region=cn-bj2` + `Zone=cn-bj2-03`；成功后 state=Stopped。
- **教训**：自动关机链路要**独立演练**（先 dry-run/查 State），不能只在理论脚本里认为对；watchdog 失败必须留下告警，而不是静默退出。

### B15. SSH 连接偶发被关闭

- **症状**：多次 `Connection closed by 117.50.x.x`（服务器公网 IP 已脱敏），重连后训练/队列仍在。
- **根因**：公网 SSH 代理/网络瞬断，不是训练进程退出。
- **修法**：重试 + nohup + 状态文件；关键任务不依赖单个 SSH 会话。
- **教训**：远端长任务用 nohup/队列，SSH 断了不影响；每次重连先看进程/日志而不是重启。

## 四、P0/P1/P3/P4/P5 结果与影响（便于复习）

### P1 SFT

- A1 0.100 / A2 **0.1133**（选中）/ A3 0.1133 / A4 0.0967 / A6 0.100 / A6′ 0.0967 / D1 1.7B 0.120。
- A2/A3 同分；按 `pass@1` 规则选 A2；A3 format 略高但未改选，报告中保留 tie。

### P3

- 偏好对 2,655（format-matched）。
- DPO：331 步，loss 0.668→0.072，acc_last20 0.85。
- GRPO：250 步，reward_mean 0.2263，zero-var 0.522（DeepMath 难度高，符合预期）。
- PPO：131 有效步，训练后全 0；实现与设计不一致（无 ref/KL、每 prompt 单样本），属于**未验证**，见 B3 与 `RL_DIAGNOSIS_20261130.md`。
- BC：166 步，last loss 0.360。

### P4

- D1 1.7B 自采样 2,990 对；1.7B DPO 373 步 / 39.1min / loss 0.644→0.087 / acc_last20 0.55 / 峰值 7.82GB。

### P5（修复后有效结果，部分）

| arm | GSM8K | MATH-500 | GSM-Symbolic | LiveMathBench |
|---|---:|---:|---:|---:|
| selected SFT | 0.6156 | 0.348 | 0.578 | 0.080 |
| DPO | 0.2676 | 0.162 | 0.196 | 0.060 |
| GRPO | 0.6224 | 0.366 | 0.546 | 0.075 |
| PPO | 0 | 0 | 0 | 0 |
| BC | 0.6194 | 0.390 | 0.554 | 0.080 |

> DPO 明显低于 SFT/GRPO/BC；PPO 全 0 是**实现未验证**，不能写成“PPO 方法失败”或“方法有效”。

## 五、复盘清单 / 下次如何避免

1. **Evaluator 先单测**：`verify()` 等返回类型、空输入、全 1/全 0 必须断言。
2. **显存按 token 估算**：smoke batch 不是全量配置；长序列先小 batch，再放大。
3. **队列脚本模板化**：参数个数、`set -u`、失败退出、断点续跑。
4. **vLLM 与训练不并发**：vLLM 启动 profiling 需要稳定空闲显存；失败后清残留 EngineCore。
5. **长评测幂等**：按输出文件 skip；坏结果删除后重跑，不能混用。
6. **RL 看 reward/长度/EOS/format**：不能只看 loss；PPO 全 0 就是只看 loss 的反例，但也要先确认实现（ref/KL/G）正确。
7. **数据 schema 入口断言**：F 组 text、B 组无偏好字段等都要显式处理。
8. **来源/许可/revision 记录**：LiveMathBench 走 ModelScope 官方镜像；不伪造 gated 数据。

## 六、未完成/待查

> 2026-11-30 更新：4090 P0–P5 与 A100 1.7B GRPO 已全部结束、实例已关停；最终数字见 `FINAL_RESULTS_20261130.md` 与 `results/aggregated/`。本节保留当时的待办口径供复盘。

- **PPO 未验证根因**：实现与设计不一致（无 ref/KL、每 prompt 单样本），且 reward/entropy/EV 曲线缺失；不能作为 PPO 方法结论。
- **P5**：已完成（A6′/A2/A3/D1/1.7B DPO、pass@8、PPL、汇总均已产出，见 `results/aggregated/P1_P5_summary.md`）。
- **自动关机**：`ALL_4090_EXPERIMENTS_DONE` 已写（`artifacts/server/final/`）；4090/A100 实例均已停止（见 `results/aggregated/FINAL_ALL_RESULTS.json` 的 `status`）。
