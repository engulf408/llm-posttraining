# 数据集命名统一联合评审（task-79，架构/工件角度）

- 评审人：项目架构师 / architect（task-77 持续工件职责；**只读**、未跑 GPU、未改数据/代码/配置）
- 时间：2026-12-06 16:30（Asia/Shanghai）
- 快照：`HEAD=8a51925 docs(data): unify split naming and legacy alias mapping`；worktree 仅有 untracked 评审文件。
- 对象：`docs/design/DATA_NAMING.md`、`projects/project2-posttrain/reports/DATA_SPLIT_USAGE.md`、`projects/project2-posttrain/reports/RL_DATA_SPLIT_MANIFEST.md`、`projects/project2-posttrain/data/DATA_CARD.md`；并核对实际 `data/processed/` 物理文件、configs/runner 引用、split manifest/overlap。
- 结论：**有条件通过**。方向（legacy alias + 不重命名物理文件 + 文档 canonical）合理，但当前 canonical 规则与示例自相矛盾、alias 表不完整、派生 split/重叠未说明，**尚不足以称为“无歧义、可落地”**；修正以下 P0 后可落地，**不需要**改物理文件名或 configs/runner 路径。

## 1. 旧命名确实混乱（核验成立）

- 实际 processed 目录同时存在三层命名：legacy 字母 `A/B/C/D/E/F/G/H/K12`、设计全名 alias `MATH-TRAIN/MATH-RLHF-TRAIN/MATH-SELDEV/MATH-RLHFDEV/MATH-TEST/MATH-PPL/TUNE-G/TUNE-H`、以及文件大小写差异 `A6p.jsonl`；另有 `B_band.jsonl`、`dpo_pairs_06b_band.jsonl`、`E_business.jsonl`、`K12_calib.jsonl`、`B_band_local.jsonl`。
- configs/runner/src 仍大量引用 legacy 文件名（如 `A.jsonl`、`B_band.jsonl`、`D1.jsonl`、`dpo_pairs_06b_band.jsonl`、`K12_calib.jsonl`、`E_business.jsonl`），而新文档使用 canonical 名；不统一确实会造成三重映射负担。
- 旧 A–H 编号把“来源/角色/行数”混在一起，无法从名字看出 train/dev/test/tune/cal；统一命名方向正确。

## 2. P0（不修不能称“可落地/无歧义”）

### P0-1 canonical 语法与表格示例自相矛盾

`DATA_NAMING.md` 声明：

```text
D-<任务>-<角色>-<稳定 token>
任务：SFT / RL / BIZ
角色：TRAIN / DEV / TEST / TUNE / CAL
```

但表中大量 canonical 名不满足该文法：

| 当前 canonical | 问题 |
|---|---|
| `D-DEV-SFT-C` | 任务=DEV（不在 SFT/RL/BIZ）；角色=SFT（不在角色表）；应为 `D-SFT-DEV-C` 或等价一致顺序 |
| `D-DEV-RL-D1` | 任务=DEV、角色=RL，均不在各自枚举；与 `D-DEV-SFT-C` 同为“任务/角色倒置” |
| `D-DEV-GEN-D2` | 任务=DEV、角色=GEN，均不在枚举 |
| `D-RL-PAIRS-BBAND` | 角色=PAIRS 不在 TRAIN/DEV/TEST/TUNE/CAL；若允许 PAIRS，必须写进语法 |
| `D-TEST-E` / `D-TEST-E-GSM8K` | 任务=TEST、角色=E，均不在枚举；且 `D-TEST-E-GSM8K` 有 4 个 token，与“3 组件”文法冲突（token 含连字符后无法解析） |
| `D-PPL-F` | 任务=PPL 不在 SFT/RL/BIZ；角色=F 不在枚举 |

**后果**：同一条命名规范下，读者无法判断 `D-DEV-SFT-C` 是“dev 任务/SFT 角色”还是“SFT 的 dev 子集”；`D-TEST-E-GSM8K` 的 token 边界不可解析；自动校验/未来 alias 解析无法实现。这是 P0，不是措辞问题。

**关闭条件**：固定文法与 token 分隔符（建议 token 用 `_` 或固定第 5 段），并选一种顺序重写全部 canonical：
- 若统一为 `D-<task>-<role>-<token>`：`D-SFT-DEV-C`、`D-RL-DEV-D1`、`D-GEN-DEV-D2`（GEN 需加入 task 或改用 RL/EVAL）、`D-RL-TRAIN-BBAND-PAIRS` 或把 PAIRS 列入 role；
- E 建议 `D-EVAL-TEST-E` / `D-EVAL-TEST-E_GSM8K`（EVAL 加入 task，token 用 `_`），或采用明确的定长字段；
- PPL 用 `D-EVAL-PPL-F` 或 `D-PPL-TEST-F`，不要留 `D-PPL-F`。

