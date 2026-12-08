"""Build 18-page complete-story deck for project 2.

Output:
  reports/ppt_full/项目2_后训练实验_完整版_20261208.pptx
  reports/ppt_full/项目2_后训练实验_完整版_20261208.md

All facts are sourced in reports/ppt_full/FACT_LEDGER.md.
Charts are native python-pptx charts using local results JSON.
"""
from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches, Pt

PROJ = Path(__file__).resolve().parents[1]
ROOT = PROJ.parents[1]
REVIEWS = ROOT / "reviews" / "evidence" / "final_results_20261207"
OUT = PROJ / "reports" / "ppt_full"
OUT.mkdir(parents=True, exist_ok=True)
PPT = OUT / "项目2_后训练实验_完整版_20261208.pptx"
MD = OUT / "项目2_后训练实验_完整版_20261208.md"

INK = RGBColor(0x0F, 0x17, 0x2A)
INK2 = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x67, 0x70, 0x85)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
TEAL_L = RGBColor(0xE8, 0xF4, 0xF2)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
AMBER = RGBColor(0xB4, 0x53, 0x09)
RED = RGBColor(0xB9, 0x1C, 0x1C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PANEL = RGBColor(0xF5, 0xF7, 0xFB)
PANEL2 = RGBColor(0xEF, 0xF3, 0xF9)
LINE = RGBColor(0xD8, 0xDE, 0xE9)
FONT = "Microsoft YaHei"
TOTAL = 18


# ---------------------------------------------------------------------------
# read local results JSON (chart data, not screenshots)
# ---------------------------------------------------------------------------
def pct(x: float) -> float:
    return round(x * 100, 2)


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


AGG = load_json(REVIEWS / "E_primary" / "aggregate_v23.json")
DAPO_SFT = load_json(REVIEWS / "E_primary" / "primary_dapo_vs_sft_s42.json")
GRPO_SFT = load_json(REVIEWS / "E_primary" / "primary_grpo_vs_sft_s42.json")
DAPO_GRPO_2SEED = load_json(REVIEWS / "E_primary" / "primary_dapo_vs_grpo_2seed.json")
HOLDOUT = {
    "SFT": load_json(REVIEWS / "band_holdout_sft.json"),
    "GRPO42": load_json(REVIEWS / "band_holdout_grpo42.json"),
    "GRPO43": load_json(REVIEWS / "band_holdout_grpo43.json"),
    "DAPO42": load_json(REVIEWS / "band_holdout_dapo42_safe.json"),
    "DAPO43": load_json(REVIEWS / "band_holdout_dapo43_safe.json"),
}

E_ORDER = [("SFT", "sft"), ("BC", "bc"), ("DPO", "dpo"), ("GRPO", "grpo"),
           ("KL0", "grpo_kl0"), ("DS", "grpo_ds_control"), ("DAPO", "dapo")]
E_MACRO = {label: pct(AGG["pass@1"][key]["mean"]) for label, key in E_ORDER}
HOLDOUT_MEAN = {
    "SFT": pct(HOLDOUT["SFT"]["pass@1"]),
    "GRPO": round((HOLDOUT["GRPO42"]["pass@1"] + HOLDOUT["GRPO43"]["pass@1"]) / 2 * 100, 2),
    "DAPO": round((HOLDOUT["DAPO42"]["pass@1"] + HOLDOUT["DAPO43"]["pass@1"]) / 2 * 100, 2),
}
HOLDOUT_DELTA = {
    "GRPO": round(HOLDOUT_MEAN["GRPO"] - HOLDOUT_MEAN["SFT"], 2),
    "DAPO": round(HOLDOUT_MEAN["DAPO"] - HOLDOUT_MEAN["SFT"], 2),
}
E_DELTA = {
    "GRPO": pct(GRPO_SFT["pooled_mean_diff_b_minus_a"]),
    "DAPO": pct(DAPO_SFT["pooled_mean_diff_b_minus_a"]),
}
DAPO_GRPO_DELTA = pct(DAPO_GRPO_2SEED["mean"])

# expected values used by self-check / FACT_LEDGER
E_EXPECTED = {"SFT": 39.65, "BC": 39.69, "DPO": 40.26, "GRPO": 40.62,
              "KL0": 40.63, "DS": 40.69, "DAPO": 40.84}
TRANSFER_EXPECTED = {
    "GRPO": {"heldout": 3.18, "E": 1.01},
    "DAPO": {"heldout": 5.63, "E": 1.28},
}


# ---------------------------------------------------------------------------
# primitives
# ---------------------------------------------------------------------------
def txt(slide, x, y, w, h, text, size=15, bold=False, color=INK2,
        anchor=MSO_ANCHOR.TOP, name=None, spacing=1.15):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    p.line_spacing = spacing
    r = p.add_run()
    r.text = str(text)
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return box


def rect(slide, x, y, w, h, fill, line=None, radius=0.06):
    from pptx.enum.shapes import MSO_SHAPE
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(0.8)
    sh.adjustments[0] = radius
    return sh


def rule(slide, x, y, w, color=LINE, h=0.015):
    from pptx.enum.shapes import MSO_SHAPE
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    return sh


def add_slide(prs, kicker, title, lede, notes, title_size=30):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    txt(s, 0.62, 0.52, 8.0, 0.20, f"■  {kicker}", 10, True, TEAL, name="Kicker")
    txt(s, 0.62, 0.78, 12.08, 0.64, title, title_size, True, INK, name="Title")
    if lede:
        txt(s, 0.62, 1.48, 12.08, 0.40, lede, 14.5, False, TEAL, name="Lede")
    rule(s, 0.62, 1.91, 12.08, LINE)
    s.notes_slide.notes_text_frame.text = notes
    return s


def bullets(slide, x, y, w, items, size=15, gap=0.39, color=INK2):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(max(0.4, gap * len(items[:5]))))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
    for i, item in enumerate(items[:5]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.22
        r = p.add_run()
        r.text = "•  " + item
        r.font.name = FONT
        r.font.size = Pt(size)
        r.font.color.rgb = color


def add_table(slide, x, y, widths, heights, rows, font=11, header_font=11):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y),
                                   Inches(sum(widths)), Inches(sum(heights)))
    tbl = shape.table
    for i, w in enumerate(widths):
        tbl.columns[i].width = Inches(w)
    for i, h in enumerate(heights):
        tbl.rows[i].height = Inches(h)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(val)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            for p in cell.text_frame.paragraphs:
                p.line_spacing = 1.05
                for run in p.runs:
                    run.font.name = FONT
                    run.font.size = Pt(header_font if r == 0 else font)
                    run.font.bold = r == 0 or c == 0
                    run.font.color.rgb = WHITE if r == 0 else INK2
            if r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = INK
            elif r % 2 == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = PANEL
    return shape


