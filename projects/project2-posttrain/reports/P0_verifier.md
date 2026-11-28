# P0 Verifier 报告（2026-11-28）

> 角色：verifier 工程师；范围：**本地 CPU**，不租卡、不跑 GPU 训练/评测。
> 交付：`src/reward_verifier.py`、`src/eval_verifier.py`、`tests/test_verifiers.py`、本报告。
> 边界：未修改 `docs/design/current/`、`scripts/`、`configs/`、`data/`；未 `git commit`（由 Lead 统一提交）。

## 0. 结论

- 两套 **代码路径独立** 的 verifier 已实现：训练 reward（stdlib-only）与评测 math_verify
  （含独立 sympy/正则 fallback）。
- 单测：`tests/test_verifiers.py` **173 passed / 0 failed**（1.1 s）；项目 2 全部测试
  **199 passed / 0 failed**。
- 标准 case **61 个**：reward 与 eval(math_verify) **61/61 一致（100%）**；eval fallback
  也 **61/61 一致**。
- `math_verify` **0.9.0 安装成功**，版本通过 `importlib.metadata` 记录，无安装 blocker。
- 本地 gold 回放：GSM8K dev 前 40 题 × 8 检查 = **320 checks 全通过**；MATH-500 test 前
  20 题 × 6 检查 = **120 checks 全通过**。
- 已知差异 **6 条**已在下表锁定（不混入标准一致率），不属于 P0 blocker。

## 1. 实现说明

### 1.1 `src/reward_verifier.py`（训练 reward verifier）

- 只依赖标准库（`re` / `fractions` / `decimal` / `unicodedata`），**不 import**
  `math_verify` / `sympy` / `torch`；训练 rollout 时可作为规则 reward 直接调用。
- 输入：`pred` 模型输出全文；`gold` 为 GSM8K 全文（含 `####`）、MATH 全文（含
  `\boxed{}`）或 DeepMath 的纯答案字符串。
- 答案抽取（取**最后答案**）：
  1. 最后一个 `\boxed{...}`（含 `\fbox`）；
  2. 最后一个 `#### ...`；
  3. 最后一个 `final answer is` / `answer:` / `答案是` / `答案：`；
  4. 最后一行兜底：整行数值/公式，或行内最后一个数学 token；
  5. 最后一个 marker 为空（如 `####`、`\boxed{}`）时判 **pred parse-fail**，不回退到更早数字。
- 数值归一化：
  - 千分位逗号：`1,234 → 1234`；
  - 百分号：`25% → 0.25`、`12.5% → 0.125`；
  - 小数/科学计数：`36.0`、`3.50`、`1e3`；
  - 分数：`a/b`、`\frac{a}{b}`、`\dfrac`、`\tfrac`、`\cfrac`、混合数 `1 1/2`；
  - 负数/Unicode 负号：`-5`、`−5`；货币：`$1,200`、`£`/`€`/`¥`/`₹`；
  - 单位：`36 students`、`3.5 kg`、`12 cm^2`、`5 dollars`；
  - 内部用精确 `Fraction` 比较；数值容差 **1e-4**；`extract_answer` 对有限小数输出小数
    （`0.5`、`3.5`），对循环小数输出最简分数（`1/3`）。
- 非数值：LaTeX 符号做 `\dfrac→\frac`、去 `\left/\right/\cdot/\times/\div`、去空白后
  **精确匹配**；普通文本 casefold + 去尾标点后**精确匹配**。不进行符号运算（见 §4）。
- 四态状态（`VerifyResult`）：
  - `correct` / `incorrect`；
  - `pred_parse_fail`（模型输出抽不到答案）；
  - `gold_invalid`（gold 为空/占位符/空 marker/不可解析）；
  - **gold 先判**：gold invalid 的行不会被计成 pred parse-fail（设计 §2.4 要求）。
- `format_ok(text)`：最后一行有规范 `####` 或 `\boxed{}` 且内容可解析。纯数字 `36`
  可被抽取但 `format_ok=False`，用于单列“未按最终答案格式输出”的比例。
- 公开 API：`verify(pred, gold) -> bool`、`verify_detail(...) -> VerifyResult`、
  `extract_answer(text)`、`format_ok(text)`、`is_gold_valid(gold)`。

### 1.2 `src/eval_verifier.py`（评测 verifier）

- 后端优先级：`math_verify`（0.9.0） → 本文件内 `sympy + 正则` fallback。
- 版本记录：`MATH_VERIFY_VERSION = importlib.metadata.version("math-verify")`；
  `backend_info()` 返回 backend/version/依赖版本/parse 超时设置，供 results 落盘。