### P0-2 legacy alias 表不完整，当前不足以保证可复现

`DATA_NAMING.md` 只列 canonical↔字母 alias，但实际存在且会影响复现的名字未覆盖：

- 设计全名 alias：`MATH-TRAIN.jsonl`、`MATH-RLHF-TRAIN.jsonl`、`MATH-SELDEV.jsonl`、`MATH-RLHFDEV.jsonl`、`MATH-TEST.jsonl`、`MATH-PPL.jsonl`、`TUNE-G.jsonl`、`TUNE-H.jsonl`（与 A–H 物理文件并存；当前哈希相同，见 §4）；
- 物理文件名与字母 alias 不完全同名：`A6p.jsonl`（alias 写 A6′）、`K12_calib.jsonl`（alias K12）、`E_business.jsonl`（alias E_business）、`dpo_pairs_06b_band.jsonl`（alias DPO pairs）、`B_band.jsonl`（alias B_band）、`B_band_local.jsonl`（完全未记录）；
- 父文件 `D.jsonl` 无 canonical 行（只有 D1/D2），但 RL manifest 有 D；`RL_DATA_SPLIT_MANIFEST.md` 的 `E_* -> D-TEST-E-*` 通配会把 `E_business` 误映射到 `D-TEST-E-business`，与其单独行 `D-BIZ-TEST-500` 冲突；
- `DATA_NAMING.md` §3 称“代码/配置暂保留 legacy 文件名，**不加 alias 文件**”，但 `build_splits.py` 实际生成 `MATH-*` 等物理 alias（hardlink/copy），文档与实现矛盾。

**后果**：只写“旧字母是 alias”不足以让读者从 canonical 找到实际文件，也无法验证 alias 是否同步；`B_band_local`、`A6p`、`E_business`、`K12_calib` 仍会出现“文档叫什么/实际文件叫什么”的歧义。

**关闭条件**：建立**唯一权威、机器可读的映射**（如 `data/manifests/data_naming_aliases.json`），每行至少：
`canonical / task / role / token / legacy_letters / physical_path / design_alias_path / rows / sha256 / derived_from / notes`；
并在文档中声明该文件为唯一映射来源；`configs/runner` 可继续使用 legacy 物理路径，但需在 `DATA_NAMING` 注明“执行路径仍是 legacy 文件名，映射由 manifest 校验”。如果坚持“不加 alias 文件”，至少必须把上述全集完整列在 DATA_NAMING 表（含物理路径和设计全名），并加 CPU 测试校验表与磁盘文件一致。

### P0-3 派生 split/重叠未标注，canonical 名误导为独立集合

实际重叠（本次用 question_hash 复算）：

| 组对 | 交集 | 实际关系 |
|---|---:|---|
| A6 vs K12_calib | **200/200** | `D-BIZ-CAL-K12` 是 A6（GSM8K train，SFT 训练）的 200 子集；K12 manifest 明确 source=A6 |
| E vs E_business | **500/500** | `D-BIZ-TEST-500` 是 E 的 500 子集（E_gsm8k 500） |
| E_gsm8k vs E_business | **500/500** | E_business manifest source=E_gsm8k |
| A vs A6p | **1599/1599** | A6′/A6P 是 A 的 token 对齐子采样（设计内派生） |
| D vs D1 / D vs D2 | 各 150 | D1/D2 是 D 的 dev 子集 |

`DATA_NAMING`/`DATA_SPLIT_USAGE` 把 `D-BIZ-TEST-500` 写成“业务 coverage/risk 业务代理”，但未说明它是 E_gsm8k 子集；`D-BIZ-CAL-K12` 未在 canonical 表旁注“source=A6、与 A6 重叠”；`D-TEST-E*` 的 E-once 规则未覆盖 E_business 的派生关系。**这不是新训练泄漏**（E_business 是 test 子集，K12 只评不用 GSM8K 训练的模型），但会让读者误以为 K12/E_business 是独立业务 test，进而误用/重复评测。`D-DEV-*` 与 D1/D2 的父子关系也未在命名表说明。

