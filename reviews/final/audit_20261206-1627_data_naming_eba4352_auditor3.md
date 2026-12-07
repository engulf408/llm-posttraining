# 数据命名 v3 最终提交 eba4352 复核（auditor3，task-79 final）

- 只读、未跑 GPU；对象：`eba4352`（`docs(data): complete v3 hashes and validator scope`）+ 前序 `6b5e0cb`/`0bcc986`、`data_aliases.json`、`check_data_naming.py`、DATA_NAMING/DATA_SPLIT_USAGE/README/data card。
- 复跑：`check_data_naming.py` 默认 **DATA_NAMING_PASS[SCHEMA]: 20 splits, 4 overlaps**（exit 0）；`--data-root projects/project2-posttrain/data/processed --require-files` → **DATA_NAMING_FAIL（exit 1）**。

> ## 结论：**有条件通过（当前文件/hash 校验未通过，不能给“全 sha 已验证”结论）**
> v3 的文法、machine alias、K12⊂A6/E_business⊂E、A6p、B_band_local 非 canonical 已核过；但 **20 个 split 的 sha 字段中有 5 个与仓库文件不一致（E 四个子集 + E_business），B_band_local hash 只存 8 位，B_band/DPO 文件本地缺失且未标 server-only**；`--require-files` 实测 FAIL。另有 README canonical 冲突、post-full B_band_holdout/pass@k 未入文档、DPO pairs 子集关系写错等 P1/P0。修完这些数据/校验/文档项后可转“通过”。

---

## 1. 已通过项

- `check_data_naming.py` schema 校验 PASS：20 个 canonical、4 个 overlap；domain/role/token 文法、重复 legacy/physical/design alias、derived_from 均通过。
- 独立复算题级交集：K12∩A6=**200/200**、E_business∩E-GSM8K=**500/500**、A6P∩A=**1599/1599**、D1∩D2=0、E 四子集两两 0、A6∩E_gsm8k=0；与 `known_overlaps`/文档一致。
- `data_aliases.json` 对 15/20 个本地物理 split 的 sha 与文件一致（A/A6/A6P/G/B/H/C/D/D1/D2/E/F/K12 等）。
- B_band_local 已从 canonical physical 移除，改为 `local_variant`（32 行、note NOT canonical、不参与 full）；DATA_NAMING/RL manifest/usage 已标非 canonical。
- K12 对 A6 非 held-out、E_business 非第二 test、E 只评一次已在 DATA_NAMING/usage/RL manifest/alias 显式。

## 2. P0：文件/hash 校验实际 FAIL

以仓库 `data/processed` 为 data root 运行（`--require-files`）得到：

```text
missing B_band.jsonl (D-RL-TRAIN-BBAND)
missing dpo_pairs_06b_band.jsonl (D-RL-PAIRS-BBAND)
hash mismatch D-EVAL-TEST-EGSM8K: 16dce7aafc7ad59b != declared db97e0daf9f03f4c
hash mismatch D-EVAL-TEST-EMATH500: 8b05009483d36ed5 != declared b29c97f19d4cb217
hash mismatch D-EVAL-TEST-EGSMSYM: 88d2c55b7e1590d6 != declared c722241a40a2644d
hash mismatch D-EVAL-TEST-ELIVEMATH: 867b3ab64817fa65 != declared 913319b0e02ae69a
hash mismatch D-BIZ-TEST-EBUSINESS: b2ffd801b505e998 != declared edfcba8cfd1637e5
local variant hash mismatch D-RL-TRAIN-BBAND: actual 0dcaf23e1022ca2d != declared 0dcaf23e
```