def card(slide, x, y, w, h, title, body, accent=TEAL, body_size=14, title_size=15):
    rect(slide, x, y, w, h, PANEL)
    rect(slide, x, y, 0.07, h, accent)
    txt(slide, x + 0.18, y + 0.12, w - 0.28, 0.26, title, title_size, True, accent)
    txt(slide, x + 0.18, y + 0.44, w - 0.30, h - 0.50, body, body_size, False, INK2)


def add_chart(slide, kind, x, y, w, h, categories, series, title="",
              y_min=None, y_max=None, major=None, legend=False, labels=True):
    data = CategoryChartData()
    data.categories = categories
    for name, vals in series:
        data.add_series(name, vals)
    gf = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), data)
    chart = gf.chart
    chart.font.name = FONT
    chart.font.size = Pt(8)
    chart.has_title = bool(title)
    if title:
        chart.chart_title.text_frame.text = title
        for p in chart.chart_title.text_frame.paragraphs:
            for r in p.runs:
                r.font.name = FONT
                r.font.size = Pt(9.5)
                r.font.bold = True
                r.font.color.rgb = INK
    chart.has_legend = legend
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(8)
    plot = chart.plots[0]
    plot.gap_width = 55
    plot.has_data_labels = labels
    if labels:
        plot.data_labels.font.size = Pt(8)
        plot.data_labels.number_format = "0.00"
        plot.data_labels.number_format_is_linked = False
    if y_min is not None:
        chart.value_axis.minimum_scale = y_min
    if y_max is not None:
        chart.value_axis.maximum_scale = y_max
    if major is not None:
        chart.value_axis.major_unit = major
    chart.value_axis.has_major_gridlines = False
    chart.value_axis.tick_labels.font.size = Pt(8)
    chart.category_axis.tick_labels.font.size = Pt(8)
    return chart


def footer(slide, page):
    txt(slide, 0.62, 6.82, 8.8, 0.18,
        "项目 2 后训练实验 · 完整故事版 · 2026-12-08 · 数字口径 FINAL_RESULTS_SUMMARY_20261207",
        8.5, False, MUTED)
    txt(slide, 11.95, 6.82, 0.75, 0.18, f"{page:02d} / {TOTAL}", 8.5, False, MUTED)