**关闭条件**：在 canonical 表加 `derived_from / overlap / allowed_use` 列；明确：
- `D-BIZ-TEST-500` = `D-TEST-E-GSM8K` 的 500 子集，仅业务 coverage/risk，不能当独立 test 或二次 E；
- `D-BIZ-CAL-K12` = A6 的 200 子集（与 SFT train 重叠），只用于不训练 GSM8K 的模型（A2/BC/DPO/PPO/GRPO/DAPO），不得用于 A6/任何见过 GSM8K 的模型；
- `D-SFT-TRAIN-A6P` 是 A 的 token 对齐子采样（预期重叠 1599），不是泄漏；
- `D-DEV-RL-D1/D2` 是 D 的 dev 子集（各 150），不是独立训练池。

### P0-4 同一 split 的物理 alias 文件可能漂移

`build_splits.py` 的 `write_with_alias` 先 `os.link`，失败则 `shutil.copyfile`；当前 `A/MATH-TRAIN` 等 8 对哈希相同（本次核对），但若之后只重建一侧，copy fallback 会留下不一致；文档没有“物理 alias 必须同 hash”的校验。**不重命名物理文件本身可以接受，但必须把 alias 一致性纳入测试**（否则所谓“不重命名”会变成两份可漂移文件）。建议：保留一个物理主文件，alias 用 hardlink/相对 symlink，并加 hash 相等断言；或删除设计全名 alias，只保留 legacy + canonical 文档映射。

## 3. 是否必须改 configs/runner？物理文件不重命名是否留歧义？

- **不必改 configs/runner 的数据路径/文件名**：现有 runner/config 引用 legacy 物理路径（`A.jsonl`、`B_band.jsonl`、`D1.jsonl` 等）；如果坚持“不重命名物理文件”，执行路径保持 legacy 是对的，改名反而破坏已跑结果和现有 config。
- **但必须增加**：
  1. 一份权威映射 manifest（canonical↔legacy↔物理路径↔derived_from），供 docs/报告/runner 注释引用；
  2. CPU 测试：映射表覆盖所有 processed `.jsonl`、alias 对 hash 一致、canonical 不重复、旧 A–H 名不再新增；
  3. 文档声明“执行路径仍是 legacy 物理文件名；canonical 只用于文档/报告”，避免有人按 canonical 名去 `data/processed/` 找文件。
- **物理文件不重命名会留下歧义**：会——在当前 alias 表不完整、`MATH-*`/A6p/B_band_local 未记录、`E_*` 通配与 E_business 冲突的情况下，读者无法确定 canonical 对应的磁盘文件；这不是“不重命名”本身的问题，而是**映射未闭环**。补齐 P0-2/P0-4 后，不重命名可以接受；不需要为了命名去动已跑数据。

## 4. 可复现性/路径核验（本次只读核对）

- 8 对 legacy/design alias 当前 sha256 相同（A/MATH-TRAIN、B/MATH-RLHF-TRAIN、C/MATH-SELDEV、D/MATH-RLHFDEV、E/MATH-TEST、F/MATH-PPL、G/TUNE-G、H/TUNE-H）；但 `write_with_alias` 的 copy fallback 仍是漂移风险。
- configs/runner 使用 legacy 路径（如 `configs/server/tuning/rl_fix/*.yaml` 的 `B_band.jsonl`/`dpo_pairs_06b_band.jsonl`/`D1.jsonl`、`configs/server/tuning/*.yaml` 的 `tuning_split: TUNE-G/TUNE-H`），改 canonical 需全链路同步，成本高且无必要；保持 legacy + 映射即可。
- `RL_SPLIT_MANIFEST.json`/`splits_manifest.json` 仍用 legacy 名；新 canonical 没有机器可读对应关系；`DATA_CARD.md` §8.2 的“设计全名别名”表是第三套名字，需与 canonical 表合并成唯一映射。
- `E_business`/`K12_calib` 的实际源文件/重叠已在 §2 P0-3 给出；当前 full 使用 `B_band`/`dpo_pairs_06b_band`/`D1`/`E`，这些 canonical 名与物理路径可对应，但文档未列出物理路径。

## 5. P1（可随后处理）

