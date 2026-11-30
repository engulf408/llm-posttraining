"""P0 verifier 单测：训练 reward verifier 与评测 verifier（math_verify）。

覆盖：
- GSM8K `####`、MATH `\\boxed{}`、DeepMath/纯 gold；
- 分数 / `\\frac` / `\\dfrac` / 小数 / 百分比 / 负数 / 千分位逗号 / 货币 / 单位；
- pred parse-fail 与 gold invalid 四态分离；
- 两套 verifier 在标准 case 上的一致性；
- math_verify 版本记录与 sympy/正则 fallback；
- 本地 GSM8K / MATH-500 **fixtures 小样本** gold 回放（`data/fixtures/`，随仓库分发）。

运行：
    cd projects/project2-posttrain
    E:\\anaconda\\envs\\qwen\\python.exe -m pytest tests/test_verifiers.py -q

数据来源：`data/fixtures/gsm8k_dev_sample.jsonl`（40 条，来自项目 1 GSM8K dev 的只读样本）
与 `data/fixtures/math500_dev_sample.jsonl`（40 条，来自 MATH-500 test）。
公开仓库不再依赖项目 1 的 gitignored 数据；fixtures 缺失时相关用例 skip。
"""

from __future__ import annotations

import importlib.metadata
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]  # projects/project2-posttrain
SRC = ROOT / "src"
GSM8K_DEV = ROOT / "data" / "fixtures" / "gsm8k_dev_sample.jsonl"
MATH500_DEV = ROOT / "data" / "fixtures" / "math500_dev_sample.jsonl"

sys.path.insert(0, str(SRC))

import eval_verifier as ev  # noqa: E402
import reward_verifier as rv  # noqa: E402


@dataclass(frozen=True)
class Case:
    cid: str
    pred: str | None
    gold: str | None
    expected: bool
    status: str
    tags: tuple[str, ...] = ()


