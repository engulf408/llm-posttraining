# 数据命名 v3 最终复核（f654395，auditor3 / task-79 final）

- 只读、未跑 GPU；HEAD `f654395`（`docs(data): polish naming P1 and evidence links`），含 cee2c10/221b0aa；
- 复跑：默认 `check_data_naming.py` → **DATA_NAMING_PASS[SCHEMA]: 22 splits, 6 overlaps**；本地 `--data-root projects/project2-posttrain/data/processed --require-files` → **DATA_NAMING_PASS[SCHEMA+FILES]: 22 splits, 6 overlaps**（exit 0）；server evidence 保留并已在 DATA_NAMING 链接：`reviews/final/data_naming_validation_server_20261206.txt`（root `/workspace/project2-posttrain/data/processed`，命令与 PASS 输出）。
- 独立复算重叠：K12∩A6=200/200、E_business∩E-GSM8K=500/500、A6P∩A=1599/1599、D1/D2=0、E 子集两两 0、A6∩E_gsm8k=0。

> ## 结论：**通过**
> v3 的 P0/P1 已闭环：文法/machine alias、20 原始 split 全 sha、server-only/local_variant、server authoritative root、K12⊂A6/E_business⊂E、A6p、B_band_local 非 canonical、B_holdout planned、README canonical、DPO 派生关系、旧 DPO deprecated、E pass@k secondary 均核过；本地与 server scope 均已写清。剩余仅 P2 文案（README A6p 仍写“设计中写作 A6′”；B_holdout 尚未构建需保持 planned）。

## 1. 已通过

- Schema/文件：22 splits/6 overlaps；本地 `--require-files` 与 server evidence 均 PASS。D1/D2/K12 已标 `server_only`（本地 stale 不参与本地 hash 检查）；B_band/DPO/E/E 子集/E_business server-only；A/A6/A6P/G/B/H/C/D/F 本地 sha 均与声明一致；B_band_local 以 `local_variant`（32 行、NOT canonical、不参与 full）区分。
- 命名/alias：README 已改 `D-*` canonical、MATH-* 仅 design/physical alias；A6p 物理路径正确；DPO pairs 改为 derived from BBAND prompts（503 pairs，不是行子集）；DATA_CARD/RL manifest 已同步；RL manifest 表头 v3；旧 `dpo_pairs_06b.jsonl`（2655）标 deprecated。
- 泄漏/使用：K12 对 A6 非 held-out、业务表排除 A6；E_business 是 E-GSM8K 业务视图、不是第二 test，E pass@1 只评一次；E_math500 pass@k 标 secondary；B_holdout candidates 与 B_band 预声明 overlap 0、B_band_holdout overlap pending（构建后补证）；13-gram 链接 DATA_CARD；B_band_holdout 未构建不得写 held-out 结论。
- 权威 root：DATA_NAMING §8/DATA_SPLIT_USAGE §7 已写 `/workspace/project2-posttrain/data/processed`；本地/服务端 scope 与 evidence 路径明确。

## 2. 剩余 P2（不改变通过）

1. README A6p 行仍写“设计中写作 A6′”；v3 legacy 已统一 A6p，可改为“A6p（历史写作 A6′）”纯文案。
2. `D-RL-EVAL-BHOLDOUT` rows=null/overlap pending：保持 `status:planned/not_used_yet`；构建后必须补 B_band overlap=0、rows/sha 后才能用于 held-out 诊断，当前不得使用。
3. server evidence 为 3 行文本（已链接）；建议最终报告附完整命令输出/日期即可。
4. 本地 validator 对 `server_only` split 不做本地 hash 校验（设计如此）；server evidence 是权威校验，文档已写清。

## 3. 判定

- **通过（final，task-79）**；不需要改物理文件名/configs/runner，无需 GPU/重跑实验。剩余为 P2 文案/planned 数据构建事项。
- 本角色未跑 GPU、未改数据。