1. `D.jsonl`（RLHF dev 父集）缺 canonical；`B_band_local.jsonl` 未记录；`A6p` 大小写与 canonical `A6P` 不一致，表应写物理文件名。
2. `DATA_NAMING` 表行数/角色列可增加“物理路径”“derived_from”；`DATA_SPLIT_USAGE` 的“题级互斥 A/B/C/D/H/E”应注明派生例外（A6p⊂A、K12⊂A6、E_business⊂E、D1/D2⊂D）。
3. `RL_DATA_SPLIT_MANIFEST.md` 的 `E_* -> D-TEST-E-*` 改为显式子集行（含 E_business 单独映射），避免通配误读。
4. `DATA_CARD.md` §8.2 的“设计全名别名”和 `DATA_NAMING` 的 canonical/legacy 三套名字需统一说明；建议 DATA_CARD 只保留“物理文件 + 权威映射链接”，避免再维护第三套表。
5. 新 canonical 名若要进入未来 PREREG/report（当前只在三份新文档），需同步更新 `docs/00_index`/reports INDEX 和旧报告中的引用；本轮未改，属后续维护。
6. 物理文件不重命名时，建议在 `data/README.md` 明确“data/processed 文件名保持不变；canonical 仅文档层；不要按 canonical 直接拼路径”。

## 6. 结论

- **旧编号确实混乱**：成立（三层命名 + configs/runner legacy + 多 alias 文件）。
- **canonical 方案方向正确，但当前不够清晰/无歧义**：语法与示例矛盾、角色/任务枚举不全、token 连字符导致解析歧义——P0-1。
- **legacy alias 当前不足**：缺设计全名/物理路径/B_band_local/E_business/K12/DPO pairs 的完整映射与机器校验——P0-2；`E_*` 通配与 E_business 冲突。
- **必须改 configs/runner 吗**：不必改文件路径/物理名；但必须加权威映射 + CPU 校验 + runner 注释，否则不可复现。
- **物理文件不重命名是否留歧义**：当前会；补齐映射/hash 校验后可接受，无需为命名重命名数据。
- **split 混用/泄漏**：当前 full 的 B_band/DPO pairs/D1/E 使用无新增训练泄漏；但 K12⊂A6、E_business⊂E/E_gsm8k、A6P⊂A、D1/D2⊂D 为派生重叠，必须在 canonical 表/使用表显式标注，否则会被误当独立集合，E-once/K12 业务结论有误用风险。

**最终：有条件通过。** 关闭 P0-1（文法/枚举/解析）、P0-2（完整权威 alias 映射 + 机器校验）、P0-3（派生/重叠与 allowed_use）、P0-4（alias 文件 hash 一致性）后可落地；不需要重命名物理文件，也不需要改 runner/config 的数据路径（但必须补映射和测试）。本报告只读、未跑 GPU、未改数据/配置。

## 7. 审查期间工作区并发草案（2026-12-06 16:40，未在 HEAD 8a51925）

审查后工作区出现未提交修改：`docs/design/DATA_NAMING.md`、`DATA_SPLIT_USAGE.md`、`RL_DATA_SPLIT_MANIFEST.md` 已改，另有未跟踪 `projects/project2-posttrain/data/data_aliases.json`。初步核对（**不改本次对 HEAD 的结论；以下为草案风险提示**）：

- ✅ 草案已把 domain 扩为 `SFT/RL/GEN/EVAL/PPL/BIZ`、role 扩为 `TRAIN/DEV/TEST/TUNE/CAL/PAIRS/EVAL`，名称重排为 `D-SFT-DEV-C`、`D-RL-DEV-D/D1`、`D-GEN-DEV-D2`、`D-EVAL-TEST-E*`、`D-PPL-EVAL-F`、`D-BIZ-TEST-EBUSINESS`，基本回应 P0-1；`data_aliases.json` 有 `splits/edges/known_overlaps`，基本回应 P0-2/P0-3。
- ❌ **`data_aliases.json` 的 `D-SFT-TRAIN-A6P` path 写成 `data/processed/A6P.jsonl`，实际物理文件为 `A6p.jsonl`**（Windows 大小写不敏感掩盖；服务器 Linux 大小写敏感会失败）。必须改成实际大小写或统一重命名（当前不重命名方案下应写 `A6p.jsonl`）。
- ❌ 草案仍缺 `sha256`、设计全名 alias（`MATH-*`/`TUNE-*`）与 `B_band_local` 映射；P0-4 alias 同 hash 测试尚未见。
- ❌ `data_aliases.json` 未 tracked（`??`），docs 已引用 `data/data_aliases.json`；若不提交，文档链接/映射在其他 checkout 不可复现。
- 建议：修 A6P 大小写 → 补 sha256/设计 alias 全集 → 加 CPU 校验（映射文件存在、path 大小写不敏感仅 Windows 不允许作为唯一验证、alias hash 相等）→ 提交 docs+manifest → 再复核。**在草案 commit 前，本报告仍给有条件通过；草案不能替代已提交工件。**

