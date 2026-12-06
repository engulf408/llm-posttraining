# 统一数据命名规范（v1，2026-12-06）

> 目的：把历史 A/B/C/D1/E 等字母编号统一成“角色可读”的 canonical 名。  
> **不重命名物理文件**；旧文件名/旧字母保留为 legacy alias，避免破坏 configs、runner、历史结果。

## 1. 命名规则

```text
D-<任务>-<角色>-<稳定 token>
```

- `D-`：data split
- 任务：`SFT / RL / BIZ`
- 角色：`TRAIN / DEV / TEST / TUNE / CAL`
- 稳定 token：保留 A / BBAND / E 等旧标识，便于溯源

## 2. Canonical 名与 Legacy 名映射

| Canonical | Legacy | 行数 | 角色 |
|---|---|---:|---|
| `D-SFT-TRAIN-A` | A | 10,900 | SFT 主训练 |
| `D-SFT-TRAIN-A6` | A6 | 7,473 | SFT 数据量对照 |
| `D-SFT-TRAIN-A6P` | A6′ | 1,599 | SFT token 对齐对照 |
| `D-SFT-TUNE-G` | G | 200 | SFT lr 调参 |
| `D-RL-TRAIN-B` | B | 5,000 | RL prompt 候选池 |
| `D-RL-TRAIN-BBAND` | B_band | 481 | RL 训练分布 |
| `D-RL-PAIRS-BBAND` | DPO pairs | 503 | DPO 偏好对 |
| `D-RL-TUNE-H` | H | 150 | RL lr 调参 |
| `D-DEV-SFT-C` | C | 300 | SFT selection dev |
| `D-DEV-RL-D1` | D1 | 150 | RL dev / gate / 早停 |
| `D-DEV-GEN-D2` | D2 | 150 | 通用对照 dev |
| `D-TEST-E` | E | 2,519 | 最终 test |
| `D-TEST-E-GSM8K` | E_gsm8k | 1,319 | E 子集 |
| `D-TEST-E-MATH500` | E_math500 | 500 | E 子集 |
| `D-TEST-E-GSMSYM` | E_gsmsymbolic | 500 | E 子集 |
| `D-TEST-E-LIVEMATH` | E_livemathbench | 200 | E 子集 |
| `D-PPL-F` | F | 2,000 | PPL |
| `D-BIZ-CAL-K12` | K12 | 200 | 业务阈值校准 |
| `D-BIZ-TEST-500` | E_business | 500 | 业务 coverage/risk |

## 3. 使用规则

1. 新文档、报告、PREREG 用 canonical 名。
2. 代码/配置暂保留 legacy 文件名，不加 alias 文件；映射见本表。
3. 历史结果保留旧名，不重命名。
4. 禁止再新增 A–H 式无角色编号；新增 split 必须按 canonical 规则。
5. `D-TEST-E*` 只评一次；不得用于训练/选型/阈值。
6. `D-DEV-*` 只做 dev/选择；不得当最终 test。
7. `D-RL-TRAIN-BBAND` 是 A2 特定难度带，结论不外推到 `D-RL-TRAIN-B` 全池。

## 4. 当前 full 的数据使用

| 角色 | Canonical | 用途 |
|---|---|---|
| SFT 起点 | `D-SFT-TRAIN-A` | A2 LoRA r64 |
| RL 训练 | `D-RL-TRAIN-BBAND` | GRPO/PPO/DAPO |
| DPO 数据 | `D-RL-PAIRS-BBAND` | DPO full |
| SFT 选型 | `D-DEV-SFT-C` | SFT 选择 |
| RL dev | `D-DEV-RL-D1` | gate/DPO 早停 |
| 最终 test | `D-TEST-E` | E once |
| PPL | `D-PPL-F` | 语言质量 |
| 业务 | `D-BIZ-CAL-K12` / `D-BIZ-TEST-500` | abstention |

## 5. 一句话

> **物理文件名不变，文档统一用 `D-任务-角色-token`；旧 A/B/D1/E 只作 alias。**