# ---------------------------------------------------------------------------
# pages
# ---------------------------------------------------------------------------
def page_cover(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    from pptx.enum.shapes import MSO_SHAPE
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid(); bg.fill.fore_color.rgb = INK; bg.line.fill.background()
    txt(s, 0.82, 0.70, 8.0, 0.26, "POST-TRAINING / PROJECT 2 · COMPLETE STORY", 10, True, RGBColor(0x5E, 0xEA, 0xD4))
    txt(s, 0.82, 1.25, 11.5, 1.18, "项目 2 后训练实验\n完整故事版", 36, True, WHITE, name="Title")
    txt(s, 0.82, 2.82, 10.8, 0.50,
        "SFT 选型 · DPO / PPO / GRPO / DAPO · gate · E once · 一次 no-go 决策", 14, False,
        RGBColor(0xCB, 0xD5, 0xE1))
    rule(s, 0.82, 3.58, 7.2, TEAL, 0.06)
    txt(s, 0.82, 3.88, 11.4, 0.86,
        "我用 100 GPU·h 回答三个可证伪问题：DAPO 值不值得上线，SFT 起点选谁，RL 能否改善 K12 风险—覆盖。",
        17, True, RGBColor(0x5E, 0xEA, 0xD4))
    stats = [("7", "arms"), ("2", "seed（关键 RL）"), ("2,519", "E 题量"), ("100", "GPU·h 上限")]
    for i, (v, k) in enumerate(stats):
        x = 0.82 + i * 2.85
        txt(s, x, 5.62, 2.2, 0.55, v, 27, True, WHITE)
        txt(s, x, 6.16, 2.35, 0.26, k, 14, False, RGBColor(0x94, 0xA3, 0xB8))
    txt(s, 0.82, 6.70, 8.0, 0.22, "2026-12-08 · 完整版 · 15–18 分钟", 14, False, RGBColor(0x94, 0xA3, 0xB8))
    s.notes_slide.notes_text_frame.text = (
        "我先用一句话定调：这不是一个涨点项目，而是一次可复现的选型与决策。"
        "今天我会把问题、数据、统计、工程和 no-go 结论串成一条线。"
    )


def page_tldr(prs):
    s = add_slide(prs, "00 / 一页结论", "E 上不显著，分布内有信号，决策是不上线",
                  "三个判断都来自同一套预注册口径；负结果也是结果。",
                  "我先给结论：E 上没有可检测优势，训练分布内确有描述性提升，但边界证据不支持上线；"
                  "所以决策是保留基线、不部署 DAPO。")
    cards = [
        ("E 上：不显著", "DAPO 40.84 / GRPO 40.62\nΔ=GRPO−DAPO −0.22pp\nCI 跨 0", RED),
        ("分布内：有信号", "DAPO 24.26 / SFT 18.63\n+5.63pp，描述性\n无 CI", TEAL),
        ("边界：不支持上线", "pass@8 59.2 / 60.0\nDAPO wrong-accept 8.5\n1.7B 只方向性", AMBER),
    ]
    for i, (t, b, c) in enumerate(cards):
        card(s, 0.62 + i * 4.12, 2.05, 3.88, 2.35, t, b, c, 14.5, 16)
    rect(s, 0.62, 4.72, 12.08, 1.18, INK)
    txt(s, 0.86, 4.88, 2.2, 0.30, "决策", 14, True, RGBColor(0x5E, 0xEA, 0xD4))
    txt(s, 0.86, 5.18, 11.4, 0.48,
        "DAPO 不进入部署候选；保留 SFT / GRPO 基线；不基于本轮结果替换线上模型。",
        17, True, WHITE)
    txt(s, 0.62, 6.22, 12.0, 0.30,
        "一句话：分布内适配不等于 E 提升；没有可检测的通用收益，就不上线。",
        14, False, MUTED)


def page_background(prs):
    s = add_slide(prs, "01 / 背景与目标", "目标是用 100 GPU·h 做选型，而不是刷榜",
                  "项目对象是 Qwen3-0.6B/1.7B 数学推理；交付物是决策，不是新模型。",
                  "我先把目标说清楚：这不是追求榜单，而是在有限预算内判断 DAPO 是否值得替代现有基线。"
                  "所以每个实验都必须能回到一个决策。")
    bullets(s, 0.72, 2.15, 7.0, [
        "对象：Qwen3-0.6B / 1.7B 数学后训练",
        "比较：SFT、BC、DPO、PPO、GRPO、DAPO",
        "预算：7 arms / 2 seed / 100h",
        "规模：E = 2,519 题，四 benchmark",
        "交付：选型结论 + 证据链 + no-go 决策",
    ], 16, 0.52)
    card(s, 8.10, 2.30, 4.55, 1.52, "不追榜单", "不做新方法、不排名、不宣称规模有效。", RED, 14, 15)
    card(s, 8.10, 4.02, 4.55, 1.52, "是决策", "DAPO 是否上线？SFT 起点选谁？K12 能否改善？", TEAL, 14, 15)
    txt(s, 0.72, 6.22, 12.0, 0.30,
        "项目定位：工程选型 + 证据链 + 失败分析；负结果如实写。", 14, True, AMBER)


def page_rq(prs):
    s = add_slide(prs, "02 / 预注册判定", "三个问题在开跑前就写死了判据",
                  "RQ1 选型、RQ2 技术 primary、RQ3 业务 primary；阈值不随结果改。",
                  "这页是整场汇报的骨架：三个问题分别对应选型、技术主比较、业务主比较。"
                  "判据和阈值都在开跑前冻结，结果不合格就写未观察到。")
    rows = [
        ("RQ1", "SFT 起点选 A2 还是 A3？", "C dev 300 + P5 四 benchmark 复核；2 seed 范围判读", "39.32 vs 39.06，差 0.26pp；未观察到稳定差异"),
        ("RQ2", "DAPO 是否优于 GRPO？", "|Δ| ≥ MDE 1.5pp 且 95% CI 不含 0", "Δ=−0.22pp，CI 跨 0；未观察到显著差异"),
        ("RQ3", "RL + abstention 能否改善 K12？", "coverage Δ ≥ 2.0pp；wrong-accept ≤ 5%", "DAPO 52.0 / SFT 50.0；wrong 8.5 > 5；不成立"),
    ]
    add_table(s, 0.62, 2.02, [0.95, 3.10, 4.20, 3.80], [0.38, 0.95, 0.95, 0.95],
              [("RQ", "可证伪问题", "预注册判据 / 阈值", "结果")] + rows, font=11, header_font=11)
    txt(s, 0.62, 5.70, 12.0, 0.60,
        "RQ1 没有正式 MDE，只做 2 seed 描述性判读；RQ2/RQ3 的阈值来自预注册，不是事后选择。",
        14, False, MUTED)


def page_method(prs):
    s = add_slide(prs, "03 / 方法总览", "SFT 选型 → 四方法 → gate → E once → 补充实验",
                  "一条链上每个环节都有明确输入、输出和停止条件。",
                  "我把方法链压成五个环节：先选 SFT 起点，再跑四种 RL 方法，gate 只验证链路，"
                  "E 只在最后评一次，补充实验只作 secondary。")
    stages = [
        ("01  SFT 选型", "SFT-A 10,900\nA2 vs A3\nC dev 选型", BLUE),
        ("02  四方法", "DPO 503 pairs\nPPO/GRPO/DAPO\nRL-BBAND 481", TEAL),
        ("03  gate", "RL-D1 150\n只验证能否学习\n不判方法优劣", AMBER),
        ("04  E once", "EVAL-E 2,519\n4 benchmark\n只评一次", RED),
        ("05  补充", "held-out 204\npass@k / abstention\n1.7B 方向性", MUTED),
    ]
    for i, (t, b, c) in enumerate(stages):
        x = 0.62 + i * 2.48
        rect(s, x, 2.25, 2.18, 2.35, PANEL)
        rect(s, x, 2.25, 2.18, 0.07, c)
        txt(s, x + 0.16, 2.44, 1.85, 0.30, t, 14, True, c)
        txt(s, x + 0.16, 2.82, 1.85, 1.55, b, 14, False, INK2)
        if i < 4:
            txt(s, x + 2.20, 3.10, 0.22, 0.30, "→", 15, True, MUTED)
    txt(s, 0.62, 5.05, 12.0, 0.70,
        "E 不参与前四步；gate 失败不启动 full；补充实验不改变 primary。",
        14.5, True, AMBER)
    txt(s, 0.62, 5.85, 12.0, 0.60,
        "所有 arm 共用同一 SFT 起点 A2；DPO 离线，PPO/GRPO/DAPO 在线。",
        14, False, MUTED)


def page_data(prs):
    s = add_slide(prs, "04 / 数据设计", "SFT-A 训 SFT，RL-BBAND 训 RL，EVAL-E 只评一次",
                  "角色固定、题级互斥；dev 只做选择，test 不参与训练/选型/阈值。",
                  "数据设计是这套结论可信的前提：训练、开发、测试三类角色完全分开。"
                  "我特别强调 E 只评一次，dev 只做选择和早停。")
    rows = [
        ("D-SFT-TRAIN-A", "10,900", "OT3 math", "SFT 主训练"),
        ("D-RL-TRAIN-B", "5,000", "DeepMath", "RL prompt 候选池"),
        ("D-RL-TRAIN-BBAND", "481", "B 过滤，A2 pass 0.2–0.8", "RL 训练分布"),
        ("D-RL-PAIRS-BBAND", "503", "BBAND 偏好对", "DPO 离线数据"),
        ("D-SFT-DEV-C", "300", "DeepMath held-out", "SFT 选型 dev"),
        ("D-RL-DEV-D1", "150", "D 的子集", "RL gate / 早停"),
        ("D-EVAL-TEST-E", "2,519", "4 benchmark", "最终 test，只评一次"),
    ]
    add_table(s, 0.62, 1.98, [3.25, 1.10, 3.55, 3.95], [0.36] + [0.46] * 7,
              [("Canonical 数据", "行数", "来源 / 构造", "本轮用途")] + rows, font=11, header_font=11)
    txt(s, 0.62, 5.75, 12.0, 0.48,
        "题级互斥；E 不进入训练/选型/阈值；K12 ⊂ A6，E_business ⊂ E_GSM8K。",
        14, True, AMBER)
    txt(s, 0.62, 6.18, 12.0, 0.36,
        "补充：held-out 204 来自 B\\BBAND，只做诊断；旧 DPO 2,655 对已弃用。",
        14, False, MUTED)


def page_sft(prs):
    s = add_slide(prs, "05 / SFT 选型", "A2 与 A3 只差 0.26pp：只能说未观察到稳定差异",
                  "选 A2 不是因为它显著更好，而是打平下更稳、更快。",
                  "SFT 选型不是全篇重点，但必须讲清楚：A2/A3 在 P5 上几乎打平，"
                  "我没有把 0.26pp 包装成显著优势，选 A2 是稳定性和评测速度的取舍。")
    rows = [
        ("A2 LoRA r64", "61.18", "32.10", "57.50", "6.50", "39.32"),
        ("A3 DoRA r16", "60.58", "32.60", "55.30", "7.75", "39.06"),
    ]
    add_table(s, 0.62, 1.98, [2.00, 1.35, 1.55, 1.65, 1.75, 1.25],
              [0.36, 0.40, 0.40],
              [("配置", "GSM8K", "MATH-500", "GSM-Sym", "LiveMath", "macro")] + rows,
              font=11, header_font=11)
    bullets(s, 0.72, 3.55, 7.1, [
        "P5 复核：A2 39.32 / A3 39.06",
        "差 0.26pp，小于 2 seed 可分辨范围",
        "A2：GSM-Sym +2.2 / GSM8K +0.6",
        "A3：MATH+0.5；LiveMath+1.25",
        "C dev 仅 300 题，不能单独决策",
    ], 14.5, 0.45)
    card(s, 8.15, 3.50, 4.45, 1.55, "选择依据", "稳定 + 评测更快；不写显著更优。", TEAL, 14, 15)
    txt(s, 0.72, 6.18, 12.0, 0.32,
        "C dev 的 pass@1 只有 7–13%、format 47–69%；A1 在 C 上反而最高。",
        14, False, MUTED)


def page_rl_design(prs):
    s = add_slide(prs, "06 / RL 方法设计", "四方法共用一份 RL prompt，但 recipe 不同",
                  "DPO 离线；PPO/GRPO/DAPO 在线；PPO G=4，GRPO/DAPO G=8。",
                  "方法设计的关键不是堆名字，而是把数据、采样和 recipe 差异说清楚。"
                  "DPO 是离线偏好，三个在线方法共用 RL-BBAND；PPO 的 invalid 只是链路问题。")
    rows = [
        ("SFT", "SFT-A 10,900", "—", "A2 LoRA r64", "起点"),
        ("BC", "DPO-BBAND chosen", "—", "复用旧 P3", "对照"),
        ("DPO", "DPO-BBAND 503", "离线", "β/replay 配方", "40.26"),
        ("PPO", "RL-BBAND 481", "G=4", "KL=0.02", "invalid"),
        ("GRPO", "RL-BBAND 481", "G=8", "KL=0.02", "40.62"),
        ("DAPO", "RL-BBAND 481", "G=8", "KL=0 + 四机制", "40.84"),
    ]
    add_table(s, 0.62, 1.98, [1.20, 3.15, 1.65, 3.60, 1.85],
              [0.36] + [0.43] * 6,
              [("方法", "训练数据", "采样/预算", "recipe", "E macro")] + rows,
              font=11, header_font=11)
    txt(s, 0.62, 5.45, 12.0, 0.55,
        "DAPO 四机制：dynamic sampling、clip-higher、token-level loss、overlong shaping；KL=0。",
        14, True, TEAL)
    txt(s, 0.62, 6.02, 12.0, 0.35,
        "主比较含 recipe 差异，所以只写方法级结论，不写“纯算法差异”。",
        14, False, MUTED)


def page_stats(prs):
    s = add_slide(prs, "07 / 统计方法", "先定什么叫显著：MDE 1.5pp + paired bootstrap 10k",
                  "不把“看起来更高”写成“显著”；CI 和 MDE 同时约束。",
                  "统计规则是这套实验的裁判：四 benchmark 等权 macro，题级配对 bootstrap 一万次，"
                  "MDE 一点五 pp；CI 跨零或效应小于 MDE，就只写未观察到显著差异。")
    bullets(s, 0.72, 2.15, 8.4, [
        "目标：四 benchmark 等权 macro",
        "题级 paired bootstrap 10,000 次",
        "MDE：1.5pp；coverage 2.0pp",
        "CI 跨 0 或 |Δ|<MDE → 未观察到",
        "2 seed 只报 mean/min/max，不做强断言",
    ], 16, 0.60)
    card(s, 8.55, 2.20, 4.0, 1.55, "方向写法", "Δ = GRPO − DAPO\n负值表示 DAPO 更高", AMBER, 14, 15)
    card(s, 8.55, 3.95, 4.0, 1.55, "判定", "门槛不通过\n就不写“优于/提升”", RED, 14, 15)
    txt(s, 0.72, 6.10, 12.0, 0.32,
        "primary 不做多重比较校正；secondary 只标 exploratory，不据此改主结论。",
        14, False, MUTED)


def page_e(prs):
    s = add_slide(prs, "08 / 主结果", "E 上 DAPO 高 0.22pp，但 CI 跨 0，不能叫优于",
                  "七臂 E macro + 两两比较；主比较方向 Δ=GRPO−DAPO。",
                  "这是全篇最核心的结果页：七臂 macro 都在三十九点六到四十点八之间，"
                  "DAPO 点估计最高，但主比较差值只有负零点二二 pp，CI 跨零，不能写显著。")
    rows = [(label, f"{E_MACRO[label]:.2f}") for label, _ in E_ORDER]
    add_table(s, 0.62, 1.98, [1.25, 1.15], [0.34] + [0.38] * 7,
              [("Arm", "E macro")] + rows, font=11, header_font=11)
    add_chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 3.15, 1.93, 4.10, 3.05,
              [label for label, _ in E_ORDER],
              [("E macro pass@1 (%)", [E_MACRO[label] for label, _ in E_ORDER])],
              title="E macro（%）· 轴起点 38", y_min=38, y_max=41.5, major=1)
    pair_rows = [
        ("GRPO − DAPO", "−0.22pp", "两 seed 跨 0", "不显著"),
        ("DAPO − SFT", "+1.28pp", "[−0.32, +2.88]", "不显著"),
        ("GRPO − SFT", "+1.01pp", "[−0.60, +2.65]", "不显著"),
    ]
    add_table(s, 7.45, 1.98, [1.55, 1.05, 1.55, 1.05], [0.34] + [0.38] * 3,
              [("对比", "Δ", "95% CI", "判定")] + pair_rows, font=11, header_font=11)
    txt(s, 7.45, 3.50, 5.2, 1.30,
        "主比较：Δ=GRPO−DAPO=−0.22pp\nDAPO 点估计高 0.22pp\nMDE=1.5pp；CI 跨 0",
        14, False, INK2)
    txt(s, 0.62, 5.30, 12.0, 0.42,
        "DAPO vs SFT +1.28pp、GRPO vs SFT +1.01pp，均未达 MDE。",
        14, False, MUTED)


