"""评测 verifier：优先 math_verify；math_verify 不可用时用 sympy/正则独立 fallback。

设计依据
--------
`docs/design/current/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md` §2.4：
评测 verifier 用 math_verify（P0 锁定版本，版本写入 results），与训练 reward
verifier **两套独立实现**；本文件不 import `reward_verifier`。

fallback 说明（文件头要求）
--------------------------
- 后端优先级：`math_verify` -> 本文件内的 `sympy + 正则` fallback。
- fallback 与 `reward_verifier.py` **代码路径独立**：不 import、不调用它；自带
  `_fb_extract` / `_fb_value` / `_fb_compare` 实现。
- 本机实测：math_verify 0.9.0 的默认 timeout 在 Windows 上用
  `multiprocessing.Process + Queue` 实现；在当前 DSH 沙箱里子进程
  `DuplicateHandle` 失败（WinError 6），导致 `parse()` 静默返回 `[]`。因此本文件
  显式传 `parsing_timeout=None` / `timeout_seconds=None`，在**进程内**解析，
  不启用 math_verify 的硬超时；答案都是短字符串，P0 本地评测可接受。
  这样只关闭 math_verify 的超时包装，不改变其数学判定语义。
- 版本通过 `importlib.metadata.version("math-verify")` 记录（写入 results 用
  `backend_info()`），不依赖模块是否有 `__version__`。

公开 API
--------
- `verify(pred, gold, force_backend=None) -> (bool, normalized_gold)`
- `verify_detail(pred, gold, force_backend=None) -> EvalResult`
- `normalize_answer(text, force_backend=None) -> Optional[str]`
- `backend_info() -> dict`
- `MATH_VERIFY_AVAILABLE` / `MATH_VERIFY_VERSION` / `BACKEND`
"""

from __future__ import annotations

import importlib.metadata
import logging
import platform
import re
import unicodedata
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction
from typing import Any, Optional

__all__ = [
    "BACKEND",
    "EvalResult",
    "EvalStatus",
    "MATH_VERIFY_AVAILABLE",
    "MATH_VERIFY_OK",
    "MATH_VERIFY_VERSION",
    "backend_info",
    "format_ok",
    "normalize_answer",
    "verify",
    "verify_bool",
    "verify_detail",
]

NUMERIC_TOLERANCE = 1e-4


# ---------------------------------------------------------------------------
# 后端探测
# ---------------------------------------------------------------------------


def _pkg_version(name: str) -> Optional[str]:
    try:
        return importlib.metadata.version(name)
    except Exception:
        return None


try:  # pragma: no cover - 环境相关
    import math_verify as _math_verify

    MATH_VERIFY_AVAILABLE = True
    _MATH_VERIFY_IMPORT_ERROR = None
except Exception as exc:  # pragma: no cover - 环境相关
    _math_verify = None
    MATH_VERIFY_AVAILABLE = False
    _MATH_VERIFY_IMPORT_ERROR = f"{type(exc).__name__}: {exc}"

MATH_VERIFY_VERSION = _pkg_version("math-verify") or getattr(
    _math_verify, "__version__", None
)

# math_verify 在 timeout 关闭时会打 warning；eval 批量跑时不需要刷屏。
for _logger_name in ("math_verify", "math_verify.parser", "math_verify.grader"):
    logging.getLogger(_logger_name).setLevel(logging.ERROR)

try:  # sympy 是 math_verify 的依赖；fallback 也用它。
    import sympy as _sp
    from sympy.parsing.latex import parse_latex as _parse_latex
except Exception:  # pragma: no cover - 环境相关
    _sp = None
    _parse_latex = None

BACKEND = "math_verify" if MATH_VERIFY_AVAILABLE else "sympy_fallback"
# 兼容旧骨架里的名字（旧 eval_verifier.py 暴露 MATH_VERIFY_OK）。
MATH_VERIFY_OK = MATH_VERIFY_AVAILABLE

_LATEX_FRAC_ALIAS = re.compile(r"\\(?:d|c|t)frac(?![A-Za-z])")
_HASH_LINE_RE = re.compile(r"(####[ \t]*)([^\n]*)")
_NUMBER_BODY = r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"

_FB_SENTINELS = {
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
}


