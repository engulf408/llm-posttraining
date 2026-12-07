# 数据集命名统一评审（task-79，2026-12-06）

- 评审人：`auditor2`（只读；未跑 GPU）
- 对象：`docs/design/DATA_NAMING.md`、`reports/DATA_SPLIT_USAGE.md`、`reports/RL_DATA_SPLIT_MANIFEST.md`、`data/DATA_CARD.md`
- 结论：**有条件通过**。

## 1. 编号是否混乱

**是，但统一方向正确。** 旧名同时承载来源/角色/派生关系：
- A / A6 / A6′（A6=GSM8K train；A6′=A 子采样）
- B / B_band / DPO pairs（B_band⊂B；pairs 来自 B_band）
- C（SFT dev） vs D/D1/D2（D 是 RL dev 源，D1/D2⊂D）
- E / E_gsm8k / E_business（E_business⊂E_gsm8k）
- G/H tune、K12 calib、F PPL。

canonical 名 `D-任务-角色-token` 能减少“字母记忆”，方向对；但当前 **规则与示例自相矛盾**，且没有显式画“派生/子集”关系，仍会产生角色歧义。

## 2. P0（必须修文档，不需要改物理文件）

### P0-1 canonical 语法自身不一致

规则只允许：
- 任务 `SFT / RL / BIZ`
- 角色 `TRAIN / DEV / TEST / TUNE / CAL`

但表里出现：
- `D-TEST-E`、`D-TEST-E-GSM8K`：**缺任务字段**；
- `D-RL-PAIRS-BBAND`：角色 `PAIRS` 不在允许列表；
- `D-PPL-F`：任务 `PPL` 不在列表，且无角色；
- `D-DEV-GEN-D2`：任务 `GEN` 不在列表。

必须二选一：
1. 扩展规则：任务允许 `SFT/RL/BIZ/GEN/PPL`，角色允许 `TRAIN/DEV/TEST/TUNE/CAL/PAIRS`，并给出 `D-TEST-E` 这类“无任务/通用 test”的写法；
2. 或重命名这些 canonical，使全部严格符合现有规则。

否则 canonical 表不能作为规范（用户无法判断 `D-TEST-E` 是 task 缺失还是 token）。

### P0-2 E_business 与 E-GSM8K 是子集关系，不是两个独立 test

- `D-BIZ-TEST-500` = E_business 500，来自 E-GSM8K 1,319，**是 E 的子集**；
- 当前表把它列为独立 `D-BIZ-TEST`，容易误读为第二个 test/第二套评测；
- E 只评一次：E_business 是 E 的业务视图，不是独立 holdout；K12 只用于业务阈值，不是 test。
- 必须在 `DATA_NAMING`/`DATA_SPLIT_USAGE` 明确：`E_business ⊂ E-GSM8K`，E 一次评测同时包含主 test 与业务视图；不得把 E_business 当第二个 test。

### P0-3 A6 与 K12 的包含关系必须显式化

- `D-SFT-TRAIN-A6` = GSM8K train 7,473；`D-BIZ-CAL-K12` = 从 GSM8K train 取 200，**K12⊂A6**；
- A6 已见 GSM8K train，因此 K12 业务表排除 A6；A2/RL 未训练 GSM8K，K12 对它们 held-out；
- 当前表只写“K12 来自 GSM8K train”，没有画“K12⊂A6”的派生边；容易被误读为独立数据组，进而高估 held-out 性。
- 必须显式：`K12⊂A6`；A6 只做数据源对照；K12 业务表不含 A6。

## 3. P1

1. **D 父组缺失**：D1/D2⊂D（D=300，D1/D2=150/150），但 canonical 表没有 `D-DEV-RL-D` 源组；建议加一行“D 是源组，不直接训练/评测”，或说明 D1/D2 的 union。
2. **A6′ 派生**：A6′=A 子采样（1599），不是 A6 的子集；`D-SFT-TRAIN-A6P` 命名容易被读成 A6 变体；映射表应写“A6 来自 GSM8K train；A6′ 来自 A 池”。
3. **B_band / pairs 派生**：B_band⊂B；DPO pairs 来自 B_band；规范应画派生链 B→B_band→pairs。
4. **C vs D**：C=SFT selection dev，D=RL dev 源；两者不同源？表中 C DeepMath held-out、D DeepMath/MATH；建议注明是否同源/是否互斥。
5. **legacy alias 大小写**：E_gsm8k vs E_GSM8K；建议统一“legacy 原样、canonical 大写”；禁止新增变体。
6. **物理文件不重命名**：正确；但 `DATA_NAMING` 需和 `DATA_CARD`/`RL_DATA_SPLIT_MANIFEST` 的 canonical 列保持同一套 token；当前 K12/E_business 两处映射需核对。
7. **代码/配置**：不需要改文件名/配置；只加文档映射与派生边；若代码引用 canonical，仅作注释/报告，不改变量名。

## 4. 结论

**有条件通过。**
- 统一方向正确，保留 legacy alias/不重命名物理文件是合理工程选择；
- 但 canonical 语法当前自相矛盾（缺 task/非法 role），且 E_business⊂E-GSM8K、K12⊂A6、D1/D2⊂D、A6′⊂A 等派生/子集关系没有显式画出，会影响 split/泄漏理解；
- 修完 P0-1–P0-3（文档层即可，无 GPU/无代码重构）后可给最终通过。