def page_attribution(prs):
    s = add_slide(prs, "09 / 归因", "bounded null：只能排除大于 1.5pp 的稳定提升",
                  "不是“RL 无效”，而是当前设计的分辨率不够。",
                  "归因这页要克制：直接原因是效应小，不是方法一定无效；"
                  "预算、迁移、容量、机制、recipe 五个解释并列，当前实验不能把它们拆开。")
    rows = [
        ("bounded null", "能排除 >1.5pp 的稳定提升；不能排除小效应"),
        ("直接原因", "0.22pp 约等于 MDE 的 1/7；CI 跨 0"),
        ("预算", "训练预算有限，只够分布内适配"),
        ("迁移", "训练分布内提升，未迁移到 E"),
        ("容量", "0.6B headroom 未隔离；1.7B 仅方向性"),
        ("机制", "DAPO LOO 未观察到稳定贡献"),
        ("recipe", "KL=0 + 四机制 vs KL=0.02，不是纯算法"),
    ]
    add_table(s, 0.62, 1.98, [2.15, 9.9], [0.36] + [0.46] * 7,
              [("解释", "当前证据")] + rows, font=11, header_font=11)
    txt(s, 0.62, 5.78, 12.0, 0.50,
        "五个解释非互斥，不能分离；因此只写“未观察到”，不写单一原因。",
        14, True, AMBER)
    txt(s, 0.62, 6.20, 12.0, 0.30,
        "注：LOO 采用 FINAL_RESULTS_SUMMARY §5b 修正口径，旧 QA 的“MATH 异常大”不采用。",
        14, False, MUTED)