> 草案只是并发工作区状态，不是本报告结论的一部分；本报告按 HEAD 8a51925 + 实际 processed 目录核验。

## 8. v3 最终复评（2026-12-06 16:50，HEAD 6b5e0cb）

**结论：有条件通过。** v3 已关闭上一轮 P0-1（文法/枚举/解析）、P0-3（派生/重叠/allowed_use）、A6P 大小写；但 **alias manifest 的完整性与校验强度仍有两个 P0**，不能把 `DATA_NAMING_PASS` 直接当成可复现证明。

### 已核通过

- `docs/design/DATA_NAMING.md` v3：文法固定 `D-domain-role-token`，domain=`SFT/RL/GEN/EVAL/PPL/BIZ`、role=`TRAIN/DEV/TEST/TUNE/CAL/PAIRS/EVAL`、token=`^[A-Z0-9]+$`（无连字符）；20 个 canonical 全部匹配该正则（本次独立跑 `check_data_naming.py` = PASS）✅。
- `data_aliases.json` tracked（不再 `??`）；20 splits 均有 `legacy/physical/domain/role/allowed_use`；A6P→`A6p.jsonl` 已修正；design aliases（MATH-*/TUNE-*）覆盖 A/B/C/D/E/F/G/H；`derived_from` 覆盖 A6P⊂A、BBAND⊂B、DPO pairs⊂BBAND、D1/D2⊂D、E 子集⊂E、E_business⊂E-GSM8K、K12⊂A6 ✅。
- `known_overlaps` 含 K12∩A6=200、E_business∩E-GSM8K=500、A6P∩A=1599、D1∩D2=0；文档 §4/§5 明确 E_business 不是第二次 E、K12 对 A6 非 held-out ✅。
- 物理文件存在性：A/A6/A6p/B/C/D/D1/D2/E/E_gsm8k/E_math500/E_gsmsymbolic/E_livemathbench/F/K12/E_business/G/H 在本地存在；A6p 路径大小写正确；configs/runner 继续用 legacy 路径，**无需改数据路径/物理文件名** ✅。

### 剩余 P0（有条件通过的条件）

1. **`sha256_16` 只填了 10/20**：A6、A6P、G、H、E_gsm8k、E_math500、E_gsmsymbolic、E_livemathbench、F、E_business 为 `null`。本次实测这些文件 sha256_16 可计算（如 A6=`e7f58bd0805d3dc7`、A6P=`176a4868cf37a33a`、F=`8ef5fabe2726688c`、E_business=`b2ffd801b505e998`），应补全或明确“服务端数据未在 checkout”。
2. **`check_data_naming.py` 的 PASS 范围不足**：它只校验 schema/grammar/重复 legacy/重复 physical/known_overlaps 字段，**不检查 physical 路径是否存在、sha256 是否匹配实际文件、design alias/物理 alias 是否同 hash、docs 与 manifest 是否一致**；因此 `DATA_NAMING_PASS` 不能证明 alias 可复现。需加：存在性/大小写（Linux 敏感）、hash 比对、alias 文件 hash 一致、manifest↔文档 canonical 集一致。
3. **`B_band_local.jsonl` 被错误列为 canonical BBAND 的 physical alias**：manifest 把 `data/processed/B_band_local.jsonl` 与 `data/processed/B_band.jsonl` 都列为 `D-RL-TRAIN-BBAND`；但本地 `B_band_local.jsonl` 只有 **32 行、sha16=0dcaf23e1022ca2d**，而 canonical BBAND 为 **481 行、sha16=04c85336…**；`B_band.jsonl` 本地不存在（服务端）。这会让读者把本地 32 行 smoke 子集当成 canonical 481 行数据。必须移出 canonical physical 列表，或单独建 `B_band_local` 的 local-only entry 并禁用分析。
4. **`B_band.jsonl`/`dpo_pairs_06b_band.jsonl` 本地不存在**：manifest 的 physical 路径引用服务端文件；应在 entry 标 `server_only: true` 或在 validator 区分 local/server，避免本地校验 PASS 但实际文件不可用。另 `DATA_NAMING` §5 “不加 alias 文件”与 build_splits 实际生成 MATH-*/TUNE-* alias 矛盾，措辞需改（“不新增 alias；现有设计 alias 保留，以 manifest 为准”）。