class EvalStatus(str, Enum):
    """评测判定状态；与 reward verifier 的四态分开定义（字符串值一致便于统计）。"""

    CORRECT = "correct"
    INCORRECT = "incorrect"
    PRED_PARSE_FAIL = "pred_parse_fail"
    GOLD_INVALID = "gold_invalid"
    BACKEND_ERROR = "backend_error"


@dataclass(frozen=True)
class EvalResult:
    correct: bool
    status: EvalStatus
    normalized_pred: str
    normalized_gold: str
    backend: str
    reason: str
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# 预处理：只做 LaTeX 别名/裸公式包装，不抽取答案（抽取交给 math_verify）
# ---------------------------------------------------------------------------


def _normalize_unicode(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    return (
        text.replace("−", "-")
        .replace("–", "-")
        .replace("—", "-")
        .replace("×", "*")
        .replace("÷", "/")
        .replace("π", "\\pi")
    )


def _is_bare_latex(text: str) -> bool:
    """判断字符串是否是一个“纯 LaTeX 表达式”（不含英文单词/句子）。"""

    s = text.strip()
    if not s or "\\" not in s:
        return False
    no_commands = re.sub(r"\\[A-Za-z]+", "", s)
    residue = re.sub(r"[0-9\s{}()\[\]^_+\-*/=.,:;!%$&|<>?'\"~]", "", no_commands)
    return residue == ""


def _wrap_hash_latex(text: str) -> str:
    """把 `#### 2\\pi` / `#### \\frac{a}{b}` 包装成 `\\boxed{...}`。

    math_verify 的 `####` 抽取对部分 LaTeX（如 `2\\pi`）会退化成只取第一个数字；
    包成 `\\boxed{}` 后走完整 LaTeX parser。纯数字/带单位/百分比/文本 `####`
    保持不变。
    """

    def repl(match: re.Match) -> str:
        content = match.group(2).strip()
        if _is_bare_latex(content):
            return "\\boxed{" + content + "}"
        return match.group(0)

    return _HASH_LINE_RE.sub(repl, text)


def _preprocess(text: str) -> str:
    if not isinstance(text, str):
        return ""
    s = text.replace("\r\n", "\n").replace("\r", "\n")
    # math_verify 的 latex2sympy 对 \dfrac/\tfrac/\cfrac 支持不稳定；统一别名。
    s = _LATEX_FRAC_ALIAS.sub(r"\\frac", s)
    # `#### +36` 的显式正号会让 math_verify 抽不到答案；去掉 marker 后的正号。
    s = re.sub(r"(####[ \t]*)\+", r"\1", s)
    # 整个输入是一个裸 LaTeX 表达式（如 gold="2\\pi"）时，显式包成 \boxed{}。
    if "####" not in s and "\\boxed" not in s and "\\fbox" not in s:
        if _is_bare_latex(s):
            return "\\boxed{" + s.strip() + "}"
    return _wrap_hash_latex(s)


# ---------------------------------------------------------------------------
# math_verify 后端
# ---------------------------------------------------------------------------


def _mv_parse(text: Any) -> list:
    if not MATH_VERIFY_AVAILABLE or not isinstance(text, str) or not text.strip():
        return []
    try:
        # timeout 必须关闭：Windows spawn 在当前环境失败，见文件头 fallback 说明。
        return list(
            _math_verify.parse(
                _preprocess(text),
                parsing_timeout=None,
                raise_on_error=False,
            )
        )
    except Exception:
        return []


def _mv_simplify_item(item: Any) -> Any:
    """把 math_verify 的惰性表达式（如 `25 * UnevaluatedExpr(1/100)`）实际求值。

    math_verify 的 `verify` 对百分比有一个特殊分支：`25%` 与 `25` 都会拿出
    整数部分 25 比较，导致 `25% == 25` 误判为真。这里在比较前统一 `doit()`，
    让 `25%` 变成 `1/4`，既保留 math_verify 的解析，又避免该误判。
    """

    if _sp is not None and isinstance(item, _sp.Basic):
        try:
            return item.doit()
        except Exception:
            return item
    return item


def _mv_for_verify(parsed: list) -> list:
    """math_verify.parse 会同时返回 sympy 表达式和原始字符串。

    `verify` 会把两个列表的元素两两比较；字符串项会带来误判，例如
    `25%` 与 `25` 的原始字符串都是 `'25'`。这里优先只保留 sympy 表达式，
    没有 sympy 项时（纯文本/矩阵等）再退回原列表。
    """

    if _sp is None or not parsed:
        return parsed
    sympy_items = [_mv_simplify_item(item) for item in parsed if isinstance(item, _sp.Basic)]
    return sympy_items or parsed


def _mv_compare(gold_parsed: list, pred_parsed: list) -> tuple[bool, Optional[str]]:
    if not gold_parsed or not pred_parsed:
        return False, None
    try:
        return (
            bool(
                _math_verify.verify(
                    _mv_for_verify(gold_parsed),
                    _mv_for_verify(pred_parsed),
                    timeout_seconds=None,
                    raise_on_error=False,
                )
            ),
            None,
        )
    except Exception as exc:  # 不让单条评测异常静默通过
        return False, f"{type(exc).__name__}: {exc}"


def _sympy_to_str(expr: Any) -> str:
    if expr is None:
        return ""
    if _sp is not None and isinstance(expr, _sp.Basic):
        try:
            if expr.is_Integer:
                return str(int(expr))
            if expr.is_Rational and not expr.is_Integer:
                return f"{expr.p}/{expr.q}"
            if expr.is_Float:
                value = float(expr)
                if value == 0:
                    return "0"
                return format(value, ".15g")
            return _sp.sstr(expr)
        except Exception:
            return str(expr)
    return _normalize_text(str(expr))


def _normalized_from_parsed(parsed: list) -> str:
    if not parsed:
        return ""
    for item in parsed:
        if _sp is not None and isinstance(item, _sp.Basic):
            return _sympy_to_str(_mv_simplify_item(item))
    return _normalize_text(str(parsed[0]))


# ---------------------------------------------------------------------------
# sympy/正则 fallback（与 reward_verifier 完全独立）
# ---------------------------------------------------------------------------


def _normalize_text(text: str) -> str:
    s = _normalize_unicode(text).strip()
    s = re.sub(r"\s+", " ", s)
    s = s.strip(" \t\"'`*_")
    s = re.sub(r"[.。,;；:：!?！？]+$", "", s).strip()
    return s.casefold()


def _find_brace(text: str, open_idx: int) -> tuple[Optional[str], Optional[int]]:
    if open_idx < 0 or open_idx >= len(text) or text[open_idx] != "{":
        return None, None
    depth = 0
    for i in range(open_idx, len(text)):
        if i > 0 and text[i - 1] == "\\":
            continue
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1 : i], i + 1
    return None, None