- math_verify 调用前做**最小预处理**（不抽取答案，抽取仍由 math_verify 完成）：
  - `\dfrac/\tfrac/\cfrac → \frac`（math_verify 对 `#### \dfrac{...}` 会抽空）；
  - 整个输入是裸 LaTeX（如 gold=`2\pi`）时包成 `\boxed{...}`；
  - `#### 2\pi` / `#### \frac{a}{b}` 包成 `\boxed{...}`（math_verify 对 `####` 后的
    LaTeX 只取第一个数字）；
  - `#### +36` 去掉 marker 后的显式正号（math_verify 对 `+36` 抽不到）。
- **百分比误判修正**：math_verify 0.9.0 原生会把 `25%` 和 `25` 都抽成整数 25，从而
  `25% == 25` 为真。eval 侧在比较前对 sympy 项 `doit()`，并只保留 sympy 项（不保留
  与原文重复的字符串项），使 `25% → 1/4`、`25 → 25`，`25% != 25`、`25% == 0.25`。
  这是对 math_verify 语义的**显式修正**，不是关闭 math_verify。
- 输出：`verify(pred, gold) -> (bool, normalized_gold)`；`verify_detail` 返回
  `EvalStatus`（correct / incorrect / pred_parse_fail / gold_invalid / backend_error）。
- fallback：`_fb_extract` / `_fb_value` / `_fb_compare` 全部在本文件内实现，
  **不 import、不调用 `reward_verifier`**；`force_backend="fallback"` 可强制走 fallback。
- 兼容入口：`MATH_VERIFY_OK`（旧骨架名）与 `verify_bool(pred, gold)`。

### 1.3 两套实现独立的证据

- `tests/test_verifiers.py::test_verifier_code_paths_are_independent` 扫描两文件 import：
  - reward 不 import eval，不 import math_verify/sympy；
  - eval 不 import reward，且 import math_verify/sympy。
- 两文件不共享 `src/common.py` 等工具；数值/抽取/比较逻辑各自实现。
- `tests/test_verifiers.py::test_cpu_only_no_gpu_imports` 扫描源码：无
  `torch`/`tensorflow`/`jax`/`cupy` import、无 `torch.cuda`/`.cuda(`/`.to("cuda")`。

## 2. math_verify 安装 / 版本

### 2.1 安装结果

```powershell
E:\anaconda\envs\qwen\python.exe -m pip install math-verify
```

结果（成功，无 blocker）：

| 包 | 版本 |
|---|---|
| math-verify | **0.9.0** |
| latex2sympy2_extended | 1.11.0 |
| antlr4-python3-runtime | 4.13.2 |
| sympy（已有） | 1.14.0 |

`eval_verifier.MATH_VERIFY_VERSION` 通过 `importlib.metadata.version("math-verify")` 得到
`0.9.0`，不依赖模块是否定义 `__version__`。`backend_info()` 当前输出（节选）：

```json
{
  "backend": "math_verify",
  "math_verify_available": true,
  "math_verify_version": "0.9.0",
  "math_verify_parse_timeout": null,
  "math_verify_dependencies": {
    "latex2sympy2_extended": "1.11.0",
    "antlr4-python3-runtime": "4.13.2"
  },
  "sympy_version": "1.14.0",
  "fallback_reason": null
}
```

### 2.2 Windows timeout 问题与处理（重要，非 blocker）

本机实测 math_verify 0.9.0 的默认 timeout 在 Windows 上用
`multiprocessing.Process + Queue` 实现；在当前 DSH 环境里子进程
`DuplicateHandle` 失败（`OSError: [WinError 6] 句柄无效`），`parse()` **静默返回 `[]`**：

```text
[default timeout]       []          # 本应 [36, '36']
[timeout disabled]      [36, '36']
```

因此 eval verifier 显式传 `parsing_timeout=None`（parse）与 `timeout_seconds=None`
（verify），让 math_verify 在**当前进程内**解析。该设置只关闭 math_verify 的超时包装，
不改变其解析/比较语义；P0 的答案都是短字符串，风险可接受。

- **不是 blocker**：单测与 gold 回放均通过；版本已记录。
- **遗留风险**：关闭 timeout 后没有硬超时，极复杂/超长输出理论上可能卡住。租卡 Linux
  上可改回默认 timeout；若要保持跨平台一致，可在 eval 批处理外层加进程级 timeout。
- **离线包**：本次在 `qwen` 环境在线安装成功；设计要求的“离线 wheel / pip freeze 锁定”
  尚未打包，作为 P1 打包 TODO（不影响 P0 本地测试）。

## 3. 测试统计

### 3.1 命令与总结果

```powershell
cd projects/project2-posttrain
E:\anaconda\envs\qwen\python.exe -m pytest tests/test_verifiers.py -q
# 173 passed in 1.11s

E:\anaconda\envs\qwen\python.exe -m pytest tests -q
# 199 passed in 3.72s（含项目 2 其他 P0 测试）
```

