# 数据命名统一方案评审（task-79，2026-12-06 16:25）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：`docs/design/DATA_NAMING.md`、`reports/DATA_SPLIT_USAGE.md`、`reports/RL_DATA_SPLIT_MANIFEST.md`、`data/DATA_CARD.md`
- 结论：**不通过**。旧字母表确实混乱、legacy alias/不重命名物理文件的策略合理；但 canonical 方案**没有遵守自己定义的 `D-<任务>-<角色>-<token>` 语法**，且两个关键 split 重叠未记录（K12⊂A6、E_business⊂E），存在泄漏/语义误用风险。可只改文档/映射，不必改代码或文件名。

## 0. 结论摘要

- **旧 A/B/C/D1/D2/E/F/K12 确实乱**：D 与 D1/D2、E 与 E_business、A/A6/A6P、K12 不在字母序列；需要 canonical 层。
- **不重命名物理文件 + legacy alias**：策略合理，代码/config/历史结果不受影响；但需要“别名映射表 + 校验”，不能只靠文档嘴说。
- **canonical 规则不可直接落地**：表里大量名字不满足 §1 的 `D-<任务>-<角色>-<token>`（见 P0-1）。
- **split 重叠未记录**：K12_calib 200/200 全在 A6；E_business 500/500 全在 E（本地题级 prompt hash 独立复算）；当前表未写，存在泄漏/重复评测误读。
- **不必改代码/文件名**；需改命名文档/映射和 manifest/测试。

## 1. P0

### P0-1 canonical 语法自相矛盾，无法落地
`DATA_NAMING.md:9-16` 定义 `D-<任务>-<角色>-<token>`，任务只允许 `SFT/RL/BIZ`，角色只允许 `TRAIN/DEV/TEST/TUNE/CAL`。但实际表：
- `D-DEV-SFT-C`、`D-DEV-RL-D1`、`D-DEV-GEN-D2`：任务 `DEV`、角色 `SFT/RL/GEN` 都不在允许集；
- `D-TEST-E`（只有两段 `TEST/E`）、`D-TEST-E-GSM8K` 等：任务 `TEST`/角色 `E` 不在允许集；
- `D-PPL-F`：任务 `PPL` 不在允许集，且只有两段；
- `D-RL-PAIRS-BBAND`：角色 `PAIRS` 不在允许集（PAIRS 是数据类型，不是 TRAIN/DEV/TEST 角色）。
按当前 §1 词表，只有 `D-SFT-TRAIN-A/A6/A6P`、`D-SFT-TUNE-G`、`D-RL-TRAIN-B/BBAND`、`D-RL-TUNE-H`、`D-BIZ-CAL-K12`、`D-BIZ-TEST-500` 等少数合法。**canonical 表本身不合法，不能作为“统一名”推广。**

期望：二选一并写死：
- (a) 扩词表：任务加 `PPL/PAIRS` 等，角色加 `DEV/TEST/CAL` 的语义；或
- (b) 重命名 canonical：例如 `D-DEV-SFT-C`→`D-SFT-DEV-C`、`D-TEST-E`→`D-E-TEST`? 需统一；`D-RL-PAIRS-BBAND`→`D-RL-TRAIN-BBAND-PAIRS` 或 `D-DPO-TRAIN-BBAND`。
当前最稳：把 split 名统一成 `D-<领域/方法>-<用途>-<token>`，明确任务/角色枚举；不要保留“角色=SPLIT 标签”的模糊。

### P0-2 K12⊂A6、E_business⊂E 未记录
本地题级 prompt hash 独立复算：
- `K12_calib` 200 行，**200/200 与 A6 重叠**（A6=GSM8K train 全量；K12 来自 GSM8K train 代理）；
- `E_business` 500 行，**500/500 与 E 重叠**（E_business 是 E-GSM8K 子集）；
- `RL_DATA_SPLIT_MANIFEST` 没有 K12/A6、E_business/E 这两行交集；`DATA_SPLIT_USAGE` 也没写“K12 对 A6 非 held-out”“E_business 是 E 的子集、不是独立 test”。

影响：
- K12 业务校准若被任何 A6 训练过的模型使用 → 不 held-out（当前业务表排除 A6，但文档没有把这个写成强约束/校验）；
- E_business 与 E 共享 500 题，**“E 只评一次”必须按题级定义**；不能把 E_business 当独立 test 重复报告，也不能用 E_business 调阈值后再用 E 同题主评（business 是同一 E 的 secondary 子集）。

期望：
- manifest 增加 `K12∩A6=200`、`E_business∩E=500`；`DATA_SPLIT_USAGE`/`DATA_CARD` 写明“K12 对 A6 非 held-out，A6 不进业务表；E_business 是 E-GSM8K 子集，不作为独立 E test，business 仅 secondary”；
- 加 K12 vs A6、E_business vs E 的题级 hash 校验（脚本/测试）。

## 2. P1

1. **D 基组无 canonical 条目**：`RL_DATA_SPLIT_MANIFEST` 有 D=300，`DATA_NAMING`/`DATA_SPLIT_USAGE` 只有 D1/D2 子集；D 本身是否还被使用/是否冻结需写清（父集而非实验组）。
2. **DATA_CARD 仍是旧 A–H 主表**：底部只加一段“统一命名”说明，没有 canonical 映射/角色表；与 `DATA_NAMING` 重复且可能漂移。建议在 DATA_CARD 加“canonical↔legacy”小节或引用唯一 manifest。
3. **RL_DATA_SPLIT_MANIFEST 以 legacy 为主**：canonical 只作为 §Canonical 附加；应把 canonical 作为主键、legacy 作为 alias，且加入 K12/E_business/A6/A6P/A6′。
4. **无机器可读 alias/校验**：建议新增 `data/manifests/data_aliases.json`（canonical/legacy/rows/sha/role/heldout_for），并加测试确保所有 configs/scripts 引用的 legacy 都能映射到 canonical；不重命名物理文件即可。
5. **E_business 与 E 的“只评一次”**：`run_rl_eval.sh`/abstention 需要明确 E marker 覆盖两者，或规定 E_business 只在 E 评后作为子集分析；否则同一题被评两次/重复报告。
6. **A 组行数 10,900/唯一 9,219**：组内重复（同题多行）不影响跨 split 泄漏，但 DATA_CARD 的“唯一题数”已写；命名表应区分 rows/unique questions，避免把 10,900 当 10,900 题。
7. **D-TEST-E-MATH500 等子集名**：token 用 `MATH500` 而 legacy `E_math500`，大小写/缩写需统一；`E_gsmsymbolic` vs `D-TEST-E-GSMSYM` 缩写不一致（可接受但需 alias 表）。

## 3. 是否需要改代码/文件名

- **不需要物理重命名**，也不需要改 configs/runner 的 data 路径；legacy alias 策略正确。
- 需要：文档 schema 修正 + `data_aliases.json`/manifest + 题级重叠校验 + DATA_CARD 同步；**若 canonical 词表扩展（P0-1）**，必须在文档中写死枚举并加测试，否则 alias 仍漂移。
- **E/K12 重叠**是命名/角色文档问题，不是代码 bug；但若业务评测真的对 A6 或 E 重复使用，需改 `eval_risk_coverage`/abstention 的 marker/说明（P1）。

## 4. 结论

**不通过**：canonical 方案方向正确，但当前**名字不遵守自己定义的语法**（P0-1），且 **K12⊂A6、E_business⊂E 未记录**（P0-2）；不重命名物理文件是合理的，改文档/映射/校验即可，不必改代码或文件名。修完这两个 P0 后可复审转有条件通过。
