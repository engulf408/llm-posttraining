# 数据命名 v3 P0 复核（task-79，2026-12-06 16:35）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：commit 6b5e0cb、DATA_NAMING v3、DATA_SPLIT_USAGE、RL_DATA_SPLIT_MANIFEST、DATA_CARD、data/data_aliases.json、check_data_naming.py
- 结论：**P0 已关闭；有条件通过**。canonical 语法与两个关键重叠已修，校验 `DATA_NAMING_PASS`；剩余是版本标签/BBAND local alias/校验深度等 P1，不阻塞命名方案采用。

## 0. P0 逐项复核

### P0-1 canonical 语法：✅ 关闭
- v3 文法：`D-<domain>-<role>-<token>`；domain `SFT/RL/GEN/EVAL/PPL/BIZ`；role `TRAIN/DEV/TEST/TUNE/CAL/PAIRS/EVAL`；token `^[A-Z0-9]+$`（无连字符）。
- 全部 20 个 canonical 名满足：`D-SFT-DEV-C`/`D-RL-DEV-D`/`D-GEN-DEV-D2`/`D-EVAL-TEST-E`/`D-PPL-EVAL-F`/`D-RL-PAIRS-BBAND`/`D-BIZ-TEST-EBUSINESS` 等均合法。
- `check_data_naming.py` 实测 **DATA_NAMING_PASS: 20 splits, 4 overlaps**（exit=0）；domain/role/token/legacy 重复/物理路径/derived_from 均校验。

### P0-2 K12/E_business 重叠与 A6p：✅ 关闭
- `K12_calib` 200/200 在 A6，已在 DATA_NAMING §4、DATA_SPLIT_USAGE、RL_DATA_SPLIT_MANIFEST、DATA_CARD 和 `known_overlaps` 声明“对 A6 非 held-out、业务表排除 A6”。
- `E_business` 500/500 在 E-GSM8K，已声明“业务视图、不是第二 test、E 只评一次”。
- `D-BIZ-CAL-K12`/`D-BIZ-TEST-EBUSINESS` 的 `derived_from`、`allowed_use` 与校验脚本要求一致；`A6p` 物理路径为 `A6p.jsonl`，alias 映射正确。
- 不重命名物理文件、legacy alias 策略保留；configs/runner 无需改路径。

## 1. 剩余 P1

1. **版本标签不一致**：`DATA_NAMING` 是 v3，`DATA_SPLIT_USAGE` 标题和表格仍写 “canonical v2”（`:1,4,8`）；`RL_DATA_SPLIT_MANIFEST` 写 v2（`:1`）。统一成 v3 或删版本号，避免读者误以为有两套 canonical。
2. **`D-RL-TRAIN-BBAND` physical 同时列 `B_band.jsonl`（481）和 `B_band_local.jsonl`（32）**：同一 canonical 下两个物理文件行的 rows/sha 不同；`check_data_naming.py` 只校验重复路径，未校验每个 physical 的 rows/sha。建议把 local smoke 文件标成 `non_canonical_local_alias` 或单独 alias，不混入 canonical rows=481。
3. **校验脚本偏静态**：`known_overlaps` 的 rows 是手写值，脚本未从实际文件复算 K12∩A6/E_business∩E；建议加可选 `--check-overlaps` 用题级 hash 复算，或 CI 中保留独立 evidence。
4. `data_aliases.json` 中 A6/A6P/G/H/F/E_business/E_* 的 `sha256_16` 多为 null；不阻塞命名，但最终 data manifest 建议补齐已知 sha。
5. `DATA_CARD` 主表仍 A–H，底部加了 canonical 说明；可接受，但最好在 §4/§8 主表同时并列 canonical 列，减少读者在旧表/新表间跳转。
6. `A` 行数 10,900 / 唯一题 9,219，命名表仍只写行数；可在 canonical 行补 unique_questions，避免“10,900 题”误读（非 split 泄漏）。

## 2. 是否需要改代码/文件名

- **不需要物理重命名**，也不需要改 configs/runner 路径；legacy alias 策略正确。
- 只需 P1 文档/alias/校验脚本；若把 `B_band_local` 纳入 canonical，建议明确 local-only，不参与正式 full 统计。

## 3. 结论

**P0 已关闭；有条件通过**：canonical v3 文法、K12⊂A6/E_business⊂E 声明、A6p、alias manifest、校验均核过；剩余为版本标签、B_band_local alias、校验深度等 P1。修 P1-1/P1-2 后可视为完全通过。