# 61 个标准 case：两套 verifier（含 eval fallback）必须一致。
CASES: list[Case] = [
    # ---------------- GSM8K / 基本格式 ----------------
    Case("gsm_hash_exact", "#### 36", "#### 36", True, "correct", ("gsm8k", "format")),
    Case("gsm_hash_comma", "reason\n#### 1,234", "#### 1234", True, "correct", ("gsm8k", "comma")),
    Case("gsm_answer_phrase", "The answer is 18.", "#### 18", True, "correct", ("gsm8k", "last_answer")),
    Case("gsm_last_line_currency", "She makes $18.", "#### 18", True, "correct", ("gsm8k", "unit")),
    Case("gsm_decimal_zero", "#### 36", "#### 36.0", True, "correct", ("gsm8k", "decimal")),
    Case("gsm_wrong", "#### 18", "#### 17", False, "incorrect", ("gsm8k", "wrong")),
    Case("gsm_wrong2", "#### 36", "#### 37", False, "incorrect", ("gsm8k", "wrong")),
    Case("gsm_currency_comma", "#### 1,200", "#### 1200.00", True, "correct", ("gsm8k", "comma", "unit")),
    Case("gsm_negative", "#### -5", "#### -5", True, "correct", ("gsm8k", "negative")),
    Case("gsm_negative_wrong", "#### -5", "#### 5", False, "incorrect", ("gsm8k", "negative")),
    Case("gsm_decimal_trailing", "#### 3.50", "#### 3.5", True, "correct", ("gsm8k", "decimal")),
    Case("gsm_plus_sign", "#### +36", "#### 36", True, "correct", ("gsm8k", "format")),
    Case("gsm_unit_students", "#### 36 students", "#### 36", True, "correct", ("gsm8k", "unit")),
    Case("gsm_unit_kg", "#### 3.5 kg", "#### 3.5", True, "correct", ("gsm8k", "unit", "decimal")),
    Case("gsm_unit_cm2", "#### 12 cm^2", "#### 12", True, "correct", ("gsm8k", "unit")),
    # ---------------- 分数 / LaTeX ----------------
    Case("frac_slash_decimal", "#### 1/2", "#### 0.5", True, "correct", ("fraction", "decimal")),
    Case("frac_boxed_vs_decimal", "#### 0.5", "\\boxed{\\frac{1}{2}}", True, "correct", ("fraction", "latex")),
    Case("frac_equivalent", "#### 2/4", "#### \\dfrac{1}{2}", True, "correct", ("fraction", "latex")),
    Case("frac_boxed", "\\boxed{\\frac{1}{2}}", "#### 0.5", True, "correct", ("fraction", "latex")),
    Case("frac_negative", "\\boxed{-\\frac{3}{4}}", "#### -0.75", True, "correct", ("fraction", "latex", "negative")),
    Case("frac_dfrac", "\\boxed{\\dfrac{5}{8}}", "#### 0.625", True, "correct", ("fraction", "latex", "decimal")),
    Case("frac_sevenths", "#### \\frac{7}{3}", "7/3", True, "correct", ("fraction", "latex", "gold_format")),
    Case("frac_repeating", "#### 0.333333333", "1/3", True, "correct", ("fraction", "decimal")),
    Case("frac_negative_slash", "#### -3/4", "\\boxed{-\\dfrac{3}{4}}", True, "correct", ("fraction", "latex", "negative")),
    Case("frac_improper", "#### 7/2", "#### 3.5", True, "correct", ("fraction", "decimal")),
    # ---------------- 百分比 ----------------
    Case("pct_decimal", "#### 25%", "#### 0.25", True, "correct", ("percent", "decimal")),
    Case("pct_fraction", "#### 25%", "#### 1/4", True, "correct", ("percent", "fraction")),
    Case("pct_phrase", "The answer is 12.5%", "#### 0.125", True, "correct", ("percent", "last_answer")),
    Case("pct_100", "#### 100%", "#### 1", True, "correct", ("percent", "integer")),
    Case("pct_wrong", "#### 25%", "#### 25", False, "incorrect", ("percent", "wrong")),
    Case("pct_latex", "\\boxed{50\\%}", "#### 0.5", True, "correct", ("percent", "latex")),
    # ---------------- 符号 / MATH 风格 ----------------
    Case("sym_pi_boxed", "\\boxed{2\\pi}", "#### 2\\pi", True, "correct", ("math", "latex", "symbolic")),
    Case("sym_pi_both", "#### 2\\pi", "\\boxed{2\\pi}", True, "correct", ("math", "latex", "symbolic")),
    Case("sym_sqrt", "\\boxed{\\sqrt{2}}", "\\boxed{\\sqrt{2}}", True, "correct", ("math", "latex", "symbolic")),
    Case(
        "sym_frac_sqrt",
        "\\boxed{\\frac{\\sqrt{2}}{2}}",
        "\\boxed{\\frac{\\sqrt{2}}{2}}",
        True,
        "correct",
        ("math", "latex", "symbolic"),
    ),
    Case("sym_pi_wrong", "\\boxed{2\\pi}", "\\boxed{3\\pi}", False, "incorrect", ("math", "latex", "symbolic")),
    # ---------------- 纯 gold / 无 marker gold ----------------
    Case("gold_plain", "#### 42", "42", True, "correct", ("gold_format",)),
    Case("gold_plain_phrase", "The final answer is 42", "42", True, "correct", ("gold_format", "last_answer")),
    Case("gold_plain_fraction", "#### 7/3", "7/3", True, "correct", ("gold_format", "fraction")),
    Case("gold_plain_decimal", "#### 0.5", "0.5", True, "correct", ("gold_format", "decimal")),
    # ---------------- pred parse-fail ----------------
    Case("pf_empty", "", "#### 36", False, "pred_parse_fail", ("parse_fail",)),
    Case("pf_idk", "I don't know.", "#### 36", False, "pred_parse_fail", ("parse_fail",)),
    Case("pf_empty_hash", "incomplete... ####", "#### 36", False, "pred_parse_fail", ("parse_fail",)),
    Case("pf_empty_boxed", "\\boxed{}", "#### 36", False, "pred_parse_fail", ("parse_fail",)),
    Case("pf_empty_phrase", "答案是：", "#### 36", False, "pred_parse_fail", ("parse_fail",)),
    Case("pf_hash_space", "#### ", "#### 36", False, "pred_parse_fail", ("parse_fail",)),
    # ---------------- gold invalid ----------------
    Case("gi_empty", "#### 36", "", False, "gold_invalid", ("gold_invalid",)),
    Case("gi_empty_hash", "#### 36", "####", False, "gold_invalid", ("gold_invalid",)),
    Case("gi_empty_boxed", "#### 36", "\\boxed{}", False, "gold_invalid", ("gold_invalid",)),
    Case("gi_na", "#### 36", "N/A", False, "gold_invalid", ("gold_invalid",)),
    Case("gi_question", "#### 36", "?", False, "gold_invalid", ("gold_invalid",)),
    Case("gi_none_str", "#### 36", "None", False, "gold_invalid", ("gold_invalid",)),
    Case("gi_none_obj", "#### 36", None, False, "gold_invalid", ("gold_invalid",)),
    Case("gi_priority", "", "?", False, "gold_invalid", ("gold_invalid", "priority")),
    # ---------------- 最后答案 / 推理文本 ----------------
    Case("last_answer_early_number", "3+4=7, then #### 8", "#### 8", True, "correct", ("last_answer", "gsm8k")),
    Case("last_answer_phrase", "The answer is 7.", "#### 8", False, "incorrect", ("last_answer", "wrong")),
    Case("last_answer_currency", "Total is $1,200.", "#### 1200", True, "correct", ("last_answer", "unit", "comma")),
    Case("last_answer_percent", "So it is 25%.", "#### 0.25", True, "correct", ("last_answer", "percent")),
    Case("last_answer_negative", "Thus, -5", "#### -5", True, "correct", ("last_answer", "negative")),
    # ---------------- gold 是完整解答 ----------------
    Case("gold_solution", "#### 18", "Janet sells eggs.\n#### 18", True, "correct", ("gold_format", "gsm8k")),
    Case(
        "gold_math_solution",
        "\\boxed{\\frac{1}{2}}",
        "Solution text.\n\\boxed{\\frac{1}{2}}",
        True,
        "correct",
        ("gold_format", "math", "latex"),
    ),
]


