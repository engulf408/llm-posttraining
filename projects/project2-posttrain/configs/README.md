# 配置与路径约定（project2-posttrain/configs/）

> 目的：区分「本机调试」与「服务器正式实验」配置，避免 `/workspace` 与本机路径混用。
> 设计口径（超参）以 `docs/design/current/` + `global_frozen.yaml` 为准；本文件只说明路径/用途。

## 目录

| 目录 | 用途 | 路径约定 | 入库 |
|---|---|---|---|
| `global_frozen.yaml` | 全局冻结口径（模型、数据组、SFT/DPO/GRPO/PPO 超参、调参网格、N1、评测版本、预算） | 其中 `model.*` 是本机默认路径（仅本地用；服务器配置覆盖） | ✅ |
| `local/` | **本机 12G** 调试（batch=1、max_len=512、1-step） | 本机绝对路径（`D:/models/...`、仓库内 `data/processed/...`） | ✅ |
| `server/phase_a/` | 4090 服务器 Phase A：A1/A2/A3/A4/A6/A6′/D1 SFT | `/workspace/...`（Compshare 内路径） | ✅（环境绑定） |
| `server/p3/` | 4090 服务器 P3：0.6B DPO/GRPO/PPO/BC（含 smoke） | `/workspace/...` | ✅ |
| `server/p4/` | 1.7B DPO / GRPO 配置（4090 与 A100 使用） | `/workspace/...` | ✅ |
| `server/tuning/` | 12 个 lr 调参配置（SFT/DPO/GRPO/PPO × 3） | 由 `scripts/make_tuning_configs.py` 生成 | ✅ |

## 路径约定（重要）

1. `server/` 下的 `/workspace/...` 是 **Compshare 实例内路径**；本地不可直接运行，属历史运行配置（保留以便对账/复跑）。
   - 常见映射：`/workspace/project2-posttrain/` ↔ 本地 `projects/project2-posttrain/`；`/workspace/models/`、`/workspace/outputs/`、`/workspace/data/`、`/workspace/results/`、`/workspace/logs/` 均为服务器目录（不在 git）。
2. `local/` 使用本机绝对路径；换机只改 `model` / `data` 两行。
3. 脚本侧已支持部分环境变量覆盖：`PROJECT2_MODEL_06B/17B`、`PROJECT2_SMOKE_DATA`、`QWEN_MODEL_DIR`、`WATCHDOG_*`。
4. 新增配置命名：服务器配置放 `server/<phase>/`；本机调试放 `local/`；不要在 `configs/` 根新增散配置。
5. 不要提交含凭据/内网地址的配置；路径中不要写用户名或密钥路径。
6. 历史证据 JSON 中的旧路径：`configs/{phase_a,p3,p4,tuning}/…`（见 `../results/aggregated/final_summary.json`、`../results/aggregated/a100/a100_grpo_17b_train_record.json`）对应现 `configs/server/{phase_a,p3,p4,tuning}/…`（stage3 物理分离，文件内容未变）。

## 相关文档

- 数据切分与组名：`../data/README.md`
- 结果/证据层：`../reports/INDEX.md`、`../artifacts/MANIFEST.md`
- 本地调试流程：`../reports/LOCAL_DEBUG.md`
- 设计口径：`docs/design/current/`（仓库根相对路径，全库约定）