### P1

- `RL_DATA_SPLIT_MANIFEST.md` 只列 8 个 canonical + 一行“其余见 manifest”，本身不算错，但建议直接链接 manifest 并说明完整性由 manifest 校验。
- `DATA_CARD.md` §8.2 设计全名 alias 表与 v3 映射可合并为引用，减少第三套表。
- `data_aliases.json` 的 design_aliases 只有名字没有路径；如需物理定位，应加 `design_alias_paths` 或明确“设计名已由 build_splits 生成 MATH-*.jsonl / TUNE-*.jsonl”。
- validator 建议增加 `--root` 支持本地/服务端两套根路径，避免服务端文件缺失导致本地 PASS 但 CI 误判。

### 结论

- **通过/有条件/不通过：有条件通过。** v3 解决了命名文法、A6P 大小写、派生重叠三大问题；**余下 P0 是 manifest 的 sha 完整性、B_band_local 误映射、validator 只做 schema 校验**。
- 修 P0-1..P0-4 后可给最终通过；**不需要重命名物理文件，不需要改 configs/runner 数据路径**。当前 HEAD 6b5e0cb 的 `check_data_naming.py` PASS 不能单独作为可复现证明。
- 本轮只读、未跑 GPU、未改数据/配置。

## 9. v3 最终提交 eba4352 复评（2026-12-06 17:00）

**结论：有条件通过。** 命名 v3 的语法/映射/重叠已基本闭环，A6P 大小写已修、B_band_local 已单列 local_variant、20 splits sha 已填；但**本地 `--data-root` 校验仍失败**，说明“20 splits 全部 sha256_16”目前是**服务端哈希**，与本地 checkout 数据不一致，且 validator/local_variant 仍有实现错误；不能仅凭默认 `PASS[SCHEMA]` 给最终通过。

### 已核通过

- 默认 `check_data_naming.py` = `DATA_NAMING_PASS[SCHEMA]: 20 splits, 4 overlaps` ✅；
- 20 个 canonical 全部符合 `D-domain-role-token`，token 无连字符；A6P→`A6p.jsonl`；B_band_local 不在 canonical physical，改为 `local_variant`（32 行/non-canonical）✅；
- K12⊂A6、E_business⊂E-GSM8K、A6P⊂A、D1/D2⊂D、E 子集⊂E 的 derived_from/known_overlaps/allowed_use 已在 manifest/docs 声明；`DATA_NAMING` §5 已改为“只维护 data_aliases.json 一份映射”✅；
- 本地 A6/A6P/G/H/F/A/B/C/D/D1/D2/E/K12 的 manifest sha 与实际文件一致（本次抽核）✅。

### 剩余 P0（v3 最终通过的条件）

1. **`--data-root` 本地校验失败**：本地执行
   `python projects/project2-posttrain/scripts/check_data_naming.py --data-root projects/project2-posttrain/data/processed`
   返回 `DATA_NAMING_FAIL`：
   - `B_band.jsonl`、`dpo_pairs_06b_band.jsonl` 本地不存在（服务端文件），但 manifest 未标 `server_only`；
   - `E_gsm8k/E_math500/E_gsmsymbolic/E_livemathbench/E_business` 的 manifest sha 与本地实际文件不一致（server 实算值 vs 本地旧文件），但 manifest 未声明 server-only/authoritative root；
   - `B_band_local` local_variant 的 `sha256_16="0dcaf23e"` 只有 8 位，validator 拿完整 16 位比较 → 报 `0dcaf23e1022ca2d != 0dcaf23e`（validator 自身/local variant 记录的 P0 bug）。
2. **本地/服务端数据权威性未定义**：`data_aliases.json` 的 sha 来自服务器，但本地 processed 数据不是同一版本；必须显式声明 authoritative root（server）并给 server-only entry，或让本地数据与 manifest 对齐；否则“全部 sha”在本地不可复现验证。
3. **默认 `PASS[SCHEMA]` 不能作为最终证据**：最终签核应记录 `--data-root <authoritative>` 的 `PASS[SCHEMA+FILES]` 输出；当前本地没有该 PASS，说明 claim 未闭环。
4. **server-only 标记缺失**：`B_band`/`dpo_pairs`（以及若 E 子集以 server 为准）需 `server_only: true`/`authoritative: server`；validator 应在 `--data-root local` 时明确 skip/require，不应报“missing physical file”与 hash mismatch 混在一起。
5. **local_variant hash 长度 bug**：补全为 16 位（`0dcaf23e1022ca2d`）或 validator 统一截断；目前默认 PASS 不检查 local_variant，只有 `--data-root` 才暴露。