# 已知差异：两套实现刻意不同或受 math_verify 语义影响；单独锁定，不混入标准一致率。
# (id, pred, gold, reward_expected, eval_math_verify_expected, eval_fallback_expected)
KNOWN_DIFFERENCES = [
    # reward 不做符号运算；eval 用 sympy/math_verify 会算 0.1+0.2=0.3
    ("arith_expression", "#### 0.1+0.2", "#### 0.3", False, True, True),
    # math_verify 0.9.0 对 `#### 1e3` 只抽到 1；reward/sympy fallback 解析 1000
    ("scientific_notation", "#### 1e3", "#### 1000", True, False, True),
    # reward 不对 2*pi 做数值求值；eval 用 math_verify 数值比较
    ("pi_numeric", "#### 2\\pi", "#### 6.283185307", False, True, True),
    # reward 支持非数值精确匹配；math_verify 对 text answer 返回空 => gold invalid
    ("text_answer", "#### no solution", "#### no solution", True, False, True),
    # math_verify 把 x=3 抽成 3；fallback 的 sympify 不解方程 => gold invalid
    ("equation_text", "#### x=3", "#### x=3", True, True, False),
    # reward 容差 1e-4；math_verify 默认 float_rounding=6 更严格
    ("tolerance_boundary", "#### 36.00009", "#### 36", True, False, True),
]