def _clean_surface(raw: str) -> str:
    s = _normalize_unicode(raw).strip()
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
        if s == before:
            break
    s = re.sub(r"\\(?:text|mathrm|mathbf|mathit)\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\(?:left|right|bigl|bigr|Bigl|Bigr|biggl|biggr|big|Big)\b", "", s)
    s = re.sub(r"\\[,;:! ]", "", s)
    s = s.strip()
    s = re.sub(r"[.。,;；:：!?！？]+$", "", s).strip()
    return s


def _fb_is_math_line(text: str) -> bool:
    """fallback：最后一行是否像一个公式（而不是英文句子）。"""

    s = text.strip()
    if not s or not any(ch in s for ch in "\\^_={}[]"):
        return False
    residue = re.sub(r"\\[A-Za-z]+", "", s)
    residue = re.sub(r"[0-9\s{}()\[\]^_+\-*/=.,:;!%$&|<>?'\"~]", "", residue)
    return len(residue) < 2


_FB_NUM_TOKEN_RE = re.compile(
    r"(?<![\w.])"
    r"[-−]?\s*(?:[\$£€¥₹]\s*)?"
    r"(?:\d{1,3}(?:,\d{3})+|\d+|\.\d+)"
    r"(?:\.\d+)?"
    r"(?:[eE][+-]?\d+)?"
    r"\s*(?:\\?%|percent|percentage)?"
    r"(?:\s*/\s*[+-]?(?:\d+(?:\.\d*)?|\.\d+))?"
)


def _fb_latex_token_at(text: str, start: int) -> Optional[tuple[str, int]]:
    """从 `start` 处的反斜杠命令读一个 LaTeX 片段；返回 (token, end)。"""

    m = re.match(r"\\[A-Za-z]+", text[start:])
    if not m:
        return None
    command = m.group(0)
    end = start + len(command)
    while end < len(text) and text[end].isspace():
        end += 1
    if end < len(text) and text[end] == "{":
        content, after = _find_brace(text, end)
        if content is not None and after is not None:
            end = after
    return text[start:end], end