### P1

- `design_aliases` 只有名字、无路径/hash；validator 未验证 `MATH-*`/`TUNE-*` alias 文件与 canonical primary 同 hash。
- `DATA_NAMING` §6 仍列出 `B_band_local`（标准 §5 已说明非 canonical；可接受，但建议只出现在 local_variant 说明中，并显式“debug only”）。
- `check_data_naming.py` 未做 docs↔manifest canonical 集一致性检查；本轮人工核对 4 份文档未发现旧 canonical 残留（RL manifest 只列 8 个并引用 manifest，属可接受）。
- `DATA_CARD` 的设计全名 alias 表与 canonical manifest 可合并引用，减少第三套表。

### 最终答复

- **通过/有条件/不通过：有条件通过。**
- 命名 v3 的语法、A6P 大小写、B_band_local 单列、overlaps/allowed_use 已通过；**剩余 P0 是“本地 data-root 校验 FAIL / server-only 未声明 / local_variant 8 位 hash bug / 默认 PASS[SCHEMA] 不能证明可复现”**。
- 修复后（并用 authoritative data-root 跑出 `PASS[SCHEMA+FILES]`）可给最终通过；**不需要改物理文件/configs/runner 路径**。本轮只读、未跑 GPU、未改数据/配置。

## 10. 最终提交 221b0aa 复评（2026-12-06 17:15）

**结论：有条件通过（接近通过；仅剩本地/权威 root 声明与 D1/D2/K12 一致性一项 P0）。**

### 已核通过

- 证据 `reviews/final/data_naming_validation_server_20261206.txt`：`DATA_NAMING_PASS[SCHEMA+FILES]: 22 splits, 6 overlaps`，root=`/workspace/project2-posttrain/data/processed`，command=`--data-root data/processed --require-files`；该证据已 tracked ✅。
- 22 splits/6 overlaps：新增 `D-RL-EVAL-BHOLDOUTCAND`（800，planned/server_only）与 `D-RL-EVAL-BHOLDOUT`（planned，pending build）；`D-RL-PAIRS-BBAND` 仍 derived from BBAND；`B_holdout` 的 overlap 标 pending/planned，未伪装成已构建 ✅。
- 语法：22 个 canonical 仍匹配 `D-domain-role-token`，token 无连字符；默认 `check_data_naming.py` = `PASS[SCHEMA]`；`B_band/DPO/E/E_business` 已 `server_only:true`；`B_band_local` local_variant 已 16 位（`0dcaf23e1022ca2d`），默认 schema 不报错；docs 未发现旧 canonical 残留 ✅。
- `D1/D2/K12` 的 manifest sha 已改 server 值（900b/fad8/e92f）；docs `RL_DATA_SPLIT_MANIFEST` 同步；`DATA_NAMING` §5 保持“只维护 data_aliases.json 一份映射”；`data/README` 已将 MATH-* 降为 design alias ✅。

### 剩余 P0（唯一阻塞）

**本地 `--data-root` 仍 FAIL**：

```text
python projects/project2-posttrain/scripts/check_data_naming.py \
  --data-root projects/project2-posttrain/data/processed --require-files
→ DATA_NAMING_FAIL
 - hash mismatch D-RL-DEV-D1: 8b5c3f273a44eb2d != 900b4beccd624ce2
 - hash mismatch D-GEN-DEV-D2: 4e8c3ecec2f7e031 != fad8cf530cd031b0
 - hash mismatch D-BIZ-CAL-K12: 39a033163d1e6190 != e92fbecc82007523
```

原因：manifest 已改**服务器实际哈希**，但本地 checkout 的 D1/D2/K12 仍是旧文件；这三项没有 `server_only`/local_variant 标记，docs 也没有明确“权威 root=server，本地 processed 可能 stale/需重建”。因此：
- server evidence PASS 成立（权威 server）；
- **本地 `--data-root` 仍不可作为可复现证明**，与上一轮 P0 同类，只是对象从 B_band/E 变成了 D1/D2/K12；
- 默认 `PASS[SCHEMA]` 不覆盖该问题。

### 关闭条件