# ---------------------------------------------------------------------------
# 标准 case：两套 verifier 必须一致
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=[case.cid for case in CASES])
def test_both_verifiers_agree(case: Case):
    reward = rv.verify_detail(case.pred, case.gold)
    scored = ev.verify_detail(case.pred, case.gold)

    assert reward.correct == case.expected, f"reward: {reward}"
    assert scored.correct == case.expected, f"eval(math_verify): {scored}"
    assert reward.status.value == case.status, f"reward status: {reward}"
    assert scored.status.value == case.status, f"eval status: {scored}"

    # 公开 bool API 也不能漂移。
    assert rv.verify(case.pred, case.gold) == case.expected
    ok, normalized_gold = ev.verify(case.pred, case.gold)
    assert ok == case.expected
    if case.status in ("correct", "incorrect", "pred_parse_fail"):
        assert normalized_gold != ""
    if case.status == "gold_invalid":
        assert normalized_gold == ""


@pytest.mark.parametrize("case", CASES, ids=[case.cid for case in CASES])
def test_eval_fallback_agrees(case: Case):
    """math_verify 不可用时的 sympy/正则 fallback（与 reward 代码路径独立）。"""

    fallback = ev.verify_detail(case.pred, case.gold, force_backend="fallback")
    assert fallback.backend == "sympy_fallback"
    assert fallback.correct == case.expected, f"eval(fallback): {fallback}"
    assert fallback.status.value == case.status, f"eval fallback status: {fallback}"


def test_standard_consistency_rate():
    total = len(CASES)
    agree = 0
    for case in CASES:
        reward = rv.verify(case.pred, case.gold)
        scored, _ = ev.verify(case.pred, case.gold)
        if reward == scored == case.expected:
            agree += 1
    assert total >= 40
    assert len({case.cid for case in CASES}) == total
    assert agree == total, f"consistency {agree}/{total}"


def test_category_coverage():
    counts = Counter(tag for case in CASES for tag in case.tags)
    required = {
        "gsm8k",
        "math",
        "fraction",
        "latex",
        "comma",
        "percent",
        "negative",
        "parse_fail",
        "gold_invalid",
    }
    missing = required - set(counts)
    assert not missing, f"missing categories: {missing}; counts={dict(counts)}"
    for tag in required:
        assert counts[tag] >= 1


# ---------------------------------------------------------------------------
# reward verifier 细节
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("blah\n#### 1,234", "1234"),
        ("#### 36.0", "36"),
        ("\\boxed{\\dfrac{5}{8}}", "0.625"),
        ("The answer is 25%", "0.25"),
        ("#### 3.5 kg", "3.5"),
        ("#### -\\frac{3}{4}", "-0.75"),
        ("#### 2\\pi", "2\\pi"),
        ("#### 1/3", "1/3"),
        ("#### 7/2", "3.5"),
        ("I don't know.", None),
        ("####", None),
        ("", None),
    ],
)
def test_reward_extract_answer(text: str, expected: str | None):
    assert rv.extract_answer(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("#### 36", True),
        ("\\boxed{36}", True),
        ("Thus, \\boxed{\\frac{1}{2}}", True),
        ("#### 3.5 kg", True),
        ("#### 25%", True),
        ("#### no solution", True),
        ("The answer is 36", False),
        ("36", False),
        ("####", False),
        ("\\boxed{}", False),
        ("", False),
        ("#### 36\nHope this helps.", False),
    ],
)
def test_format_ok(text: str, expected: bool):
    assert rv.format_ok(text) is expected


def test_numeric_tolerance_1e_4():
    assert rv.verify("#### 36.00009", "#### 36") is True
    assert rv.verify("#### 36.0002", "#### 36") is False
    assert rv.verify("#### 0.33333", "#### 1/3") is True
    assert rv.verify("#### 1/3", "#### 0.3334") is True
    assert rv.verify("#### 1.4142", "#### \\sqrt{2}") is False  # 非数值 vs 数值，不强行求值


