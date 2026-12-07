# 数据命名 v3 最终复核（task-79，2026-12-06 16:55）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：commit 221b0aa、`DATA_NAMING.md` v3、`DATA_SPLIT_USAGE.md` v3、`RL_DATA_SPLIT_MANIFEST.md`、`DATA_CARD.md`、`data/data_aliases.json`、`check_data_naming.py`
- 结论：**通过（P0 已闭环）**。canonical 文法、K12/E_business 重叠、server-only/local variant、server root 文件/hash 校验均已核；不改代码/文件名。

## 0. P0 闭环

1. **文法/别名**
   - v3 `D-<domain>-<role>-<token>` 固定；22 splits 全部合法（20 主 + 2 个 B_holdout planned）。
   - `local_variant.sha256_16` 已 16 位：`D-RL-TRAIN-BBAND.local_variant=0dcaf23e1022ca2d`；`non_canonical=true`、不用于 full。
   - A6p 路径 `data/processed/A6p.jsonl`，hash `176a4868cf37a33a`。
2. **重叠/派生**
   - K12∩A6=200/200、E_business∩E-GSM8K=500/500 已声明；D1/D2⊂D、A6P⊂A、BBAND⊂B、pairs⊂BBAND、E*⊂E、B_holdout 派生关系均写清。
   - `known_overlaps` 6 条，含 `D-RL-EVAL-BHOLDOUTCAND`∩BBAND=0；`D-RL-EVAL-BHOLDOUT` 待 build 后补 overlap。
3. **server root 文件/hash 校验**
   - Evidence `reviews/final/data_naming_validation_server_20261206.txt`：
     ```
     DATA_NAMING_PASS[SCHEMA+FILES]: 22 splits, 6 overlaps
     root=/workspace/project2-posttrain/data/processed
     command=python scripts/check_data_naming.py --data-root data/processed --require-files
     ```
   - D1/D2/K12 server hash 已更新（D1=900b4bec…，D2=fad8cf53…，K12=e92fbecc…）；server_only 字段标记 B_band/DPO pairs/E/E_business 等。
   - 本地 `check_data_naming.py` schema-only 也 PASS[SCHEMA]（22 splits/6 overlaps）。

## 1. 剩余 P1（不阻塞命名方案通过）

1. **本地 `data/processed` 不是 server canonical**：本地 E 子集/E_business 等 hash 与 server alias 不同（本地文件旧/裁剪），**final 报告必须引用 server evidence，不要用本地 `--data-root` 结果**；本地只保留 schema 检查。
2. **B_holdout planned**：`D-RL-EVAL-BHOLDOUTCAND` 800 rows、`D-RL-EVAL-BHOLDOUT` rows tbd；后者未构建前不得用于 held-out 结论，build 后必须补与 B/B_band 题级 overlap=0。
3. `D-RL-EVAL-BHOLDOUTCAND` 无 sha（server_only, planned）；正式使用前补 hash/rows 与 manifest。
4. 最终报告应在数据表同时列 canonical + legacy，并注明 K12⊂A6、E_business⊂E 的边界（文档已写，保持）。
5. 本地 E_* 文件建议删除/标 local stale，避免误用；A 组 10900 rows/9219 unique 的差异仍在 DATA_CARD 有记录。

## 2. 是否需要改代码/文件名

- **不需要**物理重命名，也不需要改 configs/runner 的 data 路径；legacy alias 策略正确。
- 只需后续维护：B_holdout 构建后补 manifest/hash/overlap；本地/server data root 分离写清；不需要代码改动。

## 3. 结论

**通过（P0 已闭环）**：命名 v3 文法、alias、server-only/local variant、K12/E_business 重叠、A6p、server root PASS[SCHEMA+FILES] 均核过；剩余 P1 属本地数据快照/B_holdout planned 的维护项，不阻塞命名方案采用。