def _fb_last_math_token(line: str) -> Optional[str]:
    candidates: list[tuple[int, str]] = []
    i = 0
    while i < len(line):
        if line[i] == "\\":
            token_info = _fb_latex_token_at(line, i)
            if token_info is not None:
                token, end = token_info
                candidates.append((i, token.strip()))
                i = end
                continue
        i += 1
    for m in _FB_NUM_TOKEN_RE.finditer(line):
        token = m.group(0).strip()
        if token:
            candidates.append((m.start(), token))
    if not candidates:
        return None
    return max(candidates, key=lambda item: item[0])[1]


def _fb_extract(text: Any, source: str) -> Optional[str]:
    """fallback 的最后答案抽取（独立实现；不复用 reward_verifier）。"""

    if not isinstance(text, str) or not text.strip():
        return None
    s = _LATEX_FRAC_ALIAS.sub(r"\\frac", text.replace("\r\n", "\n").replace("\r", "\n"))

    candidates: list[tuple[int, str]] = []
    for m in re.finditer(r"\\(?:boxed|fbox)\s*", s):
        idx = m.end()
        if idx < len(s) and s[idx] == "{":
            content, _ = _find_brace(s, idx)
            candidates.append((m.start(), content if content is not None else ""))

    for m in re.finditer(r"####", s):
        line_end = s.find("\n", m.end())
        if line_end == -1:
            line_end = len(s)
        candidates.append((m.start(), s[m.end() : line_end]))

    phrase_re = re.compile(
        r"(?:\bfinal\s+answer\b|\banswer\b)\s*(?:is|:|=|：)(?!['’])\s*"
        r"|(?:最终)?答案\s*(?:是|为|[:：])\s*",
        re.IGNORECASE,
    )
    for m in phrase_re.finditer(s):
        line_end = s.find("\n", m.end())
        if line_end == -1:
            line_end = len(s)
        candidates.append((m.start(), s[m.end() : line_end]))

    if candidates:
        _, content = max(candidates, key=lambda item: item[0])
        return _clean_surface(content) or None

    lines = [line.strip() for line in s.splitlines() if line.strip()]
    if not lines:
        return None
    line = lines[-1]
    line = re.sub(r"^[-*•]\s+", "", line)
    line = re.sub(r"^\d+[.)]\s+", "", line)
    line = line.strip("*_` ")

    cleaned = _clean_surface(line)
    if _fb_is_math_line(cleaned):
        return cleaned

    token = _fb_last_math_token(line)
    if source == "pred":
        # 预测的最后一行若只是解释句，不把整句当答案（保持 parse-fail 语义）。
        return token
    # gold：优先行内最后一个数学片段，其次才是纯文本答案。
    if token is not None and token != cleaned:
        return token
    return cleaned or token


@dataclass(frozen=True)
class _FbValue:
    kind: str  # numeric / sympy / text
    value: Any
    norm: str