def page_transfer(prs):
    s = add_slide(prs, "10 / 迁移", "分布内 +5.63pp，到 E 只剩 +1.28pp",
                  "同一组对照：held-out 有描述性信号，E 上没有可检测迁移。",
                  "迁移分析把现象说透：B_band held-out 上 DAPO 比 SFT 高五点六三 pp，"
                  "但到 E 只剩一点二八 pp；分布内适配没有变成通用推理收益。")
    add_chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.62, 1.95, 6.1, 4.05,
              ["GRPO − SFT", "DAPO − SFT"],
              [("B_band held-out", [HOLDOUT_DELTA["GRPO"], HOLDOUT_DELTA["DAPO"]]),
               ("E 四 benchmark", [E_DELTA["GRPO"], E_DELTA["DAPO"]])],
              title="相对 SFT 的增量（pp）", y_min=0, y_max=6.5, major=1, legend=True)
    rows = [
        ("GRPO − SFT", "+3.18", "+1.01"),
        ("DAPO − SFT", "+5.63", "+1.28"),
        ("DAPO − GRPO", "+2.45", "+0.22"),
    ]
    add_table(s, 6.95, 1.98, [2.20, 1.65, 1.55], [0.34, 0.40, 0.40, 0.40],
              [("对比", "held-out 204", "E")] + rows, font=11, header_font=11)
    bullets(s, 6.95, 3.65, 5.6, [
        "held-out 是 B_band 同分布，不是 E",
        "final-answer reward 只奖励答案",
        "250 步只够分布内适配",
    ], 14, 0.48)
    txt(s, 6.95, 5.55, 5.6, 0.55,
        "E 上 DAPO−GRPO 仅 +0.22pp；CI 跨 0。",
        14, True, AMBER)
    txt(s, 0.62, 6.22, 12.0, 0.30,
        "解释非互斥：难度带、题型/长度、reward 形态、预算、容量都可能贡献。",
        14, False, MUTED)