def test_gold_invalid_and_pred_parse_fail_are_distinct():
    parse_fail = rv.verify_detail("I don't know.", "#### 36")
    gold_invalid = rv.verify_detail("#### 36", "")
    gold_first = rv.verify_detail("", "?")

    assert parse_fail.status is rv.VerifyStatus.PRED_PARSE_FAIL
    assert gold_invalid.status is rv.VerifyStatus.GOLD_INVALID
    assert gold_first.status is rv.VerifyStatus.GOLD_INVALID
    assert not parse_fail.correct and not gold_invalid.correct and not gold_first.correct
    assert parse_fail.pred_answer is None and parse_fail.gold_answer == "36"
    assert gold_invalid.gold_answer is None

    assert rv.is_gold_valid("#### 36") is True
    assert rv.is_gold_valid("N/A") is False
    assert rv.is_gold_valid(None) is False


def test_priority_gold_invalid_before_parse_fail():
    result = ev.verify_detail("", "?")
    assert result.status.value == "gold_invalid"


# ---------------------------------------------------------------------------
# eval verifier / math_verify
# ---------------------------------------------------------------------------


def test_math_verify_backend_and_version():
    assert ev.MATH_VERIFY_AVAILABLE is True, "P0 要求安装 math_verify；当前环境未装"
    assert ev.MATH_VERIFY_OK is True
    assert ev.MATH_VERIFY_VERSION == importlib.metadata.version("math-verify")
    assert ev.MATH_VERIFY_VERSION == "0.9.0"
    info = ev.backend_info()
    assert info["backend"] == "math_verify"
    assert info["math_verify_version"] == "0.9.0"
    assert info["math_verify_parse_timeout"] is None
    assert info["math_verify_dependencies"]["latex2sympy2_extended"] == "1.11.0"
    assert info["math_verify_dependencies"]["antlr4-python3-runtime"] == "4.13.2"


def test_eval_verify_returns_bool_and_normalized_gold():
    ok, normalized = ev.verify("\\boxed{\\frac{1}{2}}", "#### 0.5")
    assert ok is True
    assert normalized == "0.5"
    assert ev.verify_bool("\\boxed{\\frac{1}{2}}", "#### 0.5") is True

    ok, normalized = ev.verify("#### 25%", "#### 1/4")
    assert ok is True
    assert normalized == "1/4"

    ok, normalized = ev.verify("#### 36", "")
    assert ok is False
    assert normalized == ""


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("\\boxed{\\frac{1}{2}}", "1/2"),
        ("#### 25%", "1/4"),
        ("#### 36.0", "36"),
        ("\\boxed{2\\pi}", "2*pi"),
        ("#### 7/3", "7/3"),
        ("N/A", None),
        ("I don't know.", None),
    ],
)
def test_eval_normalize_answer(text: str, expected: str | None):
    assert ev.normalize_answer(text) == expected


def test_eval_rejects_percentage_false_positive():
    """math_verify 原生把 25% 与 25 都抽成整数 25；eval 侧 doit() 后必须判错。"""

    ok, normalized = ev.verify("#### 25%", "#### 25")
    assert ok is False
    assert normalized == "25"
    assert ev.verify("#### 25%", "#### 0.25")[0] is True


def test_eval_force_backend_rejects_unknown():
    with pytest.raises(ValueError):
        ev.verify("#### 36", "#### 36", force_backend="bogus")


# ---------------------------------------------------------------------------
# 已知差异（文档化，不参与标准一致率）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("cid", "pred", "gold", "reward_expected", "mv_expected", "fb_expected"),
    KNOWN_DIFFERENCES,
    ids=[item[0] for item in KNOWN_DIFFERENCES],
)
def test_known_differences(cid, pred, gold, reward_expected, mv_expected, fb_expected):
    reward = rv.verify(pred, gold)
    scored, _ = ev.verify(pred, gold)
    fallback, _ = ev.verify(pred, gold, force_backend="fallback")
    assert (reward, scored, fallback) == (reward_expected, mv_expected, fb_expected), cid


