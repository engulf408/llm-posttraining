# P0 verifier 报告（本地）

> 实现：`src/reward_verifier.py`（训练 reward）与 `src/eval_verifier.py`（评测），代码路径独立、不互相 import。
> 单测：`tests/test_verifiers.py`（子代理实现，全量 pytest 通过）。

## 1. reward verifier（训练侧）
- 纯标准库（re/fractions/decimal/unicodedata），CPU 可跑，rollout 时可直接作规则 reward；
- 四态：correct / incorrect / pred parse-fail / gold invalid 分开（`verify_detail`）；
- 数值归一化：千分位、百分号、分数 `a/b`、`\frac/\dfrac/\tfrac`、负数、货币、常见单位；容差 1e-4；
- 非数值：LaTeX 去空白/别名归一后精确匹配；不做符号运算（严格、便宜）；
- API：`verify(pred,gold)->bool`、`verify_detail`、`extract_answer`、`format_ok`、`is_gold_valid`。

## 2. eval verifier（评测侧）
- 优先 `math_verify`（实测 0.9.0），记录 `backend_info()`：backend/version/deps/sympy/platform；
- Windows 下 math_verify 默认 timeout 用 multiprocessing，DSH 沙箱 `DuplicateHandle` 失败（WinError 6），
  故显式 `parsing_timeout=None` / `timeout_seconds=None`，进程内解析；不改变判定语义；
- fallback：本文件内独立 sympy + 正则实现（不调用 reward verifier）；
- API：`verify(pred,gold)->(bool, normalized_gold)`、`verify_detail`、`normalize_answer`、`backend_info`。

## 3. 测试
- `pytest tests -q`：**188 passed**（含 loss/N1/splits/verifier）；
- verifier 标准 case 覆盖：`####`、`\boxed{\frac{}{}}`、千分位、百分号、负数、分数、parse-fail、gold invalid；
- 两套 verifier 对标准 case 一致；math_verify 与 fallback 的已知差异记录在文件头/测试注释。

## 4. 已知限制
- Windows 本地 math_verify timeout 关闭；租卡 Linux 上可恢复 timeout；
- reward verifier 不做符号化简（`0.1+0.2` vs `0.3`、`2\pi` vs 数值）——训练侧严格口径；
- 正式 P1 需在 Linux + pinned math_verify 版本上复跑 gold 回放 50–100 / 噪声抽检 100–150；
- 当前未做真实 gold 回放（数据 fallback），P0 只保证实现与单测。
