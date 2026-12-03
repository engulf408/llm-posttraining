# 项目 2.0：Qwen3 0.6B/1.7B 数学推理后训练（project2-posttrain）

> **状态（2026-12-03）**：项目 2 SFT 多 seed 完成；RL v2.3.7 gate 重跑中；**full 未启动**。
> 当前入口：`reports/CURRENT_STATUS.md`；当前方案：`docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`。
> 数据：OT3 / DeepMath / MATH / GSM8K / GSM-Symbolic / LiveMathBench；题级互斥切分 + verifier；详见 `data/DATA_CARD.md`。
> **旧批次结果（2026-11-30）**：`reports/archive/FINAL_RESULTS_20261130.md`（仅历史，不是当前 RL 结论）。
> 当前 SFT 结果：`reports/SFT_3SEED_RESULTS.md`；RL 预注册：`reports/PREREGISTRATION_RL_20261202.md`。

---

## 1. 项目定位与边界

- **RQ1**：0.6B 上 PEFT 选型（LoRA r16/r64/DoRA/QLoRA + 数据对照 A6/A6′）；
- **RQ2**：0.6B 上 DPO / GRPO / PPO + BC 归因（规则 reward、可验证数学任务）；
- **RQ3**：1.7B 上 DPO（self-sampled offline）vs GRPO（on-policy）的规模观察；
- **定位**：**工程选型 + 证据链 + 失败分析**；不宣称新方法/排名/可外推；PPO 与 DPO 的负结果如实写。
- 学生边界：仅标准 PEFT + 标准 RLHF（DPO/PPO/GRPO），不做变体、不训练 RM、不微调 judge；Phase C（RLAIF）为 Tier-2，**未执行**。

## 2. 旧批次关键结果（2026-11-30，仅历史）

| 实验臂 | GSM8K (1319) | MATH-500 (500) | GSM-Symbolic (500) | LiveMathBench (200) |
|---|---:|---:|---:|---:|
| 选中 SFT（A2 LoRA r64，0.6B） | 0.6156 | 0.348 | 0.578 | 0.080 |
| GRPO 0.6B | **0.6224** | 0.366 | 0.546 | 0.075 |
| DPO 0.6B | 0.2676 | 0.162 | 0.196 | 0.060 |
| PPO 0.6B | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| BC 0.6B | 0.6194 | 0.390 | 0.554 | 0.080 |
| D1 SFT（1.7B） | **0.7862** | 0.484 | **0.772** | **0.105** |
| P4 1.7B DPO | 0.4261 | 0.250 | 0.386 | 0.045 |
| **1.7B GRPO（A100）** | 0.7703 | **0.526** | — | — |

- pass@8（GSM8K/MATH-500）：SFT 0.8461/0.558；GRPO 0.6B **0.8560/0.598**；DPO 0.5830/0.408；PPO 0.00076/0.002。
- 1.7B GRPO：250 步 / 7330.6s≈2.04h / peak 7.57GB / reward_mean 0.231 / zero_var 0.468。
- **结论边界**：PPO 全 0=**实现未按设计验证**（无 ref/KL、每 prompt 单样本 vs G=4/KL=0.02），不能写成 PPO 方法失败；DPO 在 0.6B/1.7B 都明显低于 SFT；GRPO 与 SFT/BC 接近（pass@8 略高），1.7B GRPO 为混合结果（MATH-500↑、GSM8K↓）。**不写 SOTA/规模有效/方法排名**。

## 3. 目录与职责