| 测试组 | 数量/结果 |
|---|---|
| 标准 case：两套 verifier 一致 | 61/61 通过 |
| 标准 case：eval fallback 一致 | 61/61 通过 |
| reward 抽取 `extract_answer` | 12/12 通过 |
| `format_ok` | 12/12 通过 |
| 数值容差 1e-4 | 通过 |
| gold invalid / parse-fail 四态 | 通过 |
| math_verify 版本/后端信息 | 通过 |
| eval 返回 tuple + 归一化 gold | 通过 |
| eval `normalize_answer` | 7/7 通过 |
| 百分比误判回归（`25% != 25`） | 通过 |
| 已知差异锁定 | 6/6 通过 |
| 代码路径独立 / CPU-only | 通过 |
| GSM8K dev 本地 gold 回放 | 40 题 / 320 checks 通过 |
| MATH-500 test 本地 gold 回放 | 20 题 / 120 checks 通过 |

### 3.2 标准 case 分布

61 个 case 的状态分布：

| 状态 | 数量 |
|---|---|
| correct | 41 |
| incorrect | 6 |
| pred_parse_fail | 6 |
| gold_invalid | 8 |

分类覆盖（允许一个 case 多标签）：

| 标签 | 数量 | 标签 | 数量 |
|---|---|---|---|
| gsm8k | 17 | fraction | 12 |
| latex | 14 | decimal | 9 |
| percent | 7 | negative | 5 |
| gold_format | 7 | last_answer | 8 |
| unit | 6 | parse_fail | 6 |
| gold_invalid | 8 | math | 6 |
| symbolic | 5 | format | 2 |

> 一致性口径：**61/61 = 100%**（reward bool 与 eval math_verify bool 相同，且都等于
> 期望值）。已知差异 6 条另列，不进入该分母。

### 3.3 本地 gold 回放

| 数据 | 路径 | 用法 | 结果 |
|---|---|---|---|
| GSM8K dev | `../../sft-peft-lab/data/processed/dev.jsonl` | 前 40 题；每题 正确/小数变体/错误/parse-fail | 320 checks，0 fail |
| MATH-500 test | `../data/raw/math500_test.jsonl` | 前 20 题；`\boxed{gold}` / parse-fail / gold invalid | 120 checks，0 fail |

- 两份数据均为**只读**，未复制、未修改；GSM8K dev 由项目 1 生成（200 行，首行 id=35，
  gold=36）；MATH-500 由 P0 数据线生成（500 行）。
- 若数据文件不存在，相关测试 `skip`（不伪造数据）；DeepMath 本地不可得，未做真实 DeepMath
  gold 回放，其“纯答案 gold”格式由 `gold_plain*` 标准 case 覆盖。

### 3.4 已知差异（已锁定，不进入标准一致率）

| # | case | reward | eval(math_verify) | eval(fallback) | 原因/处理 |
|---|---|---|---|---|---|
| 1 | `#### 0.1+0.2` vs `#### 0.3` | False | True | True | reward 不做符号运算；训练侧严格口径 |
| 2 | `#### 1e3` vs `#### 1000` | True | False | True | math_verify 0.9.0 把 `1e3` 抽成 1（超出 P0 必需格式） |
| 3 | `#### 2\pi` vs `#### 6.283185307` | False | True | True | reward 不对 `2π` 数值求值；eval 用 math_verify 数值比较 |
| 4 | `#### no solution` vs `#### no solution` | True | False（gold invalid） | True | math_verify 只做数学答案；非数值文本不在评测口径 |
| 5 | `#### x=3` vs `#### x=3` | True | True | False（gold invalid） | math_verify 抽成 3；fallback 的 sympify 不解方程；reward 精确匹配 |
| 6 | `#### 36.00009` vs `#### 36` | True | False | True | reward 容差 1e-4；math_verify 默认 `float_rounding=6` 更严格 |

这些差异在 `tests/test_verifiers.py::test_known_differences` 中逐条断言，防止未来静默漂移。

## 4. 已知限制 / 风险

1. **reward 不做符号运算**：`0.1+0.2`、`2π` 与小数、`x=3` 等不进行代数/数值求值；这是训练
   reward“便宜、严格”的选择。若 P1 需要更高覆盖率，可加一个显式 symbolic 归一化版本，但
   必须保持与 eval 路径独立。
2. **单位剥离较宽**：`5x` 会被当成 `5 + 单位 x`；变量系数答案（`5x`、`3n`）不支持精确匹配。
   GSM8K/MATH-500 的 gold 以数值/符号为主，当前未触发。
3. **文本答案**：reward 支持 `#### no solution` 这类精确匹配；eval 的 math_verify 返回空，
   会标 gold_invalid。评测口径以数值/符号为主，文本答案应在上游 gold 抽检时单列。
