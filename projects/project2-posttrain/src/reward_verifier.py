"""训练 reward verifier（规则 reward；CPU-only；独立于评测 verifier）。

设计依据
--------
`docs/design/current/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md` §2.4：

- 训练 verifier（reward）与评测 verifier 两套**独立实现**；
- gold 支持 GSM8K `####`、MATH `\\boxed{}`、DeepMath 纯答案；
- 模型输出抽**最后答案**；
- 覆盖率（可抽取比例）与 gold 正确率分开报告；
- 模型输出 parse-fail 计 incorrect 并单列；**gold invalid 与 parse-fail 分开**。

实现约束
--------
- 只依赖 Python 标准库（`re` / `fractions` / `decimal` / `unicodedata`），不导入
  `math_verify`、`sympy`、`torch`；CPU 可跑，训练 rollout 时可直接当规则 reward。
- 与 `eval_verifier.py` 不共享代码、不互相调用；评测 verifier 走 math_verify（或
  其 sympy fallback）。

归一化约定（与 P0 报告一致）
----------------------------
- 数值：去千分位逗号；`%` 按 /100；小数；`a/b`、`\\frac{a}{b}`、`\\dfrac`、`\\tfrac`；
  负号；货币符号；常见单位后缀。内部用精确 Fraction 比较，数值容差 `1e-4`；
  `extract_answer` 对有限小数输出小数，对循环小数输出最简分数。
- 非数值：LaTeX 符号做去空白/别名归一后精确匹配；普通文本 casefold 后精确匹配。
  本实现**不**做符号运算（如 `0.1+0.2` 与 `0.3`、`2\\pi` 与 `6.283...` 视为不同），
  这是训练侧“严格、便宜”的口径，已知差异见 `reports/P0_verifier.md`。
- `format_ok(text)` 只表示“最后一行有规范的 `####`/`\\boxed{}` 最终答案标记”，
  纯数字输出能被 `extract_answer` 抽到，但不算 format_ok（用于单列格式错误率）。

公开 API
--------
- `verify(pred, gold) -> bool`
- `verify_detail(pred, gold) -> VerifyResult`（区分 correct / incorrect /
  pred parse-fail / gold invalid）
- `extract_answer(text) -> Optional[str]`（归一化后的答案字符串）
- `format_ok(text) -> bool`
- `is_gold_valid(gold) -> bool`
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from fractions import Fraction
from typing import Optional

__all__ = [
    "AnswerKind",
    "VerifyStatus",
    "VerifyResult",
    "extract_answer",
    "format_ok",
    "is_gold_valid",
    "verify",
    "verify_detail",
]

NUMERIC_TOLERANCE = 1e-4

# 数值部分（不含符号）的文本形式，允许 3.、.5、1e3。
_NUMBER_BODY = r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"

# 单位后缀：用于“带单位”的答案（如 `36 students`、`3.5 kg`、`12 cm^2`）。
# 说明：这里故意接受任意字母串作为单位，因此 `5x` 会被当成“5+单位 x”；数学变量
# 答案（如 `5x`）不属于本项目 GSM8K/MATH 数值答案口径，详见报告“已知差异”。
_UNIT_TAIL_RE = re.compile(
    r"\s*(?:"
    r"[A-Za-zµμ°º]+(?:\s*(?:\^|\*\*)\s*\{?\d+\}?)?"
    r"|\([^)]*\)"
    r")\s*$"
)

# `\frac` / `\dfrac` / `\tfrac` / `\cfrac`
_FRAC_CMD = r"\\(?:d|c|t)?frac"

_PHRASE_RE = re.compile(
    r"(?:\bfinal\s+answer\b|\banswer\b)\s*(?:is|:|=|：)(?!['’])\s*"
    r"|(?:最终)?答案\s*(?:是|为|[:：])\s*",
    re.IGNORECASE,
)

_SENTINELS = {
    "",
    "-",
    "--",
    "?",
    "??",
    "n/a",
    "na",
    "none",
    "null",
    "nan",
    "unknown",
    "undefined",
    "invalid",
    "no answer",
    "empty",
    "无",
    "无答案",
    "没有答案",
    "无法确定",
    "未知",
}


class AnswerKind(str, Enum):
    """答案类别（用于审计/统计，不影响 bool 结果）。"""

    NUMERIC = "numeric"
    SYMBOLIC = "symbolic"
    TEXT = "text"


class VerifyStatus(str, Enum):
    """四态结果：correct / incorrect / pred parse-fail / gold invalid。"""

    CORRECT = "correct"
    INCORRECT = "incorrect"
    PRED_PARSE_FAIL = "pred_parse_fail"
    GOLD_INVALID = "gold_invalid"


@dataclass(frozen=True)
class VerifyResult:
    """一次判定的完整结果（`verify()` 只返回 `correct`）。"""

    correct: bool
    status: VerifyStatus
    pred_answer: Optional[str]
    gold_answer: Optional[str]
    pred_kind: Optional[AnswerKind]
    gold_kind: Optional[AnswerKind]
    pred_format_ok: bool
    reason: str


@dataclass(frozen=True)
class _ParsedAnswer:
    canonical: str
    kind: AnswerKind
    value: Optional[Fraction] = None


# ---------------------------------------------------------------------------
# 基础文本工具
# ---------------------------------------------------------------------------


def _normalize_unicode(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    # 常见 Unicode 负号/乘除号/圆周率；NFKC 不会处理它们。
    text = (
        text.replace("−", "-")
        .replace("–", "-")
        .replace("—", "-")
        .replace("×", "*")
        .replace("÷", "/")
        .replace("π", "\\pi")
    )
    return text


def _find_matching_brace(text: str, open_idx: int) -> tuple[Optional[str], Optional[int]]:
    """从 `text[open_idx] == '{'` 开始找配对 `}`；返回 (内容, 右括号后一位)。"""

    if open_idx < 0 or open_idx >= len(text) or text[open_idx] != "{":
        return None, None
    depth = 0
    for i in range(open_idx, len(text)):
        ch = text[i]
        # 跳过被反斜杠转义的括号（如 `\{`）。
        if i > 0 and text[i - 1] == "\\":
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1 : i], i + 1
    return None, None


def _clean_surface(raw: str) -> str:
    """清理答案表面：去引号/markdown/`$`、`\\text{}`、尾部句读，保留数学结构。"""

    s = _normalize_unicode(raw).strip()
    # 反复剥掉成对外壳。
    for _ in range(3):
        before = s
        if len(s) >= 2 and s[0] in "\"'`" and s[-1] == s[0]:
            s = s[1:-1].strip()
        if len(s) >= 2 and s[0] == "$" and s[-1] == "$":
            s = s[1:-1].strip()
        if s.startswith("\\(") and s.endswith("\\)"):
            s = s[2:-2].strip()
        if s.startswith("\\[") and s.endswith("\\]"):
            s = s[2:-2].strip()
        s = re.sub(r"^\*\*(.*)\*\*$", r"\1", s, flags=re.DOTALL).strip()
        s = re.sub(r"^`(.*)`$", r"\1", s, flags=re.DOTALL).strip()
        if s == before:
            break

    # 去掉外层 \text{...}/\mathrm{...}，使 `\boxed{\text{36}}` 可数值化。
    s = re.sub(r"\\(?:text|mathrm|mathbf|mathit)\{([^{}]*)\}", r"\1", s)
    # \left \right 等定界修饰。
    s = re.sub(r"\\(?:left|right|bigl|bigr|Bigl|Bigr|biggl|biggr|big|Big)\b", "", s)
    # 细间距命令。
    s = re.sub(r"\\[,;:! ]", "", s)
    s = re.sub(r"\\(?:quad|qquad|enspace|thinspace)\b", "", s)
    s = s.strip()
    # 数值前的等号，如 "= 36"。
    s = re.sub(r"^=\s*", "", s)
    # 尾部句读（不剥 `%`、`)`、`}`）。
    s = re.sub(r"[.。,;；:：!?！？]+$", "", s).strip()
    return s


def _is_sentinel(text: str) -> bool:
    t = _normalize_text(text)
    return t in _SENTINELS


def _normalize_text(text: str) -> str:
    s = _normalize_unicode(text).strip()
    s = re.sub(r"\s+", " ", s)
    s = s.strip(" \t\"'`*_")
    s = re.sub(r"[.。,;；:：!?！？]+$", "", s).strip()
    return s.casefold()


def _canonical_fraction(value: Fraction) -> str:
    """数值归一化字符串：整数 -> 整数；有限小数 -> 小数；其余 -> 最简分数。

    有限小数（分母只含 2/5 因子）保留小数，避免 `0.333333333` 这类输入被写成
    10 亿级分子；循环小数（如 1/3）仍用分数，保证精确。
    """

    if value.denominator == 1:
        return str(value.numerator)

    denominator = value.denominator
    twos = fives = 0
    while denominator % 2 == 0:
        denominator //= 2
        twos += 1
    while denominator % 5 == 0:
        denominator //= 5
        fives += 1

    if denominator == 1:
        scale = max(twos, fives)
        numerator = abs(value.numerator) * (10**scale) // value.denominator
        digits = str(numerator).rjust(scale + 1, "0")
        if scale:
            digits = digits[:-scale] + "." + digits[-scale:]
            digits = digits.rstrip("0").rstrip(".")
        sign = "-" if value < 0 else ""
        return sign + digits

    return f"{value.numerator}/{value.denominator}"


def _strip_units_suffix(text: str) -> str:
    """去掉末尾的单位/括号说明；只去一层，由调用方递归处理多层。"""

    return _UNIT_TAIL_RE.sub("", text).strip()


# ---------------------------------------------------------------------------
# 数值解析
# ---------------------------------------------------------------------------


def _parse_latex_frac(text: str) -> Optional[Fraction]:
    """解析 `[+-]\\frac{a}{b}`（可带单位后缀）；失败返回 None。"""

    m = re.match(r"^([+-]?)\s*" + _FRAC_CMD + r"\s*", text)
    if not m:
        return None
    idx = m.end()
    if idx >= len(text) or text[idx] != "{":
        return None
    num_text, after_num = _find_matching_brace(text, idx)
    if num_text is None or after_num is None:
        return None
    while after_num < len(text) and text[after_num].isspace():
        after_num += 1
    if after_num >= len(text) or text[after_num] != "{":
        return None
    den_text, after_den = _find_matching_brace(text, after_num)
    if den_text is None or after_den is None:
        return None

    num = _parse_number(num_text)
    den = _parse_number(den_text)
    if num is None or den is None or den == 0:
        return None

    rest = _clean_surface(text[after_den:])
    if rest:
        # 允许 frac 后的单位（`\frac{1}{2} kg`），其余内容不接受。
        rest_wo_units = _strip_units_suffix(rest)
        if rest_wo_units:
            return None

    value = num / den
    return -value if m.group(1) == "-" else value


def _parse_number(text: str) -> Optional[Fraction]:
    """把数值答案解析成精确 Fraction；非数值返回 None。"""

    if not isinstance(text, str):
        return None
    t = _normalize_unicode(text).strip()
    if not t:
        return None
    t = re.sub(r"\s+", " ", t)

    # 成对外层括号。
    if len(t) >= 2 and t[0] == "(" and t[-1] == ")":
        inner = t[1:-1].strip()
        if inner:
            t = inner

    # 货币前缀：$、£、€、¥、₹；也处理 "-$5" / "$-5"。
    t = re.sub(r"^(?:[\$£€¥₹]|USD|EUR|GBP|CNY|RMB)\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"^([+-]?)\s*[\$£€¥₹]\s*", r"\1", t)

    # 百分号（含 LaTeX \%、percent/percentage）。
    m = re.search(r"\s*(?:\\?%|percent(?:age)?)\s*$", t, flags=re.IGNORECASE)
    if m:
        body = t[: m.start()].strip()
        value = _parse_number(body)
        if value is None:
            return None
        return value / 100

    # \frac / \dfrac / \tfrac
    value = _parse_latex_frac(t)
    if value is not None:
        return value

    # 千分位逗号。答案里不会用逗号做列表，直接全部去掉。
    t = t.replace(",", "")

    # 带单位：去单位后递归；允许多层（如 "3.5 sq ft"）。
    stripped = _strip_units_suffix(t)
    if stripped != t:
        return _parse_number(stripped)

    # 混合数：1 1/2
    m = re.fullmatch(r"([+-]?\d+)\s+(\d+)\s*/\s*(\d+)", t)
    if m:
        whole = int(m.group(1))
        frac_num = int(m.group(2))
        frac_den = int(m.group(3))
        if frac_den == 0:
            return None
        sign = -1 if whole < 0 else 1
        return Fraction(abs(whole) * frac_den + frac_num, frac_den) * sign

    # a/b（分子分母可为小数/科学计数）。
    m = re.fullmatch(rf"([+-]?{_NUMBER_BODY})\s*/\s*([+-]?{_NUMBER_BODY})", t)
    if m:
        num = _fraction_from_number_text(m.group(1))
        den = _fraction_from_number_text(m.group(2))
        if num is None or den is None or den == 0:
            return None
        return num / den

    # 纯整数/小数/科学计数。
    if re.fullmatch(rf"[+-]?{_NUMBER_BODY}", t):
        return _fraction_from_number_text(t)

    return None


def _fraction_from_number_text(text: str) -> Optional[Fraction]:
    t = text.strip().rstrip(".")
    if not t:
        return None
    try:
        return Fraction(t)
    except (ValueError, ZeroDivisionError):
        pass
    try:
        return Fraction(Decimal(t))
    except (InvalidOperation, ValueError, ZeroDivisionError):
        return None


# ---------------------------------------------------------------------------
# 符号/文本归一化
# ---------------------------------------------------------------------------


def _normalize_symbolic(text: str) -> str:
    s = _normalize_unicode(text)
    s = re.sub(r"\\(?:d|c|t)frac\b", r"\\frac", s)
    s = re.sub(r"\\(?:left|right|bigl|bigr|Bigl|Bigr|biggl|biggr|big|Big)\b", "", s)
    s = re.sub(r"\\(?:quad|qquad|enspace|thinspace)\b", "", s)
    s = re.sub(r"\\[,;:! ]", "", s)
    s = s.replace("~", "")
    s = s.replace("\\cdot", "*").replace("\\times", "*").replace("\\div", "/")
    s = s.replace("$", "")
    s = re.sub(r"\s+", "", s)
    return s


def _residual_letters(symbolic: str) -> str:
    """去掉 LaTeX 命令/数字/运算符后剩下的字母，用来区分公式与英文句子。"""

    s = re.sub(r"\\[A-Za-z]+", "", symbolic)
    s = re.sub(r"[0-9\s{}()\[\]^_+\-*/=.,:;!%$&|<>?'\"~]", "", s)
    return s


def _looks_like_math_expr(text: str) -> bool:
    s = _normalize_symbolic(text)
    if not s:
        return False
    if "\\" not in s and not any(ch in s for ch in "^_{}[]="):
        return False
    # 允许单字母变量（x/n），拒绝英文单词/句子。
    return len(_residual_letters(s)) < 2


def _looks_like_text_answer(text: str) -> bool:
    s = _normalize_unicode(text).strip()
    if not s or len(s) > 80 or "\n" in s:
        return False
    if _is_sentinel(s):
        return False
    if "\\" in s or any(ch in s for ch in "^_{}[]="):
        return False
    # 避免把整句解释当答案；marker 里的短文本仍可用。
    if re.search(r"[.!?。！？]\s+\S", s):
        return False
    return True


# ---------------------------------------------------------------------------
# 答案抽取
# ---------------------------------------------------------------------------


def _iter_boxed(text: str):
    for m in re.finditer(r"\\(?:boxed|fbox)\s*", text):
        idx = m.end()
        if idx < len(text) and text[idx] == "{":
            content, _ = _find_matching_brace(text, idx)
            if content is None:
                content = ""  # 未闭合 marker：按空答案处理
            yield m.start(), content, "boxed"


def _iter_hash(text: str):
    for m in re.finditer(r"####", text):
        line_end = text.find("\n", m.end())
        if line_end == -1:
            line_end = len(text)
        yield m.start(), text[m.end() : line_end], "hash"


def _iter_phrase(text: str):
    for m in _PHRASE_RE.finditer(text):
        line_end = text.find("\n", m.end())
        if line_end == -1:
            line_end = len(text)
        yield m.start(), text[m.end() : line_end], "phrase"


def _iter_latex_fracs(text: str):
    for m in re.finditer(_FRAC_CMD + r"\s*\{", text):
        idx = text.find("{", m.start())
        num, after_num = _find_matching_brace(text, idx)
        if num is None or after_num is None:
            continue
        j = after_num
        while j < len(text) and text[j].isspace():
            j += 1
        if j >= len(text) or text[j] != "{":
            continue
        den, after_den = _find_matching_brace(text, j)
        if den is None or after_den is None:
            continue
        yield m.start(), text[m.start() : after_den], "frac"


def _iter_latex_atoms(text: str):
    """后备：抽 \\sqrt{...} / \\pi 这类符号片段（用于最后一行的兜底）。"""

    for m in re.finditer(r"\\sqrt\s*\{", text):
        idx = text.find("{", m.start())
        _, end = _find_matching_brace(text, idx)
        if end is not None:
            yield m.start(), text[m.start() : end], "sqrt"
    for m in re.finditer(r"\\pi\b", text):
        yield m.start(), m.group(0), "pi"


# 数值 token（用于“最后一行”兜底）；包含逗号、货币、百分号、a/b、科学计数。
_NUM_TOKEN_RE = re.compile(
    r"(?<![\w.])"
    r"[-−]?\s*(?:[\$£€¥₹]\s*)?"
    r"(?:\d{1,3}(?:,\d{3})+|\d+|\.\d+)"
    r"(?:\.\d+)?"
    r"(?:[eE][+-]?\d+)?"
    r"\s*(?:\\?%|percent|percentage)?"
    r"(?:\s*/\s*[+-]?(?:\d+(?:\.\d*)?|\.\d+))?"
)


def _last_math_token(line: str):
    """在最后一行里找位置最靠后的数学片段；返回候选字符串或 None。"""

    candidates = []
    candidates.extend(_iter_boxed(line))
    candidates.extend(_iter_latex_fracs(line))
    candidates.extend(_iter_latex_atoms(line))
    for m in _NUM_TOKEN_RE.finditer(line):
        token = m.group(0).strip()
        if token:
            candidates.append((m.start(), token, "num"))
    if not candidates:
        return None
    _, token, _ = max(candidates, key=lambda item: item[0])
    return token


def _strip_line_prefix(line: str) -> str:
    s = line.strip()
    s = re.sub(r"^[-*•]\s+", "", s)
    s = re.sub(r"^\d+[.)]\s+", "", s)
    s = re.sub(
        r"^(?:so|thus|therefore|hence|finally|in conclusion)[,:]?\s+",
        "",
        s,
        flags=re.IGNORECASE,
    )
    s = s.strip("*_` ")
    return s


def _fallback_final_line(text: str, source: str) -> Optional[_ParsedAnswer]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return None
    line = _strip_line_prefix(lines[-1])

    # 1) 整行就是答案（数值/公式）；text 先不放行，避免把解释句当答案。
    parsed = _parse_candidate(line, allow_text=False)
    if parsed is not None:
        return parsed

    # 2) 行内最后一个数学片段（"She makes $18." / "Thus, 36"）。
    token = _last_math_token(line)
    if token is not None:
        parsed = _parse_candidate(token, allow_text=True)
        if parsed is not None:
            return parsed

    # 3) gold 的纯文本答案（如 "no solution"）；pred 不启用，保持 parse-fail 语义。
    if source == "gold" and _looks_like_text_answer(line):
        return _ParsedAnswer(_normalize_text(line), AnswerKind.TEXT, None)
    return None


def _parse_candidate(raw: str, allow_text: bool) -> Optional[_ParsedAnswer]:
    if not isinstance(raw, str):
        return None
    s = _clean_surface(raw)
    if not s:
        return None

    # 整段还是 \boxed{...} 时递归解包（如 phrase 后面又跟了 \boxed{36}）。
    for _ in range(3):
        m = re.match(r"^\\(?:boxed|fbox)\s*\{", s)
        if not m:
            break
        idx = s.find("{", m.start())
        content, end = _find_matching_brace(s, idx)
        if content is None or end is None:
            break
        if s[end:].strip():
            break
        s = _clean_surface(content)
        if not s:
            return None

    value = _parse_number(s)
    if value is not None:
        return _ParsedAnswer(_canonical_fraction(value), AnswerKind.NUMERIC, value)

    if _looks_like_math_expr(s):
        return _ParsedAnswer(_normalize_symbolic(s), AnswerKind.SYMBOLIC, None)

    if allow_text and _looks_like_text_answer(s):
        return _ParsedAnswer(_normalize_text(s), AnswerKind.TEXT, None)

    return None


def _last_marker(text: str):
    candidates = []
    candidates.extend(_iter_boxed(text))
    candidates.extend(_iter_hash(text))
    candidates.extend(_iter_phrase(text))
    if not candidates:
        return None
    return max(candidates, key=lambda item: item[0])


def _extract(text, source: str) -> Optional[_ParsedAnswer]:
    if not isinstance(text, str) or not text.strip():
        return None
    marker = _last_marker(text)
    if marker is not None:
        _, content, _ = marker
        if not content.strip():
            # 最后一个最终答案 marker 是空的：按 parse-fail，而不是回退到更早的数字。
            return None
        return _parse_candidate(content, allow_text=True)
    return _fallback_final_line(text, source)


def _extract_gold(gold) -> tuple[Optional[_ParsedAnswer], str]:
    if not isinstance(gold, str):
        return None, "gold is not a string"
    if not gold.strip():
        return None, "gold is empty"
    if _is_sentinel(gold):
        return None, "gold is a placeholder sentinel"
    parsed = _extract(gold, source="gold")
    if parsed is None:
        return None, "gold has no extractable answer"
    if _is_sentinel(parsed.canonical):
        return None, "gold answer is a placeholder sentinel"
    return parsed, "ok"


# ---------------------------------------------------------------------------
# 比较与公开 API
# ---------------------------------------------------------------------------


def _equal(pred: _ParsedAnswer, gold: _ParsedAnswer) -> tuple[bool, str]:
    if pred.kind is AnswerKind.NUMERIC and gold.kind is AnswerKind.NUMERIC:
        assert pred.value is not None and gold.value is not None
        if pred.value == gold.value:
            return True, "numeric exact match"
        try:
            diff = abs(float(pred.value) - float(gold.value))
        except (OverflowError, ValueError):
            return False, "numeric values not comparable"
        if diff <= NUMERIC_TOLERANCE:
            return True, f"numeric match within {NUMERIC_TOLERANCE:g}"
        return False, "numeric mismatch"

    if pred.kind is gold.kind:
        if pred.canonical == gold.canonical:
            return True, f"{pred.kind.value} exact match"
        return False, f"{pred.kind.value} mismatch"

    return False, f"kind mismatch ({pred.kind.value} vs {gold.kind.value})"


def extract_answer(text: str) -> Optional[str]:
    """抽取模型输出/gold 的最后答案，返回归一化字符串；抽不到返回 None。

    数值统一为有限小数或最简分数/整数（`0.5 -> 0.5`、`1/2 -> 0.5`、
    `1,234 -> 1234`、`25% -> 0.25`、`1/3 -> 1/3`）；符号保留归一化 LaTeX
    （`2\\pi`）；文本 casefold。
    """

    parsed = _extract(text, source="pred")
    return parsed.canonical if parsed is not None else None


def format_ok(text: str) -> bool:
    """最后一行是否有规范的最终答案标记（`####` 或 `\\boxed{}`）且内容可解析。

    注意：纯数字输出 `"36"` 能被 `extract_answer` 抽到，但 `format_ok` 为 False；
    这是训练 prompt 要求的“最后一行给最终答案”的格式口径。
    """

    if not isinstance(text, str):
        return False
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return False
    last = lines[-1]
    candidates = []
    candidates.extend(_iter_boxed(last))
    candidates.extend(_iter_hash(last))
    if not candidates:
        return False
    _, content, _ = max(candidates, key=lambda item: item[0])
    if not content.strip():
        return False
    return _parse_candidate(content, allow_text=True) is not None


def is_gold_valid(gold) -> bool:
    """gold 是否可解析（gold invalid 与 pred parse-fail 分开报告）。"""

    parsed, _ = _extract_gold(gold)
    return parsed is not None


def verify_detail(pred, gold) -> VerifyResult:
    """返回四态结果；`verify()` 只是 `verify_detail(...).correct` 的薄包装。"""

    pred_parsed = _extract(pred, source="pred")
    pred_fmt = format_ok(pred) if isinstance(pred, str) else False
    gold_parsed, gold_reason = _extract_gold(gold)

    pred_answer = pred_parsed.canonical if pred_parsed is not None else None
    pred_kind = pred_parsed.kind if pred_parsed is not None else None
    gold_answer = gold_parsed.canonical if gold_parsed is not None else None
    gold_kind = gold_parsed.kind if gold_parsed is not None else None

    if gold_parsed is None:
        # gold 先判：gold invalid 的行不应被计成 pred parse-fail。
        return VerifyResult(
            correct=False,
            status=VerifyStatus.GOLD_INVALID,
            pred_answer=pred_answer,
            gold_answer=None,
            pred_kind=pred_kind,
            gold_kind=None,
            pred_format_ok=pred_fmt,
            reason=gold_reason,
        )

    if pred_parsed is None:
        return VerifyResult(
            correct=False,
            status=VerifyStatus.PRED_PARSE_FAIL,
            pred_answer=None,
            gold_answer=gold_answer,
            pred_kind=None,
            gold_kind=gold_kind,
            pred_format_ok=pred_fmt,
            reason="prediction has no extractable answer",
        )

    equal, reason = _equal(pred_parsed, gold_parsed)
    return VerifyResult(
        correct=equal,
        status=VerifyStatus.CORRECT if equal else VerifyStatus.INCORRECT,
        pred_answer=pred_answer,
        gold_answer=gold_answer,
        pred_kind=pred_kind,
        gold_kind=gold_kind,
        pred_format_ok=pred_fmt,
        reason=reason,
    )


def verify(pred, gold) -> bool:
    """训练 reward：答案正确返回 True；parse-fail / gold invalid 均为 False。"""

    return verify_detail(pred, gold).correct