```
projects/project2-posttrain/
├── README.md            # 本文件（总入口）
├── requirements.txt     # 依赖/环境说明（本地 CPU / 服务器 / vLLM 三组）
├── configs/             # 实验配置（local/ 本机；server/{phase_a,p3,p4,tuning}/ 服务器 /workspace 路径）
│   └── README.md        # 配置与路径约定
├── src/                 # 核心库：模型加载/训练(DPO/GRPO/PPO/SFT)/损失/verifier/N1/评测
├── scripts/             # 数据准备、切分、采样、评测、服务器编排、聚合
├── tests/               # CPU 单测（losses / n1 / splits / verifiers）
├── data/                # DATA_CARD + fixtures/（入库小样本）+ raw/、processed/（不入库）
├── outputs/             # 本地训练产物（不入库）
├── results/
│   ├── aggregated/      # 入库证据：FINAL_ALL_RESULTS / final_summary / P1_P5_summary / tuning_plan / a100/
│   ├── raw/README.md    # 服务器原始 preds/大 JSON 说明（不入库）
│   ├── local/           # 本地调试指标（不入库）
│   └── smoke/           # P0 本地冒烟结果（历史证据）
├── reports/             # 核心报告 + 图表 + 索引
│   ├── INDEX.md         # 报告/图表/证据索引（先看这个）
│   ├── FINAL_RESULTS_20261130.md
│   ├── P0*.md / BUGS_AND_LESSONS.md / LOCAL_DEBUG.md / ALL_4090_EXPERIMENTS_DONE.json
│   └── figures/         # ★ 5 张结果图
├── archive/             # 历史审计/旧资料（只读）
└── artifacts/           # MANIFEST.md + local/（小结果）+ server/（服务器原始大件，不入库）
```

- **证据分层**：`results/aggregated/` = 入库的可审计数字；`results/raw/`（服务器原始件）与 `artifacts/server/`（adapter/大 JSON）**不入库**，清单见 `artifacts/MANIFEST.md`。
- **报告索引**：`reports/INDEX.md`（P0/P1–P5/最终结果/图表/运维的映射）；结果图见 `reports/figures/`。
- **项目级审计**：`archive/audits/`（37 份历史评审；正文未改，仅归档）。

## 4. 复现（本地 CPU 可跑的部分）

```powershell
cd projects/project2-posttrain
# 1) 依赖：见 requirements.txt（本地只跑测试/数据准备不需要 GPU 依赖）
E:\anaconda\envs\qwen\python.exe -m pytest tests -q      # 期望全绿（无 GPU）
# 2) 数据（需下载；raw/processed 不入库）
E:\anaconda\envs\qwen\python.exe scripts\download_data.py --only all
E:\anaconda\envs\qwen\python.exe scripts\build_splits.py
# 3) 结果复算（基于入库的 aggregated 证据，无需服务器）
#    见 reports/INDEX.md → results/aggregated/FINAL_ALL_RESULTS.json
```

- 训练/评测的服务器路径约定（`/workspace/...`）见 `configs/README.md`；本机调试见 `reports/archive/LOCAL_DEBUG.md`。
- 单测不依赖项目 1 的未入库数据：verifier gold 回放使用 `data/fixtures/` 小样本（40 条 dev / 40 条 MATH-500）。
- `tests/test_splits.py` 需要本地生成 `data/processed/`（无数据时自动 skip）。

## 5. 数据与命名（重要）

- 设计名（canonical）：`MATH-TRAIN / MATH-RLHF-TRAIN / MATH-SELDEV / MATH-RLHFDEV / MATH-TEST / MATH-PPL / TUNE-G / TUNE-H`；
- 历史短名 `A–H` 是 canonical 名的**硬链接别名**（同一 inode，不占双倍磁盘）；跨机器复制/上传后会变成两份真实拷贝，故**新代码/新报告请用 canonical 名**。详见 `data/README.md`。
- 题级互斥 + 两套 verifier + 污染检查的完整口径见 `data/DATA_CARD.md`。

## 6. 已知限制 / 失败分析入口

- PPO 全 0：**实现与冻结设计不一致**（无 ref/KL、每 prompt 单样本 vs G=4/KL=0.02），是“实验未验证”，不是 PPO 方法结论；见 `reports/archive/RL_DIAGNOSIS_20261130.md`；
- DPO 负结果、GRPO 混合结果：边界写在 `reports/archive/FINAL_RESULTS_20261130.md` §5；
- 服务器运维（Compshare 自动关机、SSH 断连、vLLM 版本坑）：`reports/BUGS_AND_LESSONS.md`；
- 复现/版权边界：不随仓库分发服务器原始 preds 与大 JSON（benchmark 输出许可 + 体积），MANIFEST 说明来源与复算路径。
