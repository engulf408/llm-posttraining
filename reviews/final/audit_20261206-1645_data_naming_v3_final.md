# 数据命名 v3 最终复核（task-79，2026-12-06 16:45）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：commit eba4352、`data/data_aliases.json`、`scripts/check_data_naming.py`、DATA_NAMING v3、DATA_SPLIT_USAGE、RL_DATA_SPLIT_MANIFEST、DATA_CARD
- 结论：**不通过（schema/alias/overlap 已修，但 `--data-root` 文件/hash 校验失败，不能宣称 final PASS）**。

## 0. 已关闭项

- **canonical 文法**：20 个 split 全部匹配 `D-<domain>-<role>-<token>`；`check_data_naming.py` 无 `--data-root` 时 **DATA_NAMING_PASS（20 splits / 4 overlaps）**。
- **K12/E_business 重叠**：K12∩A6=200/200、E_business∩E-GSM8K=500/500 已声明；`DATA_NAMING`/`DATA_SPLIT_USAGE`/`RL_DATA_SPLIT_MANIFEST`/`DATA_CARD`/`known_overlaps` 一致；A6p 物理路径 `A6p.jsonl` 已修。
- **B_band_local 分离**：`D-RL-TRAIN-BBAND` 主 physical=`B_band.jsonl`（481），`local_variant`=`B_band_local.jsonl`（32）并标 “NOT canonical; not used in full”；方向正确。
- **A6p** 本地 hash 与 alias `176a4868cf37a33a` 一致。

## 1. P0：`--data-root` 校验失败（官方 data root 不能复现）

执行：
```text
python scripts/check_data_naming.py --data-root data/processed
→ DATA_NAMING_FAIL (exit=1)
```

失败项：
1. **缺失 B_band.jsonl / dpo_pairs_06b_band.jsonl**（本地 data/processed 无；这些是 server-only）。若 final 校验要求完整 20 splits，必须用 server data root，或给 validator 明确的 `--allow-server-only` 白名单；当前本地无法 PASS。
2. **E 子集 hash mismatch**：
   - `D-EVAL-TEST-EGSM8K`: alias `db97e0daf9f03f4c`，本地实际 `16dce7aafc7ad59b`；
   - `D-EVAL-TEST-EMATH500`: `b29c97f19d4cb217` vs `8b05009483d36ed5`；
   - `D-EVAL-TEST-EGSMSYM`: `c722241a40a2644d` vs `88d2c55b7e1590d6`；
   - `D-EVAL-TEST-ELIVEMATH`: `913319b0e02ae69a` vs `867b3ab64817fa65`。
   → 说明 `data_aliases.json` 的 E 子集 sha 与当前 data root 文件不一致；要么 alias 是 server 版本而本地是旧文件，要么 alias 写错。**不能同时宣称“20 splits 全 sha256_16”和“canonical data root 可校验”。**
3. **E_business hash mismatch**：alias `edfcba8cfd1637e5`，本地实际 `b2ffd801b505e998`；E_business 是 BIZ 主 test view，hash 不一致会直接影响业务 split provenance。
4. **local_variant sha 不是 16 位**：`D-RL-TRAIN-BBAND.local_variant.sha256_16 = "0dcaf23e"`（8 位）；validator 报 `0dcaf23e1022ca2d != 0dcaf23e`。应为 16 位 `0dcaf23e1022ca2d`，且 validator 应在无 data-root 时也检查 `sha256_16` 格式（当前只检查主 split 的 h，不检查 local_variant）。

## 2. P1

1. `DATA_SPLIT_USAGE`/`RL_DATA_SPLIT_MANIFEST` 仍写 canonical **v2**（DATA_NAMING 是 v3）；版本标签未统一。
2. `DATA_NAMING`/alias 的 E 子集 hash 需与 **server canonical data root** 对齐；建议在 server 上重跑 `--data-root /workspace/project2-posttrain/data/processed --require-files` 并把输出 evidence 入库；本地只做 schema check。
3. 缺 server-only B_band/dpo pairs 时，validator 应支持显式 `--allow-missing-server-only` 并记录跳过项，而不是把本地 schema check 伪装成完整 PASS。
4. `data_aliases.json` 的 E_* 与 E_business hash 若来自旧 server snapshot，需更新到当前 canonical server files；如本地 E_* 是旧版本，应删除/标注 local stale，避免误用。
5. `DATA_CARD` 主表仍旧 A–H，可并列 canonical 列；A 组 10900 行/9219 唯一题仍未在命名表区分（P2）。

## 3. 是否需要改代码/文件名

- **不需要**物理重命名或改 configs/runner 路径；legacy alias 策略仍正确。
- 需要改的是 **data_aliases.json 的 sha/local_variant**、**validator 的 data-root/server-only 处理**、以及 **DATA_SPLIT_USAGE/RL_DATA_SPLIT_MANIFEST 的 v3 标签**；不改代码。

## 4. 结论

**不通过**：schema、canonical 名、K12/E_business 重叠、A6p、B_band_local 分离均已修；但 `--data-root` 校验实测 FAIL（E 子集/E_business hash 不一致、B_band/dpo pairs 缺失、local_variant 8 位 sha），不能给 final PASS。修 P0-1（server data root 校验/白名单）与 P0-2（E/E_business hash、local_variant 16 位）后可复审。