def page_boundary(prs):
    s = add_slide(prs, "11 / 边界证据", "pass@k、abstention、1.7B 都不支持上线",
                  "三块都是 secondary：样本/范围/预算都有限，不能当主结论。",
                  "边界证据不是装饰：采样覆盖没有优势，风险—覆盖更差，1.7B 只有方向性。"
                  "这三块都不能把 no-go 翻成 go。")
    # pass@k
    rows = [("SFT", "28.25", "49.50", "58.00"),
            ("GRPO", "30.30", "50.95", "60.00"),
            ("DAPO", "29.53", "50.55", "59.20")]
    txt(s, 0.72, 1.96, 3.8, 0.24, "pass@k · E_math500 前 250", 14, True, TEAL)
    add_table(s, 0.62, 2.30, [1.0, 0.95, 0.95, 0.95], [0.32, 0.34, 0.34, 0.34],
              [("Arm", "p@1", "p@4", "p@8")] + rows, font=11, header_font=11)
    # abstention
    rows = [("SFT", "50.0", "6.4"), ("GRPO", "55.4", "6.5"), ("DAPO", "52.0", "8.5")]
    txt(s, 4.55, 1.96, 4.0, 0.24, "abstention · E_business 500", 14, True, TEAL)
    add_table(s, 4.45, 2.30, [1.05, 1.40, 1.55], [0.32, 0.34, 0.34, 0.34],
              [("Arm", "coverage", "wrong-accept")] + rows, font=11, header_font=11)
    # 1.7B
    rows = [("SFT", "49.8"), ("GRPO", "51.0"), ("DAPO", "52.4")]
    txt(s, 8.75, 1.96, 3.5, 0.24, "1.7B · E_math500 500", 14, True, TEAL)
    add_table(s, 8.70, 2.30, [1.15, 1.35], [0.32, 0.34, 0.34, 0.34],
              [("Arm", "pass@1")] + rows, font=11, header_font=11)
    txt(s, 0.72, 3.95, 12.0, 0.42,
        "pass@8：DAPO 59.2 < GRPO 60.0；DAPO wrong-accept 8.5 最差。",
        14, True, AMBER)
    txt(s, 0.72, 4.52, 12.0, 0.75,
        "为什么只是 secondary：pass@k 仅 250 条；abstention 是 K12 业务代理，E_business⊂E_GSM8K；"
        "1.7B 只有 100 步 / 单 seed / E_math500 only。",
        14, False, MUTED)
    card(s, 0.72, 5.55, 5.75, 0.85, "pass@k", "无稳定采样优势；不是完整 500。", RED, 14, 14)
    card(s, 6.75, 5.55, 5.95, 0.85, "1.7B", "方向性 +1.4pp；不能证明容量。", AMBER, 14, 14)


def page_engineering(prs):
    s = add_slide(prs, "12 / 工程可信度", "评测链路修好，PPO 被隔离为 invalid",
                  "先修评测基础设施，再谈模型效果；失败实验不混入方法结论。",
                  "工程可信度是我最想讲的部分之一：held-out 卡在 96 条不是模型慢，"
                  "是 sympy 没有硬超时；子进程隔离后 204 条才跑完。PPO 则整体标记 invalid。")
    steps = [
        ("现象", "96/204 后无输出\nGPU 0%、CPU 0%", RED),
        ("根因", "病态 LaTeX 触发\nsympy/math_verify 无硬超时", AMBER),
        ("修复", "verify_one.py\n子进程 hard timeout", TEAL),
        ("结果", "204/204 跑完\nDAPO s42 1 timeout 计错", BLUE),
    ]
    for i, (t, b, c) in enumerate(steps):
        x = 0.62 + i * 3.12
        card(s, x, 2.10, 2.85, 2.15, t, b, c, 14, 14)
    rect(s, 0.62, 4.62, 12.08, 1.15, PANEL2)
    txt(s, 0.82, 4.76, 2.4, 0.28, "PPO 处理", 14, True, RED)
    txt(s, 0.82, 5.08, 11.6, 0.56,
        "s42 EOS=0/trunc=1，早停后继续到 500；s43 step 312 后挂死；整体标记 invalid，不进方法结论。",
        14, False, INK2)
    txt(s, 0.62, 6.02, 12.0, 0.30,
        "修复的是评测基础设施，不是模型效果；不能写成“提升模型”。",
        14, True, AMBER)


def page_decision(prs):
    s = add_slide(prs, "13 / 决策", "NO-GO：三条理由足够，不需要再挑结果",
                  "E 不显著、held-out 不迁移、边界不支持；保留基线，不替换线上模型。",
                  "决策页要干净：三条理由分别对应主结果、迁移和边界，任何一条都不足以支持上线。"
                  "所以不上线 DAPO，保留 SFT/GRPO，并把预算留给下一步。")
    reasons = [
        ("E 不显著", "Δ=−0.22pp\nCI 跨 0", RED),
        ("held-out 不迁移", "+5.63 → +1.28\n到 E 只剩方向性", AMBER),
        ("边界不支持", "pass@8 / wrong-accept\n1.7B 仅方向性", MUTED),
    ]
    for i, (t, b, c) in enumerate(reasons):
        card(s, 0.62 + i * 3.0, 2.05, 2.78, 1.65, t, b, c, 14, 14)
    rect(s, 0.62, 3.95, 9.05, 0.98, INK)
    txt(s, 0.82, 4.08, 1.5, 0.26, "决策", 14, True, RGBColor(0x5E, 0xEA, 0xD4))
    txt(s, 0.82, 4.40, 8.6, 0.34, "DAPO 不上线；保留 SFT/GRPO；不替换线上模型。", 16, True, WHITE)
    rows = [
        ("full（不含 gate）", "61–79"),
        ("含 gate", "65–85"),
        ("硬上限", "100"),
        ("下一步 1.7B", "30–50"),
    ]
    add_table(s, 9.85, 3.78, [1.65, 1.15], [0.30, 0.30, 0.30, 0.30, 0.30],
              [("预算口径", "GPU·h")] + rows, font=11, header_font=11)
    txt(s, 0.62, 5.35, 12.0, 0.40,
        "成本口径来自 BUDGET_FREEZE；下一步 1.7B 250 步 ×2 seed 约 30–50 GPU·h。",
        14, False, MUTED)
    txt(s, 0.62, 5.92, 12.0, 0.30,
        "拒绝：直接上 7B / 用 held-out 替代 E / 用 gate +2pp 写 full。",
        14, True, AMBER)