# ---------------------------------------------------------------------------
# 独立性与 CPU-only
# ---------------------------------------------------------------------------


def _imports(path: Path) -> list[str]:
    source = path.read_text(encoding="utf-8")
    return [
        match.group(1)
        for match in re.finditer(r"^\s*(?:from|import)\s+([A-Za-z_][\w.]*)", source, re.MULTILINE)
    ]


def test_verifier_code_paths_are_independent():
    reward_imports = _imports(SRC / "reward_verifier.py")
    eval_imports = _imports(SRC / "eval_verifier.py")

    assert "eval_verifier" not in reward_imports
    assert "reward_verifier" not in eval_imports
    assert not any(name.startswith("math_verify") for name in reward_imports)
    assert "math_verify" in eval_imports
    # eval 必须有自己的 fallback，而不是调用 reward。
    assert any(name == "sympy" for name in eval_imports)


def test_cpu_only_no_gpu_imports():
    for filename in ("reward_verifier.py", "eval_verifier.py"):
        source = (SRC / filename).read_text(encoding="utf-8")
        imports = _imports(SRC / filename)
        for gpu_lib in ("torch", "tensorflow", "jax", "cupy"):
            assert not any(name == gpu_lib or name.startswith(f"{gpu_lib}.") for name in imports), (
                filename,
                gpu_lib,
                imports,
            )
        assert "torch.cuda" not in source
        assert ".cuda(" not in source
        assert '.to("cuda")' not in source


# ---------------------------------------------------------------------------
# 本地 GSM8K gold 回放
# ---------------------------------------------------------------------------


def _read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


@pytest.mark.skipif(not GSM8K_DEV.exists(), reason=f"本地 GSM8K 数据不存在: {GSM8K_DEV}")
def test_gsm8k_gold_replay_local():
    """用项目 1 的 GSM8K dev.jsonl 做 gold 回放（只读；40 题 × 4 种输出）。"""

    rows = _read_jsonl(GSM8K_DEV)
    assert len(rows) >= 40, f"dev.jsonl 行数不足: {len(rows)}"
    replay_rows = rows[:40]

    checks = 0
    for row in replay_rows:
        gold_text = row["answer"]
        gold_value = str(row["gold"]).strip()

        # 正确格式（带 `####`）。
        correct_pred = f"Let's solve step by step.\n#### {gold_value}"
        for verifier_name, detail in (
            ("reward", rv.verify_detail(correct_pred, gold_text)),
            ("eval", ev.verify_detail(correct_pred, gold_text)),
        ):
            checks += 1
            assert detail.correct is True, (verifier_name, row["id"], detail)

        # 归一化变体：整数值加 .0（36 -> 36.0），两套都应判对。
        if gold_value.lstrip("-").isdigit():
            decimal_pred = f"#### {int(gold_value)}.0"
            checks += 2
            assert rv.verify(decimal_pred, gold_text) is True, (row["id"], "reward decimal")
            assert ev.verify(decimal_pred, gold_text)[0] is True, (row["id"], "eval decimal")

            wrong_pred = f"#### {int(gold_value) + 1}"
            checks += 2
            assert rv.verify(wrong_pred, gold_text) is False, (row["id"], "reward wrong")
            assert ev.verify(wrong_pred, gold_text)[0] is False, (row["id"], "eval wrong")

        # parse-fail 不计 correct；两套状态一致。
        parse_fail_pred = "I cannot determine the answer."
        checks += 2
        reward_pf = rv.verify_detail(parse_fail_pred, gold_text)
        eval_pf = ev.verify_detail(parse_fail_pred, gold_text)
        assert reward_pf.correct is False
        assert eval_pf.correct is False
        assert reward_pf.status.value == "pred_parse_fail"
        assert eval_pf.status.value == "pred_parse_fail"

        # gold 文本本身应可抽取。
        assert rv.extract_answer(gold_text) is not None, (row["id"], "reward gold extract")
        assert ev.normalize_answer(gold_text) is not None, (row["id"], "eval gold normalize")

    assert checks >= 40 * 4
    print(f"\n[gsm8k replay] rows={len(replay_rows)} checks={checks} file={GSM8K_DEV}")


