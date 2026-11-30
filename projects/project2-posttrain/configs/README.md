# 配置与路径约定（project2-posttrain/configs/）

> 目的：区分「本机调试」与「服务器正式实验」配置，避免把 `/workspace` 路径和本机路径混用。
> 设计口径（超参）以 `docs/design/current/` 的冻结设计 + `global_frozen.yaml` 为准；本文件只说明路径/用途。

## 目录

| 目录 | 用途 | 路径约定 | 是否入库 |
|---|---|---|---|
| `global_frozen.yaml` | 全局冻结口径（模型、数据组、SFT/DPO/GRPO/PPO 超参、调参网格、N1、评测版本、预算） | 其中 `model.*` 是本机默认路径（仅本地用；服务器配置会覆盖） | ✅ |
| `local/` | **本机** 12G 调试（batch=1、max_len 512、1-step） | 本机绝对路径（`D:/models/...`、仓库内 `data/processed/...`） | ✅（示例） |
| `phase_a/` | 4090 服务器 Phase A：A1/A2/A3/A4/A6/A6′/D1 SFT | `/workspace/...`（服务器挂载） | ✅（环境绑定） |
| `p3/` | 4090 服务器 P3：0.6B DPO/GRPO/PPO/BC（含 smoke） | `/workspace/...` | ✅ |
| `p4/` | 1.7B DPO / GRPO 配置（4090 与 A100 使用） | `/workspace/...` | ✅ |
| `tuning/` | 12 个 lr 调参配置（SFT/DPO/GRPO/PPO × 3 配置） | 由 `scripts/make_tuning_configs.py` 生成 | ✅ |

## 路径约定（重要）

1. **服务器配置**（`phase_a/ p3/ p4/`）里的 `/workspace/...` 是 **Compshare 实例内路径**；在本地不可直接运行，属历史运行配置（保留以便对账/复跑）。
   - 常见映射：`/workspace/project2-posttrain/` ↔ 本地 `projects/project2-posttrain/`；`/workspace/models/`、`/workspace/outputs/`、`/workspace/data/`、`/workspace/results/`、`/workspace/logs/` 均为服务器目录（不在 git）。
2. **本机配置**（`local/`）用本机绝对路径；如需换机，改 `model` / `data` 两行即可。
3. 脚本侧已支持部分环境变量覆盖：`PROJECT2_MODEL_06B/17B`、`PROJECT2_SMOKE_DATA`、`QWEN_MODEL_DIR`、`WATCHDOG_*`（见 `scripts/`）。
4. 新增配置命名：服务器配置放 `phase_a|p3|p4`（对应现有阶段目录）；本机调试放 `local/`；不要新增根级散配置。
5. 不要提交含凭据/内网地址的配置；路径中不要写用户名或密钥路径。

## 相关文档

- 数据切分与组名：`../data/README.md`
- 结果/证据层：`../reports/INDEX.md`、`../artifacts/MANIFEST.md`
- 本地调试流程：`../reports/LOCAL_DEBUG.md`
- 设计口径：`../../docs/design/current/`