def page_cannot(prs):
    s = add_slide(prs, "14 / 不可写清单", "边界比结论更重要：这五句话不能写",
                  "负结果项目最怕把“没测到”写成“没有”；这五句会越过证据边界。",
                  "这一页是自我约束：不能把不显著写成显著，不能把 null 写成无效，"
                  "不能把单点证据写成唯一原因，也不能把 held-out 写成 E。")
    items = [
        ("✕  DAPO 显著优于 GRPO", "CI 跨 0，|Δ|<MDE", RED),
        ("✕  RL 无效", "只能写未迁移到 E", RED),
        ("✕  容量是唯一原因", "1.7B 100 步 / 单 seed", RED),
        ("✕  held-out 提升 = E 提升", "204 条同分布，不是 E", RED),
        ("✕  0.6B DAPO E_math500 = 57.6%", "正确值 34.8%", RED),
    ]
    for i, (t, b, c) in enumerate(items):
        y = 1.98 + i * 0.88
        rect(s, 0.62, y, 12.08, 0.74, RGBColor(0xFE, 0xF2, 0xF2))
        txt(s, 0.82, y + 0.08, 7.0, 0.28, t, 15, True, c)
        txt(s, 8.05, y + 0.08, 4.45, 0.50, b, 14, False, INK2)
    txt(s, 0.62, 6.48, 12.0, 0.28,
        "这些不是措辞洁癖，是证据边界；报告和汇报都必须保持一致。",
        14, False, MUTED)


def page_next(prs):
    s = add_slide(prs, "15 / 如果继续", "先分布匹配，再 1.7B，最后才谈 7B",
                  "按成本排序；没有稳定正向，就不加参数量。",
                  "如果业务仍要求继续，我只会按成本排序：先换真实业务分布，"
                  "再做 1.7B 250 步两 seed full E，只有稳定正向才考虑 7B。")
    items = [
        ("01  分布匹配", "用真实业务分布评估\n不再用 E / B_band 代理", TEAL),
        ("02  1.7B 验证", "250 步 × 2 seed × full E\n约 30–50 GPU·h", BLUE),
        ("03  7B", "只在 1.7B 稳定正向后再谈\n不做直接碰运气", AMBER),
    ]
    for i, (t, b, c) in enumerate(items):
        x = 0.62 + i * 4.12
        card(s, x, 2.10, 3.85, 2.15, t, b, c, 14, 15)
    txt(s, 0.62, 4.75, 12.0, 0.58,
        "不接受：直接上 7B、用 held-out 替代 E、用 gate +2pp 写 full。",
        15, True, RED)
    txt(s, 0.62, 5.55, 12.0, 0.45,
        "优先级理由：分布不匹配时，加参数只会放大错误；先修数据/评测，再谈规模。",
        14, False, MUTED)


