# 数据命名 v3 最终复核（221b0aa，auditor3 / task-79 final）

- 只读、未跑 GPU；对象：HEAD `221b0aa`（`docs(data): close naming P0 with authoritative server validation`）+ eba4352/0bcc986/6b5e0cb；文件：`DATA_NAMING.md`、`DATA_SPLIT_USAGE.md`、`data_aliases.json`、`check_data_naming.py`、`data/README.md`、DATA_CARD、RL_DATA_SPLIT_MANIFEST、`reviews/final/data_naming_validation_server_20261206.txt`。
- 复跑：默认 `check_data_naming.py` → **DATA_NAMING_PASS[SCHEMA]: 22 splits, 6 overlaps**（exit 0）；server evidence file 记录：`DATA_NAMING_PASS[SCHEMA+FILES]: 22 splits, 6 overlaps; root=/workspace/project2-posttrain/data/processed; command=python scripts/check_data_naming.py --data-root data/processed --require-files`。
- 独立本地审计：以仓库 `data/processed` 跑 `--data-root ... --require-files` 仍会因 D1/D2/K12 本地文件与 server hashes 不一致而 fail；这是 server-authoritative 的已知 checkout 差异（见 P1-1），不是命名/重叠错误。

> ## 结论：**通过（server-authoritative final；附 P1/P2）**
> v3 的 P0 项已闭环：文法/20+2 split schema、K12⊂A6、E_business⊂E-GSM8K、A6p、B_band_local 非 canonical、server-only/local_variant、B_holdout planned、README canonical、DPO 派生关系、旧 DPO pairs deprecated、server validation evidence 均已核。默认 schema 与 server authoritative 文件校验 PASS；剩余为本地 checkout/hash 标注、个别文档措辞等 P1/P2，不影响最终采用。

## 1. 通过项（P0 关闭）

- **Schema**：22 splits、6 overlaps；文法 `D-domain-role-token`、domain/role/token、唯一 legacy/physical/design alias、derived_from 均通过。
- **Server authoritative 校验**：`reviews/final/data_naming_validation_server_20261206.txt` 记录 root=`/workspace/project2-posttrain/data/processed`、`--data-root data/processed --require-files` → `DATA_NAMING_PASS[SCHEMA+FILES]`；E/B_band/DPO 等 server-only 文件跳过本地检查，server 侧校验。
- **20 个原始 split 全 sha**：data_aliases 对 A/A6/A6P/G/B/H/C/D/D1/D2/E/E 子集/F/K12/E_business/B_band/DPO 均有 16 位 sha；B_holdout 两个 planned split 显式 `rows:null`/`server_only`/`status:planned/not_used_yet`。
- **关键重叠**：K12∩A6=200/200；E_business∩E-GSM8K=500/500；A6P∩A=1599/1599；D1/D2=0；E 子集两两 0；B_holdout candidates 与 B_band 预声明 0、B_band_holdout overlap pending（要求构建后补证）。
- **B_band_local**：从 canonical physical 移除，`local_variant` 32 行、`sha256_16=0dcaf23e1022ca2d`、`non_canonical=true`；DATA_NAMING/usage/RL manifest 标非 canonical、不参与 full。
- **文档/alias**：README 已改为 `D-*` canonical、MATH-* 仅 design/physical alias；B_holdout planned 与 E_math500 pass@k secondary 已写入 DATA_SPLIT_USAGE；DPO pairs 改为 derived from BBAND prompts（503 pairs，不是行子集）；旧 `dpo_pairs_06b.jsonl`（2655）列入 deprecated；13-gram 指向 DATA_CARD。
- **A6p/版本标签**：usage 用 A6p、标题 canonical v3；RL manifest 标题 v3（表头仍有 v2 文案，P2）；K12/E_business allowed_use 与 validator 一致。

## 2. 剩余 P1/P2（不改变“通过”）

1. **本地 checkout 的 D1/D2/K12 与 server hashes 不一致**：data_aliases 已改为 server 值（D1 `900b4bec…`、D2 `fad8cf53…`、K12 `e92fbecc…`），但这三个 split 未标 `server_only`；本地 `--require-files` 会 hash mismatch（D1/D2/K12），只有 server root PASS。建议标 `server_only` 或同步本地文件，并在 DATA_NAMING/README 明示“本地 validator 预期 fail、以 server root 为准”；否则本地用户会误判。
2. **DATA_CARD 仍写 `DPO pairs⊂B_band`（line 252）**：与 DATA_NAMING/usage/RL manifest 已改的“derived from BBAND prompts（503 pairs）”不一致；应同步，避免行数误读（503>481）。
3. **RL_DATA_SPLIT_MANIFEST 表头仍写 `Canonical v2`**（line 8），标题已 v3；统一 v3。
4. **README A6p 行仍写“设计中写作 A6′”**；v3 legacy 已统一 A6p；改为 A6p/A6′ alias 说明即可（P2）。
5. **B_holdout planned**：`D-RL-EVAL-BHOLDOUT` rows=null、overlap pending；文档已要求构建后补 B_band overlap=0 才能用于 held-out 结论。当前未跑，**不得写 held-out 结果**；保持 planned。
6. **Validator 证据/审计深度**：server evidence 是 3 行文本，未附 hashes/命令完整输出；建议在 DATA_NAMING/README 链接该文件，并让 validator 输出 authoritative root/scope；可选在 server 侧保存完整 `--require-files` 输出。
7. **`B_band_local` hash**：已修 16 位；但 DATA_NAMING/README 仍需明确 local_variant 不参与 full（已写，P2）。
8. **D 父组/13-gram**：D1/D2/D 关系已写；A&E 9 个近重复已在 DATA_CARD（低于 2% 警告线），命名/usage 已链接；无需改代码。

## 3. 判定

- **v3 命名方案、alias、server-authoritative 校验：通过**；P0 已无。
- **剩余 P1/P2 为本地 checkout 标注/文档同步/evidence 链接**；不改物理文件名、不改 configs/runner、不需 GPU/重跑实验。
- 本角色未跑 GPU、未改数据；task-79 final 结论：**通过（server-authoritative），附上述 P1/P2**。