def _fb_number(text: str) -> Optional[Fraction]:
    """fallback 的数值解析（比 reward 简化，但覆盖 P0 标准用例）。"""

    t = _normalize_unicode(text).strip()
    if not t:
        return None
    if len(t) >= 2 and t[0] == "(" and t[-1] == ")":
        t = t[1:-1].strip()

    # 百分号
    m = re.search(r"\s*(?:\\?%|percent(?:age)?)\s*$", t, flags=re.IGNORECASE)
    if m:
        value = _fb_number(t[: m.start()])
        return None if value is None else value / 100

    # 货币
    t = re.sub(r"^(?:[\$£€¥₹]|USD|EUR|GBP|CNY|RMB)\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"^([+-]?)\s*[\$£€¥₹]\s*", r"\1", t)
    t = t.replace(",", "")

    # \frac{a}{b}
    fm = re.match(r"^([+-]?)\s*\\frac\s*", t)
    if fm:
        idx = fm.end()
        if idx < len(t) and t[idx] == "{":
            num_text, after_num = _find_brace(t, idx)
            if num_text is not None and after_num is not None:
                j = after_num
                while j < len(t) and t[j].isspace():
                    j += 1
                if j < len(t) and t[j] == "{":
                    den_text, after_den = _find_brace(t, j)
                    if den_text is not None and after_den is not None:
                        num = _fb_number(num_text)
                        den = _fb_number(den_text)
                        rest = _clean_surface(t[after_den:])
                        if num is not None and den not in (None, 0):
                            if not rest or not re.sub(
                                r"[A-Za-zµμ°º]+\s*$", "", rest
                            ).strip():
                                value = num / den
                                return -value if fm.group(1) == "-" else value

    # 混合数
    mm = re.fullmatch(r"([+-]?\d+)\s+(\d+)\s*/\s*(\d+)", t)
    if mm:
        whole, num, den = int(mm.group(1)), int(mm.group(2)), int(mm.group(3))
        if den == 0:
            return None
        sign = -1 if whole < 0 else 1
        return Fraction(abs(whole) * den + num, den) * sign

    # a/b
    m = re.fullmatch(rf"([+-]?{_NUMBER_BODY})\s*/\s*([+-]?{_NUMBER_BODY})", t)
    if m:
        try:
            num = Fraction(m.group(1))
            den = Fraction(m.group(2))
        except (ValueError, ZeroDivisionError):
            return None
        if den == 0:
            return None
        return num / den

    # 纯数字
    if re.fullmatch(rf"[+-]?{_NUMBER_BODY}", t):
        try:
            return Fraction(t.rstrip("."))
        except (ValueError, ZeroDivisionError):
            return None

    # 末尾单位：去掉后递归（只处理数字开头 + 单位）
    m = re.fullmatch(
        rf"([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*([A-Za-zµμ°º]+(?:\^?\d+)?)", t
    )
    if m:
        return _fb_number(m.group(1))

    return None


def _latex_to_python(text: str) -> str:
    """把常见 LaTeX 转成 sympy 可 sympify 的表达式（fallback 专用）。

    不依赖 antlr4（sympy.parse_latex 对 antlr4 版本有硬校验，本机 4.13.2 会
    ImportError；math_verify 自己带 latex2sympy2_extended，不受影响）。
    """

    s = text.replace("\\left", "").replace("\\right", "")
    s = re.sub(r"\\(?:text|mathrm|mathbf|mathit)\{([^{}]*)\}", r"\1", s)
    out: list[str] = []
    i = 0
    while i < len(s):
        if s.startswith("\\frac", i):
            j = i + len("\\frac")
            while j < len(s) and s[j].isspace():
                j += 1
            if j < len(s) and s[j] == "{":
                num, after_num = _find_brace(s, j)
                if num is not None and after_num is not None:
                    k = after_num
                    while k < len(s) and s[k].isspace():
                        k += 1
                    if k < len(s) and s[k] == "{":
                        den, after_den = _find_brace(s, k)
                        if den is not None and after_den is not None:
                            out.append(
                                "(("
                                + _latex_to_python(num)
                                + ")/("
                                + _latex_to_python(den)
                                + "))"
                            )
                            i = after_den
                            continue

        if s.startswith("\\sqrt", i):
            j = i + len("\\sqrt")
            while j < len(s) and s[j].isspace():
                j += 1
            if j < len(s) and s[j] == "{":
                radicand, after = _find_brace(s, j)
                if radicand is not None and after is not None:
                    out.append("sqrt(" + _latex_to_python(radicand) + ")")
                    i = after
                    continue

        if s.startswith("\\pi", i):
            out.append("pi")
            i += len("\\pi")
            continue
        if s.startswith("\\cdot", i) or s.startswith("\\times", i):
            out.append("*")
            i += 5
            continue
        if s.startswith("\\div", i):
            out.append("/")
            i += 4
            continue
        if s[i] in "{}":
            i += 1
            continue
        out.append(s[i])
        i += 1

    result = "".join(out)
    # 2pi / 2sqrt(2) / 2(3) 这类隐式乘法补 `*`。
    result = re.sub(r"(?<=[0-9)])(?=(?:pi|sqrt|E\b|\())", "*", result)
    result = re.sub(r"(?<=pi)(?=\()", "*", result)
    result = re.sub(r"\s+", "", result)
    return result


def _fb_to_sympy(text: str):
    if _sp is None:
        return None
    s = _clean_surface(text)
    if not s:
        return None
    try:
        if _parse_latex is not None:
            return _parse_latex(s, strict=False)
    except Exception:
        pass
    try:
        return _sp.sympify(_latex_to_python(s), evaluate=True)
    except Exception:
        return None


def _looks_like_formula(s: str) -> bool:
    """判断短字符串是否值得交给 sympy（避免把英文句子 sympify 成符号）。"""

    if "\\" in s or any(ch in s for ch in "^_={}[]=()"):
        return True
    if re.search(r"[A-Za-z]\s*[+\-*/]|[+\-*/]\s*[A-Za-z]", s):
        return True
    if re.search(r"\d\s*[+\-*/]\s*\d", s):
        return True
    if re.search(r"\d\s*(?:pi|sqrt|E)\b", s):
        return True
    return False


def _fb_value(candidate: str) -> Optional[_FbValue]:
    if candidate is None:
        return None
    s = _clean_surface(candidate)
    if not s or _normalize_text(s) in _FB_SENTINELS:
        return None

    number = _fb_number(s)
    if number is not None:
        if number.denominator == 1:
            norm = str(number.numerator)
        else:
            norm = f"{number.numerator}/{number.denominator}"
        return _FbValue("numeric", number, norm)

    if _looks_like_formula(s):
        expr = _fb_to_sympy(s)
        if expr is not None:
            return _FbValue("sympy", expr, _sympy_to_str(expr))

    if _is_plain_text(s):
        return _FbValue("text", _normalize_text(s), _normalize_text(s))
    return None


def _is_plain_text(s: str) -> bool:
    if not s or len(s) > 80 or "\n" in s:
        return False
    if "\\" in s or any(ch in s for ch in "^_{}[]="):
        return False
    return True


def _num_equal(a: Fraction, b: Fraction) -> bool:
    if a == b:
        return True
    try:
        return abs(float(a) - float(b)) <= NUMERIC_TOLERANCE
    except (OverflowError, ValueError):
        return False


def _fb_compare(pred: _FbValue, gold: _FbValue) -> bool:
    if pred.kind == "text" or gold.kind == "text":
        return pred.kind == gold.kind and pred.value == gold.value

    if pred.kind == "numeric" and gold.kind == "numeric":
        return _num_equal(pred.value, gold.value)

    if _sp is None:
        return pred.norm == gold.norm

    # 至少一边是 sympy：统一转 sympy 比较；数值容差兜底。
    def as_expr(value: _FbValue):
        if value.kind == "numeric":
            return _sp.Rational(value.value.numerator, value.value.denominator)
        return value.value

    try:
        pa, ga = as_expr(pred), as_expr(gold)
        if _sp.simplify(pa - ga) == 0:
            return True
        try:
            return abs(complex(pa.evalf()) - complex(ga.evalf())) <= NUMERIC_TOLERANCE
        except Exception:
            return False
    except Exception:
        return pred.norm == gold.norm


def _fb_parse(text: Any, source: str) -> Optional[_FbValue]:
    candidate = _fb_extract(text, source=source)
    if candidate is None:
        return None
    return _fb_value(candidate)


# ---------------------------------------------------------------------------
# 后端选择与公开 API
# ---------------------------------------------------------------------------


def _resolve_backend(force_backend: Optional[str]) -> str:
    if force_backend in (None, "auto"):
        return BACKEND
    if force_backend in ("math_verify", "mv"):
        if not MATH_VERIFY_AVAILABLE:
            raise RuntimeError("math_verify is not available")
        return "math_verify"
    if force_backend in ("sympy_fallback", "fallback"):
        return "sympy_fallback"
    raise ValueError(f"unknown force_backend: {force_backend!r}")


def _run_math_verify(pred: Any, gold: Any) -> EvalResult:
    if not MATH_VERIFY_AVAILABLE:  # pragma: no cover - 由 _resolve_backend 保证
        return EvalResult(
            False,
            EvalStatus.BACKEND_ERROR,
            "",
            "",
            "math_verify",
            "math_verify unavailable",
            _MATH_VERIFY_IMPORT_ERROR,
        )

    gold_parsed = _mv_parse(gold)
    pred_parsed = _mv_parse(pred)
    normalized_gold = _normalized_from_parsed(gold_parsed)
    normalized_pred = _normalized_from_parsed(pred_parsed)

    if not gold_parsed:
        return EvalResult(
            False,
            EvalStatus.GOLD_INVALID,
            normalized_pred,
            "",
            "math_verify",
            "gold parse returned empty",
        )
    if not pred_parsed:
        return EvalResult(
            False,
            EvalStatus.PRED_PARSE_FAIL,
            "",
            normalized_gold,
            "math_verify",
            "prediction parse returned empty",
        )

    ok, error = _mv_compare(gold_parsed, pred_parsed)
    if error is not None:
        return EvalResult(
            False,
            EvalStatus.BACKEND_ERROR,
            normalized_pred,
            normalized_gold,
            "math_verify",
            "math_verify raised",
            error,
        )
    return EvalResult(
        ok,
        EvalStatus.CORRECT if ok else EvalStatus.INCORRECT,
        normalized_pred,
        normalized_gold,
        "math_verify",
        "math_verify verify",
    )


def _run_fallback(pred: Any, gold: Any) -> EvalResult:
    gold_value = _fb_parse(gold, source="gold")
    pred_value = _fb_parse(pred, source="pred")
    normalized_gold = gold_value.norm if gold_value is not None else ""
    normalized_pred = pred_value.norm if pred_value is not None else ""

    if gold_value is None:
        return EvalResult(
            False,
            EvalStatus.GOLD_INVALID,
            normalized_pred,
            "",
            "sympy_fallback",
            "gold parse returned empty",
        )
    if pred_value is None:
        return EvalResult(
            False,
            EvalStatus.PRED_PARSE_FAIL,
            "",
            normalized_gold,
            "sympy_fallback",
            "prediction parse returned empty",
        )

    ok = _fb_compare(pred_value, gold_value)
    return EvalResult(
        ok,
        EvalStatus.CORRECT if ok else EvalStatus.INCORRECT,
        normalized_pred,
        normalized_gold,
        "sympy_fallback",
        "sympy fallback compare",
    )


def verify_detail(
    pred: Any,
    gold: Any,
    *,
    force_backend: Optional[str] = None,
) -> EvalResult:
    """返回完整结果；gold invalid 先于 pred parse-fail 判定（与 reward 侧一致）。"""

    backend = _resolve_backend(force_backend)
    if backend == "math_verify":
        return _run_math_verify(pred, gold)
    return _run_fallback(pred, gold)


def verify(
    pred: Any,
    gold: Any,
    *,
    force_backend: Optional[str] = None,
) -> tuple[bool, str]:
    """评测 verifier：返回 `(是否正确, 归一化后的 gold 字符串)`。

    第二个返回值用于 preds/results 落盘时记录统一口径；pred 的归一化字符串可
    通过 `verify_detail(...).normalized_pred` 获取。
    """

    result = verify_detail(pred, gold, force_backend=force_backend)
    return result.correct, result.normalized_gold


def verify_bool(
    pred: Any,
    gold: Any,
    *,
    force_backend: Optional[str] = None,
) -> bool:
    """只取 bool 的便捷入口（给只需要 pass@1 的汇总脚本用）。"""

    return verify_detail(pred, gold, force_backend=force_backend).correct


def normalize_answer(text: Any, *, force_backend: Optional[str] = None) -> Optional[str]:
    """只归一化一个答案字符串；解析失败返回 None。"""

    backend = _resolve_backend(force_backend)
    if backend == "math_verify":
        parsed = _mv_parse(text)
        if not parsed:
            return None
        return _normalized_from_parsed(parsed) or None
    value = _fb_parse(text, source="gold")
    return value.norm if value is not None else None


def backend_info() -> dict:
    """记录到 results 的后端/版本信息（P0 要求 math_verify 版本写入 results）。"""

    return {
        "backend": BACKEND,
        "math_verify_available": MATH_VERIFY_AVAILABLE,
        "math_verify_version": MATH_VERIFY_VERSION or "not_installed",
        "math_verify_parse_timeout": None,
        "math_verify_dependencies": {
            "latex2sympy2_extended": _pkg_version("latex2sympy2_extended"),
            "antlr4-python3-runtime": _pkg_version("antlr4-python3-runtime"),
        },
        "sympy_version": getattr(_sp, "__version__", None),
        "fallback_reason": _MATH_VERIFY_IMPORT_ERROR,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "timeout_note": (
            "math_verify timeout disabled (parsing_timeout=None / timeout_seconds=None) "
            "because Windows multiprocessing spawn fails in this environment; "
            "parsing still uses math_verify in-process."
        ),
    }


def format_ok(text: Any) -> bool:
    """兼容旧调用：输出是否含 `####` 或 `\\boxed{}`（评测侧仅做粗格式统计）。"""

    return isinstance(text, str) and (
        "####" in text or "\\boxed" in text or "\\fbox" in text
    )