1. 在 `data_aliases.json`/docs 明确 `authoritative_root=/workspace/project2-posttrain/data/processed`（并说明本地 processed 非权威、需重建/比对）；或
2. 给 D1/D2/K12 加 `server_only`（若本地副本不作为 canonical）或 `local_variant`（保留本地旧 hash 并标非 canonical）；或
3. 重建/同步本地 D1/D2/K12 使本地 `--data-root --require-files` PASS；
4. 在最终报告记录两种验证命令的 scope（`PASS[SCHEMA]` 仅结构；`PASS[SCHEMA+FILES]` 才数据验证）。

### P1

- `B_holdout` planned entry `rows=null/sha=null` 可接受（有 status planned/pending overlap note），但 full/后续使用时需补 build 后 hash/overlap。
- `design_aliases` 仍只有名字无路径/hash；validator 未验证 MATH-*/TUNE-* alias 同 hash。
- `DATA_CARD`/RL manifest 与 data_aliases 的散表可继续收口，但不阻塞。
- server evidence 仅一行文本；建议附 command/日期/exit code/环境（当前已有 command/root，可接受）。

### 最终答复

**有条件通过。** 命名 v3 的语法、22 splits/6 overlaps、B_holdout planned、server_only、B_band_local、A6P、pairs derived、docs 口径均已核通过；**唯一 P0 是“D1/D2/K12 本地旧文件 vs server 新 sha 未标记/未说明权威 root，导致本地 --data-root 仍 FAIL”**。只需明确 authoritative root 并处理 D1/D2/K12（server_only/local_variant/重建三选一），即可最终通过；无需重命名物理文件或改 configs/runner 路径。本轮只读、未跑 GPU、未改数据/配置。

## 11. cee2c10 最终复评（2026-12-06 17:25）

**结论：通过（final）。** 上轮唯一 P0 已关闭。

### 最终核验

- `HEAD=cee2c10`（`docs(data): declare server authoritative root for stale local splits`），worktree 仅 untracked 评审文件。
- `D-RL-DEV-D1` / `D-GEN-DEV-D2` / `D-BIZ-CAL-K12` 均已 `server_only: true` + `server_note`（“server hash is authoritative; local checkout may be stale”）；本地旧文件不再被误当 canonical。
- docs 明确 `authoritative root = /workspace/project2-posttrain/data/processed`；`DATA_NAMING` §8 与 `DATA_SPLIT_USAGE` §7 均说明本地 checkout 可能 stale，最终以 server `PASS[SCHEMA+FILES]` 为准；本地 `--data-root` 只校验非 server_only split。
- **本地 validator 复跑**：
  - 默认：`DATA_NAMING_PASS[SCHEMA]: 22 splits, 6 overlaps`；
  - `--data-root projects/project2-posttrain/data/processed --require-files`：`DATA_NAMING_PASS[SCHEMA+FILES]: 22 splits, 6 overlaps`（上轮 D1/D2/K12 hash mismatch 已消失）。
- server evidence 保留且 tracked：`reviews/final/data_naming_validation_server_20261206.txt` = `DATA_NAMING_PASS[SCHEMA+FILES]: 22 splits, 6 overlaps`，root/command 明确。
- 语法（22 canonical/token 无连字符）、B_holdout planned、B_band_local local_variant、A6P 大小写、DPO pairs derived、K12⊂A6/E_business⊂E-GSM8K 均保持；`check_links` PASS。

### P1（不阻塞最终通过）

1. `B_holdout`/`B_holdout_candidates` 仍 planned（rows/sha 未齐、overlap pending）；使用时需补 build 后文件、hash、与 BBAND 交集=0 证据。
2. `design_aliases` 仍只有名字无路径/hash；validator 未验证 `MATH-*`/`TUNE-*` alias 与 canonical primary 同 hash。
3. server evidence 为一行文本；建议附日期/退出码/commit，便于长期审计。
4. 本地 stale 文件与 server canonical 的差异已声明，但未来本地重建后应更新 local variant/说明，避免两套数据长期分叉。

### 最终答复

- **通过/有条件/不通过：通过（final）。**
- 命名 v3 在工件/可复现角度满足：canonical 文法唯一、22 splits/6 overlaps、legacy/physical/design alias 单一映射、server/本地权威 root 明确、validator 双 scope PASS、B_holdout planned 与派生重叠均已声明；**不需要重命名物理文件，也不需要改 configs/runner 路径**。
- 后续只保留 P1（B_holdout 落地、design alias hash、server evidence 元数据）作为 full/后续报告维护项。本轮只读、未跑 GPU、未改数据/配置。