@pytest.mark.skipif(not GSM8K_DEV.exists(), reason=f"本地 GSM8K 数据不存在: {GSM8K_DEV}")
def test_gsm8k_gold_invalid_separation():
    """gold 占位符在真实数据流里应单独计 gold_invalid，而不是 pred parse-fail。"""

    rows = _read_jsonl(GSM8K_DEV)
    assert rows
    gold_text = rows[0]["answer"]
    gold_value = str(rows[0]["gold"]).strip()
    pred = f"#### {gold_value}"

    for bad_gold in ("", "####", "N/A", "?", "None"):
        assert rv.verify_detail(pred, bad_gold).status.value == "gold_invalid"
        assert ev.verify_detail(pred, bad_gold).status.value == "gold_invalid"
    # 正常 gold 不能误报 invalid。
    assert rv.verify_detail(pred, gold_text).status.value == "correct"
    assert ev.verify_detail(pred, gold_text).status.value == "correct"


@pytest.mark.skipif(not MATH500_DEV.exists(), reason=f"本地 MATH-500 数据不存在: {MATH500_DEV}")
def test_math500_gold_replay_local():
    """用 P0 数据线的 MATH-500 test 前 20 题做 `\\boxed{}` gold 回放（只读）。"""

    rows = _read_jsonl(MATH500_DEV)
    assert len(rows) >= 20, f"MATH-500 行数不足: {len(rows)}"
    replay_rows = rows[:20]

    checks = 0
    for row in replay_rows:
        gold_text = row["answer"]
        gold_value = str(row["gold"]).strip()
        correct_pred = f"Let's solve step by step.\n\\boxed{{{gold_value}}}"

        for verifier_name, detail in (
            ("reward", rv.verify_detail(correct_pred, gold_text)),
            ("eval", ev.verify_detail(correct_pred, gold_text)),
        ):
            checks += 1
            assert detail.correct is True, (verifier_name, row["id"], detail)

        parse_fail_pred = "I cannot solve this problem."
        checks += 2
        assert rv.verify_detail(parse_fail_pred, gold_text).status.value == "pred_parse_fail"
        assert ev.verify_detail(parse_fail_pred, gold_text).status.value == "pred_parse_fail"

        checks += 2
        assert rv.verify_detail(correct_pred, "").status.value == "gold_invalid"
        assert ev.verify_detail(correct_pred, "").status.value == "gold_invalid"

        # gold 全文本身应可抽取（完整解答里应包含 boxed 答案）。
        assert rv.extract_answer(gold_text) is not None, (row["id"], "reward gold extract")
        assert ev.normalize_answer(gold_text) is not None, (row["id"], "eval gold normalize")

    assert checks >= 20 * 4
    print(f"\n[math500 replay] rows={len(replay_rows)} checks={checks} file={MATH500_DEV}")


if __name__ == "__main__":
    # 便于本地快速查看数据集来源与 case 统计（pytest 运行时不会进入）。
    counts = Counter(tag for case in CASES for tag in case.tags)
    print(f"cases={len(CASES)} tags={dict(counts)}")
    print(f"gsm8k_dev={GSM8K_DEV} exists={GSM8K_DEV.exists()}")
    print(f"math_verify={ev.MATH_VERIFY_VERSION} backend={ev.BACKEND}")