- 5 个数据文件与 eba4352 的 `sha256_16` 不一致：若声明值是 server 版本，必须标 `scope/server_only` 并在 server 侧验证；若是本地 canonical，应重算/修复。当前“20 splits 全 sha”**不能视为已验证**。
- `B_band.jsonl`/`dpo_pairs_06b_band.jsonl` 本地不存在（server-only），但 validator 在 `--data-root` 下会直接 fail；应增加 `server_only`/允许跳过或在 server data root 运行，并在文档说明。
- `B_band_local.local_variant.sha256_16="0dcaf23e"` 只有 8 位；validator 的 `sha256_16()` 返回 16 位，**必然 mismatch**；应写全 16 位（`0dcaf23e1022ca2d` 的前 16 位）或调整 validator 字段规则。
- 这属于数据 provenance/校验 P0；不修则无法声称 validator 文件/hash PASS。

## 3. P0/P1：命名/文档一致性

1. **README canonical 冲突（P1-high）**：`data/README.md:19,33` 仍把 `MATH-TRAIN` 等称为“canonical 设计名（新代码/报告请用）”；v3/data_aliases 的 canonical 是 `D-*`，MATH-* 仅 design_aliases/物理 alias。README 应同步，否则新代码/报告可能继续用 MATH-*。
2. **post-full 二次评测数据未入命名/usage（P0 若用于 held-out 结论）**：`9e015ec` 的 `run_extra_eval.sh` 使用 `B_holdout_candidates.jsonl`/`B_band_holdout.jsonl` 与 `E_math500` pass@k；这些 split/用法不在 DATA_NAMING、DATA_SPLIT_USAGE、data_aliases、manifests。`B_band_holdout` 的来源、rows/sha、与 B/B_band 的题级重叠未知；若作为“held-out”结论，必须先补 provenance/overlap。`E_math500` pass@k 需明确是 E 的 secondary（E pass@1 只评一次、不用于选型/阈值/主表）。
3. **DPO pairs 子集关系写错（P1）**：DATA_NAMING/usage/RL manifest 仍写 `D-RL-PAIRS-BBAND ⊂ D-RL-TRAIN-BBAND`；实际 pairs=503 > B_band prompts=481，应为“derived from BBAND prompts（503 pairs，不是行子集）”；data_aliases 的 `derived_from` 正确但文档关系需改。
4. **A6p/版本标签（P1）**：DATA_SPLIT_USAGE 仍用 legacy `A6′`（alias 表/data_aliases 用 A6p）；表头仍写“Canonical v2”（标题/其它文档已 v3）。
5. **旧 DPO pairs 文件（P1）**：`dpo_pairs_06b.jsonl`（2655，旧 B 全量）未在 alias/deprecated 表标记“非 full 用”；full/BC/ledger 历史引用可能导致误用。应在 data_aliases 加 deprecated legacy 或 usage 注记。
6. **13-gram 残留（P1/P2）**：A&E 仍有 9 个近重复（DATA_CARD 记录，低于 2% 警告线）；DATA_NAMING/USAGE 未链接该证据，读者可能把题级 hash 0 误当“完全无近重复”。
7. **校验深度（P1）**：`check_data_naming.py` 静态 schema PASS；file/hash 检查是可选但本地 FAIL；不检查 README/实际 overlap 声明值；建议 CI 加 `--data-root`（server）和 overlap hash 复算，避免“文档写的 sha”与文件脱节。
8. **B_band_local**：已非 canonical，但 DATA_NAMING 表只写 B_band（good）；data_aliases local_variant hash 截断需修。
9. **D 父组/D2**：D1/D2/D 关系已写；D 是否直接使用可再加一句（当前 full 不用 D 父组）。

## 4. 判定

- **v3 命名方案/文法/关键重叠/alias 策略：通过。**
- **文件/hash 校验：当前 FAIL（5 个 hash 不匹配 + B_band_local 截断 + server-only 文件未标注）→ 不能给“全 sha 已验证”。**
- **post-full `B_band_holdout`/pass@k 未入数据文档 → 若用于 held-out 结论应 P0；README canonical 冲突 → P1-high。**
- **最终结论：有条件通过。** 修复项均为文档/alias/hash/校验，不需要改物理文件或重跑实验；修完可转完全通过。本角色未跑 GPU、未改数据。
