# 数据命名 v3 / split usage 最终独立复核（auditor3，task-79）

- 只读、未跑 GPU；HEAD `6b5e0cb`（`docs(data): finalize canonical v3 naming, aliases, overlap checks`）；对象：`docs/design/DATA_NAMING.md`、`projects/project2-posttrain/reports/DATA_SPLIT_USAGE.md`、`data/data_aliases.json`、`data/DATA_CARD.md`、`reports/RL_DATA_SPLIT_MANIFEST.md`、`scripts/check_data_naming.py`。
- 独立运行：`check_data_naming.py` → **DATA_NAMING_PASS: 20 splits, 4 overlaps**（exit 0）。
- 独立复算：K12∩A6=**200/200**；E_business∩E-GSM8K=**500/500**；A6P∩A=**1599/1599**；D1∩D2=0；E 四子集两两 0；A6∩E_gsm8k=0；A/B/C/D/H/E 题级 hash 0（splits manifest）。

> ## 结论：**有条件通过**
> v3 已关闭 v1 的 P0：canonical 文法可落地、machine-readable alias/overlap、A6p 路径、K12⊂A6/E_business⊂E 显式；命名方案可用。
> 但仍剩 **2 个实质项**：① README 仍把 `MATH-*` 称为“canonical 设计名（新代码/报告请用）”，与 v3 的 `D-*` canonical 冲突；② 9e015ec 新增的 **post-full 二次评测**（`B_holdout_candidates.jsonl`/`B_band_holdout.jsonl` + `E_math500` pass@k）没有进入 DATA_NAMING/DATA_SPLIT_USAGE/data_aliases/manifests，其来源、与 B/B_band 的重叠、E-once 语义无法审计。**若 B_band holdout 用于“held-out”结论，在补文档前应按 P0 处理；其余为 P1。**

## 1. v3 已通过项（P0 关闭）

- canonical 文法 `D-<domain>-<role>-<token>`，token `^[A-Z0-9]+$` 无连字符；20 个 split 全部合法；domain/role 白名单齐；`check_data_naming.py` PASS。
- `data_aliases.json` 给出 canonical→legacy/physical/design_aliases/rows/derived_from/allowed_use；A6p physical=`data/processed/A6p.jsonl`（v1 笔误已修）；`B_band_local` 以 `local_variant`（32 行，非 canonical，正式 full 不用）区分于 canonical `B_band.jsonl`（481 行）。
- K12⊂A6（200/200）与 E_business⊂E-GSM8K（500/500）在 DATA_NAMING §4、DATA_SPLIT_USAGE、RL_DATA_SPLIT_MANIFEST、DATA_CARD、`known_overlaps` 中显式；K12 对 A6 非 held-out、业务表排除 A6；E_business 是 E 的业务视图、不是第二个 test、E 只评一次。方向正确。
- E 子集、D1/D2、A6P⊂A、B_band⊂B、DPO pairs 的来源均写出；物理文件不重命名、legacy alias 保留的策略合理。
- 13-gram/题级交集证据仍在 DATA_CARD（A&E 等低于 2% 警告线）；本轮未改数据。

## 2. 剩余 P1（建议修完再视作“完全通过”）

1. **README 的“canonical”定义冲突（P1-high）**：`data/README.md:19,33` 仍写“canonical 设计名（新代码/报告请用）MATH-TRAIN/MATH-RLHF-TRAIN…”，而 DATA_NAMING v3/data_aliases 的 canonical 是 `D-*`，MATH-* 只是 design_alias/物理 alias。README 应把 MATH-* 标为“设计/物理 alias”，明确 v3 `D-*` 是唯一文档 canonical；否则新读者会按 README 用 MATH-*。
2. **post-full 二次评测数据未入命名/usage（P0 若用于 held-out 结论）**：
   - `scripts/run_extra_eval.sh`（9e015ec）使用 `data/processed/B_holdout_candidates.jsonl` 生成 `B_band_holdout.jsonl`，并评测 SFT/GRPO/DAPO；该 split 不在 `data_aliases.json`、DATA_NAMING、DATA_SPLIT_USAGE、manifests 中，来源/rows/sha/与 B、B_band 的题级重叠均未知；若它含 B_band 训练 prompt，则“holdout”结论不成立。
   - 同一脚本在 `E_math500` 上跑 pass@k（n=8）；E 是 final test，DATA_NAMING/USAGE 均写“E 只评一次”，但未说明 pass@k 是 E 的 secondary 诊断（不是第二次独立 test）、不用于选择/阈值/主表。需补一句 E-once 的精确含义（pass@1 主评一次；pass@k 仅 secondary，同一 E，不参与选型）。
3. **DPO pairs 子集关系写错**：DATA_NAMING §3、DATA_SPLIT_USAGE §2、RL_DATA_SPLIT_MANIFEST 仍写 `D-RL-PAIRS-BBAND ⊂ D-RL-TRAIN-BBAND`；但 pairs=503、B_band prompts=481，pairs 是**按 B_band prompt 派生的偏好对**（`derived_from` 正确），不是行子集。应改为“derived from BBAND prompts（503 pairs >481 prompts，不是行子集）”，避免误判行数/泄漏。
4. **A6P legacy 与版本标签**：DATA_SPLIT_USAGE 表仍用 legacy `A6′`，data_aliases/DATA_NAMING 用 `A6p`；DATA_SPLIT_USAGE/RL manifest 标题仍写“canonical v2”（DATA_NAMING 是 v3）；统一为 v3/A6p。
5. **DPO 旧文件 legacy**：`data/processed/dpo_pairs_06b.jsonl`（2655 旧 B 全量 DPO pairs）未列入 `data_aliases`/deprecated 表；run_rl_full/BC/ledger 历史路径仍可能引用旧 pairs。data_aliases 只映射 band 503 文件；建议把旧文件标 `deprecated_legacy`（非 full 用），防止再用 2655 数据。
6. **校验深度**：`check_data_naming.py` 只静态校验 schema/重复/overlap 声明，不读物理文件验证 rows/sha，也不检查 README；建议加 `--check-overlaps`（题级 hash 复算 K12/A6、E_business/E-GSM8K）或 CI evidence；`sha256_16` 多 split 为 null。
7. **B_band_local**：data_aliases 已用 local_variant 区分（32 vs 481），但 DATA_NAMING 表仍写 legacy `B_band / B_band_local` 同一行 481；README hardlink 说明也未提 local_variant；建议文档明确“local smoke 非 canonical、不参与 full”。
8. **13-gram 残留**：DATA_SPLIT_USAGE 当前未附 13-gram 数字/链接；DATA_CARD 有 A&E 9 等低于警告线，但命名/usage 文档应引用，以免读者误认为题级 hash 0 等于完全无近重复。
9. **D2/D 关系**：D2 domain=GEN、D1 domain=RL；派生关系已写；D 父组是否直接使用/冻结建议一句写清（当前 usage 表含 D 300，但 full 不用）。

## 3. 判定

- **v3 既有 P0 关闭**：文法、machine alias、A6p 路径、K12⊂A6/E_business⊂E 显式、check PASS 均核过；不重命名物理文件/保留 legacy alias 的策略正确。
- **有条件通过**：修完 §2-1 README 一致性、§2-2 二次评测数据 provenance/E-once、§2-3 DPO 派生关系后，可视为完全通过；若 `B_band_holdout` 将用于 held-out 结论而未补 §2-2，则升级 P0。
- 不需要改物理文件名/configs/runner；只改文档/manifest/校验；本角色只读、未跑 GPU、未改数据。