4. **方程答案**：math_verify 对 `x=3` 抽取成 3，存在与 `3` 混淆的风险；P1 若 MATH-500 中
   方程答案比例高，需要加自定义 equation-aware 抽取并审计。
5. **timeout 关闭**：见 §2.2；当前无硬超时。
6. **离线安装**：在线 pip 成功，但未做 wheel 缓存；P1 租卡前应在干净环境按
   `pip freeze` 复现 `math-verify==0.9.0` / `latex2sympy2_extended==1.11.0` /
   `antlr4-python3-runtime==4.13.2`。
7. **并发写入记录**：实现期间发现 `src/reward_verifier.py`、`src/eval_verifier.py`、
   `tests/test_verifiers.py`、本报告在 17:02–17:10 被另一个写入者创建过简短/不完整版本
   （无四态、eval 返回 bool、未处理 Windows timeout、称未做真实 gold 回放）。本交付已按本
   任务要求覆盖为完整实现；**Lead 提交前请确认没有其他 agent 继续覆盖这些文件**（时间戳
   见 §5.1）。

## 5. P0 审计点

| # | 审计点 | 证据 |
|---|---|---|
| 1 | 两套 verifier 代码路径独立 | 源码扫描测试；reward 不 import math_verify/sympy/eval；eval 不 import reward |
| 2 | gold invalid 与 pred parse-fail 分开 | `VerifyStatus` / `EvalStatus` 四态；8 个 gold_invalid + 6 个 parse_fail case；gold 先判 |
| 3 | math_verify 版本固定并记录 | `MATH_VERIFY_VERSION=0.9.0`；`backend_info()`；测试断言版本 |
| 4 | 数值归一化覆盖设计清单 | 逗号/百分号/小数/分数/`\frac`/`\dfrac`/负数/货币/单位 case 全通过 |
| 5 | 非数值精确匹配 | `\sqrt{2}`、`\frac{\sqrt{2}}{2}`、`2\pi`、文本 case；已知差异显式列出 |
| 6 | 标准 case 两套一致 | 61/61 = 100%；fallback 61/61 |
| 7 | 本地 gold 回放 | GSM8K 320 checks + MATH-500 120 checks，0 fail |
| 8 | CPU-only / 不跑 GPU | 源码无 GPU import；pytest 在 `qwen` 环境 CPU 跑 |
| 9 | 不修改冻结/他人文件 | 只新增/改写 3 个代码/测试文件 + 本报告；未改 docs/design/current、scripts、configs、data |
| 10 | 可复现命令 | 见下方 §6；`py_compile` 通过 |

### 5.1 交付文件与时间戳

| 文件 | 行数 | 字节 | 最后写入 |
|---|---:|---:|---|
| [`../src/reward_verifier.py`](../src/reward_verifier.py) | 769 | 25,458 | 2026-11-28 17:05:36 |
| [`../src/eval_verifier.py`](../src/eval_verifier.py) | 935 | 30,455 | 2026-11-28 17:08:50 |
| [`../tests/test_verifiers.py`](../tests/test_verifiers.py) | 554 | 24,604 | 2026-11-28 17:09:33 |
| [`./P0_verifier.md`](./P0_verifier.md) | 本文件 | — | 2026-11-28 |

## 6. 复现命令

```powershell
cd C:\Users\33709\Desktop\大模型后训练实习\projects\project2-posttrain

# 单测（173 passed）
E:\anaconda\envs\qwen\python.exe -m pytest tests/test_verifiers.py -q

# 项目 2 全量测试（199 passed）
E:\anaconda\envs\qwen\python.exe -m pytest tests -q

# 后端/版本
E:\anaconda\envs\qwen\python.exe -c "import sys; sys.path.insert(0,'src'); import eval_verifier as e; print(e.backend_info())"

# 编译检查
E:\anaconda\envs\qwen\python.exe -m py_compile src\reward_verifier.py src\eval_verifier.py tests\test_verifiers.py
```

## 7. Blocker

- **无阻塞 blocker**：`pip install math-verify` 成功；测试全绿；无 GPU 依赖。
- 非阻塞遗留（需 Lead/P1 决策）：
  1. Windows 下 math_verify 默认 timeout 不可用 → 已用 `parsing_timeout=None` 绕过；
     如需硬超时，在 eval 批处理外层加进程级 timeout；
  2. 离线 wheel / `pip freeze` 打包未做；
  3. DeepMath 未下载，无真实 DeepMath gold 回放；
  4. eval 方程答案（`x=3`）抽取风险，P1 做 MATH-500 全量评测前建议加 equation-aware 审计；
  5. 交付期间存在其他写入者并发创建同名文件，**提交前请确认最终文件未被覆盖**。
