# RL 数据切分 manifest（2026-12-02）

| 组 | 行数 | sha256[:16] |
|---|---:|---|
| A | 10900 | `a077d4352c1eb777` |
| B | 5000 | `6be436d065b8bd6f` |
| C | 300 | `4777e3b9e7a48b4d` |
| D | 300 | `a3a41871b08b668a` |
| D1 | 150 | `8b5c3f273a44eb2d` |
| D2 | 150 | `4e8c3ecec2f7e031` |
| K12 | 200 | `39a033163d1e6190` |
| E | 2519 | `9dba236603f2eb52` |

## 关键交集

| 对 | 交集 |
|---|---:|
| A&D1 | 0 |
| A&D2 | 0 |
| A&K12 | 0 |
| A&E | 0 |
| B&D1 | 0 |
| B&D2 | 0 |
| B&K12 | 0 |
| B&E | 0 |
| C&D1 | 0 |
| C&D2 | 0 |
| C&K12 | 0 |
| C&E | 0 |
| D&D1 | 150 |
| D&D2 | 150 |
| D&K12 | 0 |
| D&E | 0 |
| D1&D2 | 0 |
| D1&K12 | 0 |
| D1&E | 0 |
| D2&K12 | 0 |
| D2&E | 0 |
| K12&E | 0 |

说明：K12 来自 GSM8K train，A6 已训练；K12 业务表排除 A6；A2/BC/DPO/PPO/GRPO/DAPO 未训练 GSM8K。


## Canonical 命名（2026-12-06）

物理文件名不变，文档统一使用 canonical 名；完整映射见 `docs/design/DATA_NAMING.md`。

| Legacy | Canonical |
|---|---|
| A | `D-SFT-TRAIN-A` |
| A6 | `D-SFT-TRAIN-A6` |
| A6′ | `D-SFT-TRAIN-A6P` |
| G | `D-SFT-TUNE-G` |
| B | `D-RL-TRAIN-B` |
| B_band | `D-RL-TRAIN-BBAND` |
| DPO pairs | `D-RL-PAIRS-BBAND` |
| H | `D-RL-TUNE-H` |
| C | `D-DEV-SFT-C` |
| D1 | `D-DEV-RL-D1` |
| D2 | `D-DEV-GEN-D2` |
| E | `D-TEST-E` |
| E_* | `D-TEST-E-*` |
| F | `D-PPL-F` |
| K12 | `D-BIZ-CAL-K12` |
| E_business | `D-BIZ-TEST-500` |