def page_close(prs):
    s = add_slide(prs, "16 / 收尾", "交付的不是涨点模型，而是一次可复现的 no-go 决策",
                  "一次决策、一套评测包、一个可解释的负结果归因。",
                  "最后收束：这个项目没有给出涨点模型，但给出了三样可复用的东西："
                  "一次 no-go 决策、一套可复现评测包、一个可解释的负结果归因。")
    cards = [
        ("01  一次决策", "DAPO 不上线\n保留 SFT / GRPO 基线", RED),
        ("02  一套评测包", "E once / held-out / pass@k\n数据与结果 JSON 可复现", TEAL),
        ("03  一个归因", "分布内适配 ≠ E 提升\n五个竞争解释不能分离", AMBER),
    ]
    for i, (t, b, c) in enumerate(cards):
        card(s, 0.62 + i * 4.12, 2.05, 3.85, 2.05, t, b, c, 14, 15)
    rect(s, 0.62, 4.55, 12.08, 0.98, INK)
    txt(s, 0.86, 4.68, 2.0, 0.26, "证明了什么", 14, True, RGBColor(0x5E, 0xEA, 0xD4))
    txt(s, 0.86, 5.00, 11.3, 0.38,
        "能设计可证伪实验、能按预注册判 null、能把工程失败隔离、能把负结果转成决策。",
        14.5, True, WHITE)
    txt(s, 0.62, 5.85, 12.0, 0.32,
        "7 arms · 2 seed（关键 RL）· E 2,519 · 100 GPU·h 上限", 14, False, MUTED)
    txt(s, 0.62, 6.28, 12.0, 0.30,
        "项目 2 · 2026-12-08 · 谢谢", 14, False, MUTED)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    page_cover(prs)
    page_tldr(prs)
    page_background(prs)
    page_rq(prs)
    page_method(prs)
    page_data(prs)
    page_sft(prs)
    page_rl_design(prs)
    page_stats(prs)
    page_e(prs)
    page_attribution(prs)
    page_transfer(prs)
    page_boundary(prs)
    page_engineering(prs)
    page_decision(prs)
    page_cannot(prs)
    page_next(prs)
    page_close(prs)
    notes = [
        "我先用一句话定调：这不是一个涨点项目，而是一次可复现的选型与决策。今天我会把问题、数据、统计、工程和 no-go 结论串成一条线。",
        "我先给结论：E 上没有可检测优势，训练分布内确有描述性提升，但边界证据不支持上线；所以决策是保留基线、不部署 DAPO。",
        "我先把目标说清楚：这不是追求榜单，而是在有限预算内判断 DAPO 是否值得替代基线；每个实验都必须能回到一个决策。",
        "我把这页当骨架：三个问题分别对应选型、技术主比较和业务主比较；判据和阈值都在开跑前冻结，结果不合格就写未观察到。",
        "我把方法链压成五个环节：先选 SFT 起点，再跑四种 RL 方法，gate 只验证链路，E 只在最后评一次，补充实验只作 secondary。",
        "我把数据设计当作结论可信的前提：训练、开发、测试三类角色完全分开；我特别强调 E 只评一次，dev 只做选择和早停。",
        "SFT 选型不是重点，但必须讲清楚：A2/A3 在 P5 上几乎打平，我没有把 0.26pp 包装成显著优势，选 A2 是稳定性和速度的取舍。",
        "我把方法设计压成一句话：不是堆名字，而是把数据、采样和 recipe 差异说清楚；DPO 离线，三个在线方法共用 RL-BBAND，PPO 的 invalid 只是链路问题。",
        "我把统计规则当裁判：四 benchmark 等权 macro，题级配对 bootstrap 一万次，MDE 一点五 pp；CI 跨零或效应小于 MDE，就只写未观察到显著差异。",
        "我把这页当核心结果：七臂 macro 都在三十九点六到四十点八之间，DAPO 点估计最高，但主比较只有负零点二二 pp，CI 跨零，不能写显著。",
        "我在归因时保持克制：直接原因是效应小，不是方法一定无效；预算、迁移、容量、机制、recipe 五个解释并列，当前实验不能把它们拆开。",
        "我用迁移分析把现象说透：B_band held-out 上 DAPO 比 SFT 高五点六三 pp，但到 E 只剩一点二八 pp；分布内适配没有变成通用推理收益。",
        "我把边界证据当护栏：采样覆盖没有优势，风险—覆盖更差，1.7B 只有方向性；这三块都不能把 no-go 翻成 go。",
        "工程可信度是我最想讲的部分之一：held-out 卡在九十六条不是模型慢，是 sympy 没有硬超时；子进程隔离后二百零四条才跑完；PPO 整体标记 invalid。",
        "我把决策页做干净：三条理由分别对应主结果、迁移和边界，任何一条都不足以支持上线；所以不上线 DAPO，保留 SFT/GRPO，把预算留给下一步。",
        "我给自己设了约束：不能把不显著写成显著，不能把 null 写成无效，不能把单点证据写成唯一原因，也不能把 held-out 写成 E。",
        "如果业务仍要求继续，我只会按成本排序：先换真实业务分布，再做 1.7B 二百五十步两 seed full E，只有稳定正向才考虑 7B。",
        "我最后收束：这个项目没有给出涨点模型，但给出了三样可复用东西：一次 no-go 决策、一套可复现评测包、一个可解释负结果归因。",
    ]
    notes_extra = [
        "这页先把听众的注意力拉到 decision。",
        "三个判断必须能落到同一个决策。",
        "目标清楚，后面的取舍才有依据。这样才对。",
        "预注册的意义就是防止事后改判据。",
        "每个环节都要有输入、输出和停止条件。这条链要闭环。",
        "角色分工清楚，后面的比较才可信。分工必须固定。",
        "我更愿意把差距写成不确定，而不是优势。差距要保守。",
        "数据、采样和配方差异都要单独说明。差异要拆开。",
        "统计规则先于结果，避免看到数字再改口径。先定规则再跑。",
        "这页要让听众记住：最高不等于更好。",
        "LOO 按 summary 修正值，旧 QA 的 MATH 异常说不采用。这一点要写清。",
        "同分布提升不能当成交付证据。不能当作上线证据。",
        "边界证据的作用是防止过度外推。这些边界不能过度外推。",
        "工程问题不解决，模型结论也不可信。",
        "决策不是选最高分，而是选可上线的证据。",
        "写成这样，别人才知道边界在哪里。边界要写死。",
        "先修数据与评测，再谈参数量。顺序不能反了。",
        "这才是一个负结果项目真正的交付。",
    ]
    for i, slide in enumerate(prs.slides, 1):
        slide.notes_slide.notes_text_frame.text = notes[i-1] + notes_extra[i-1]
        footer(slide, i)
    prs.save(PPT)
    print("saved", PPT)
    print("slides", len(prs.slides))
    write_markdown(prs)


def write_markdown(prs):
    out = [f"# 项目 2 后训练实验 · 完整故事版", "", "- 生成日期：2026-12-08",
           "- 事实台账：`FACT_LEDGER.md`", "- 数字口径：FINAL_RESULTS_SUMMARY_20261207", ""]
    for i, slide in enumerate(prs.slides, 1):
        title = ""
        texts = []
        for sh in slide.shapes:
            if sh.name == "Title" and sh.has_text_frame:
                title = sh.text.strip().replace("\n", " / ")
            elif sh.has_text_frame:
                top = sh.top / 914400
                if top >= 1.85 and top < 6.80 and sh.text.strip():
                    texts.append((top, sh.left / 914400, sh.text.strip()))
            elif sh.has_table:
                rows = []
                for row in sh.table.rows:
                    rows.append(" | ".join(c.text.strip().replace("\n", " / ") for c in row.cells))
                texts.append((sh.top / 914400, sh.left / 914400, "\n".join(rows)))
        out.append(f"## {i:02d}. {title}")
        out.append("")
        for _, _, text in sorted(texts, key=lambda x: (x[0], x[1])):
            out.append(text)
            out.append("")
        out.append(f"**备注：** {slide.notes_slide.notes_text_frame.text}")
        out.append("")
    MD.write_text("\n".join(out), encoding="utf-8")
    print("saved", MD)


if __name__ == "__main__":
    build()
