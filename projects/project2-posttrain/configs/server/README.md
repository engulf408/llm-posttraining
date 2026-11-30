# 服务器配置（configs/server/）

这些 YAML 使用 Compshare 实例内绝对路径，**只用于复跑/对账**，不能直接在本地运行。

- `phase_a/`：0.6B SFT / DoRA / QLoRA / A6 / A6′ / D1 1.7B SFT；
- `p3/`：0.6B DPO/GRPO/PPO/BC（含 1-step smoke 配置）；
- `p4/`：1.7B DPO / GRPO；
- `tuning/`：12 个 lr 调参配置（由 `scripts/make_tuning_configs.py` 生成）。

路径映射：

```text
/workspace/project2-posttrain/   ↔  本地 projects/project2-posttrain/
/workspace/models/               ↔  服务器模型缓存（不在 git）
/workspace/outputs/              ↔  服务器输出（不在 git）
/workspace/data/processed/       ↔  服务器数据（不在 git）
```

本地调试请使用 `configs/local/`。
