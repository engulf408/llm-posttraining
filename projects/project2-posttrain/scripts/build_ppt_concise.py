"""Build the 14-page concise interview deck for project 2.

Output:
  projects/project2-posttrain/reports/ppt_concise/项目2_后训练实验_简洁版_20261208.pptx

Design:
  - one claim per slide
  - title is a conclusion
  - at most one figure/table per slide
  - body >=10pt, table/caption >=9pt
  - speaker notes ~120-150 chars/page
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[3]
PROJ = ROOT / "projects" / "project2-posttrain"
FIG = PROJ / "reports" / "interview" / "ppt_v2" / "figures"
OUT = PROJ / "reports" / "ppt_concise"
OUT.mkdir(parents=True, exist_ok=True)
PPT = OUT / "项目2_后训练实验_简洁版_20261208.pptx"

INK = RGBColor(0x0F, 0x17, 0x2A)
INK2 = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x6B, 0x72, 0x80)
TEAL = RGBColor(0x0F, 0x76, 0x6E)
AMBER = RGBColor(0xB4, 0x53, 0x09)
RED = RGBColor(0xB9, 0x1C, 0x1C)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PANEL = RGBColor(0xF6, 0xF7, 0xFB)
LINE = RGBColor(0xD9, 0xDE, 0xE8)

FONT = "Microsoft YaHei"
W, H = 13.333, 7.5


def P(text, size=10.5, bold=False, color=INK2):
    return dict(text=text, size=size, bold=bold, color=color)


def add_slide(prs, kicker, title, conclusion, notes):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    # kicker
    add_text(s, 0.62, 0.42, 3.4, 0.24, f"■  {kicker}", 9.5, True, TEAL)
    # title
    add_text(s, 0.62, 0.70, 12.0, 0.60, title, 25, True, INK)
    # conclusion bar
    add_rect(s, 0.62, 1.36, 12.09, 0.62, PANEL)
    add_rect(s, 0.62, 1.36, 0.06, 0.62, TEAL)
    add_text(s, 0.82, 1.36, 11.6, 0.62, conclusion, 11, False, TEAL, anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = notes + " 数字口径：FINAL_RESULTS_SUMMARY_20261207；完整证据：reports/evidence。"
    return s


def add_text(slide, x, y, w, h, text, size=10.5, bold=False, color=INK2, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = str(text)
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return box


def add_rect(slide, x, y, w, h, fill, line=None):
    from pptx.enum.shapes import MSO_SHAPE
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(0.8)
    sh.adjustments[0] = 0.08
    return sh


def add_table(slide, x, y, widths, heights, rows, font=9.0, header_font=9.0):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y),
                                   Inches(sum(widths)), Inches(sum(heights)))
    table = shape.table
    for i, w in enumerate(widths):
        table.columns[i].width = Inches(w)
    for i, h in enumerate(heights):
        table.rows[i].height = Inches(h)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = table.cell(r, c)
            cell.text = str(val)
            cell.margin_left = cell.margin_right = Inches(0.05)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.name = FONT
                    run.font.size = Pt(header_font if r == 0 else font)
                    run.font.bold = r == 0 or c == 0
                    run.font.color.rgb = WHITE if r == 0 else INK2
            if r == 0:
                cell.fill.solid(); cell.fill.fore_color.rgb = INK
            elif r % 2 == 0:
                cell.fill.solid(); cell.fill.fore_color.rgb = PANEL
    return table


def add_picture_fit(slide, path, x, y, max_w, max_h):
    from PIL import Image
    iw, ih = Image.open(path).size
    ratio = min(max_w / iw, max_h / ih)
    w, h = iw * ratio, ih * ratio
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    return w, h


def footer(slide, n, total):
    add_text(slide, 0.62, 7.15, 9.8, 0.20,
             "项目 2 后训练实验 · 简洁版 · 2026-12-08 · 数字口径：FINAL_RESULTS_SUMMARY_20261207",
             9, False, MUTED)
    add_text(slide, 11.0, 7.15, 1.7, 0.20, f"{n:02d} / {total:02d}", 9, False, MUTED)


def notes(text):
    return text


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)

    # S1 cover
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_rect(s, 0, 0, W, H, INK)
    add_text(s, 0.82, 0.75, 6.0, 0.30, "POST-TRAINING / PROJECT 2 · CONCISE", 10.5, True, RGBColor(0x5E, 0xEA, 0xD4))
    add_text(s, 0.82, 1.35, 9.0, 1.45, "后训练实验：SFT 选型、RL 方法比较\n与负结果归因", 34, True, WHITE)
    add_text(s, 0.82, 3.20, 10.8, 0.60,
             "Qwen3-0.6B / 1.7B · E 四 benchmark 只评一次 · 2 seed · 预算 100 GPU h", 12.5, False, RGBColor(0xCB, 0xD5, 0xE1))
    add_rect(s, 0.82, 4.10, 8.4, 0.06, TEAL)
    add_text(s, 0.82, 4.42, 8.9, 0.90,
             "主结论：DAPO 没有显著优于 GRPO；RL 在 B_band 内有描述性提升，但没有迁移到 E；决策不上线 DAPO。",
             15, True, RGBColor(0x5E, 0xEA, 0xD4))
    stats = [("4", "benchmark"), ("7", "arms"), ("2", "seed"), ("1×", "E only")]
    for i, (v, k) in enumerate(stats):
        x = 0.82 + i * 2.05
        add_text(s, x, 5.95, 1.2, 0.55, v, 26, True, WHITE)
        add_text(s, x, 6.50, 1.6, 0.25, k, 9.5, False, RGBColor(0x94, 0xA3, 0xB8))
    add_text(s, 0.82, 6.95, 6.0, 0.22, "2026-12-08 · 面试/技术评审简洁版", 9, False, RGBColor(0x94, 0xA3, 0xB8))
    s.notes_slide.notes_text_frame.text = "【20s】这不是跑 DAPO 涨点的项目，而是完整后训练实验链、负结果归因和 no-go 决策；先给结论：DAPO 没有显著优于 GRPO，本轮不上线。"

    # S2 one-page conclusion
    s = add_slide(prs, "00 / 一页结论", "一页结论：E 上不显著，分布内有信号，决策是不上线",
                  "三个判断：E primary null；B_band 描述性提升；DAPO 不进入部署候选。",
                  notes("【45s】先给结论：E 上 Δ=GRPO−DAPO 是 -0.22pp，CI 跨 0，不显著；B_band held-out 有描述性提升，但没有迁移；所以决策是不上线 DAPO。"))
    cards = [
        ("E PRIMARY", "−0.22pp", "Δ=GRPO−DAPO；DAPO 点估计高 0.22pp；CI 跨 0，不显著。", BLUE),
        ("B_BAND / 迁移", "+5.63pp", "held-out 204 的 DAPO−SFT；到 E 只剩 +1.28pp，CI 跨 0。", TEAL),
        ("决策", "NO-GO", "DAPO 不进入部署候选；保留 SFT / GRPO 基线。", RED),
    ]
    for i, (k, big, body, color) in enumerate(cards):
        x = 0.62 + i * 4.13
        add_rect(s, x, 2.20, 3.90, 2.45, PANEL)
        add_rect(s, x, 2.20, 0.055, 2.45, color)
        add_text(s, x + 0.22, 2.38, 3.4, 0.24, k, 9, True, color)
        add_text(s, x + 0.22, 2.72, 3.4, 0.70, big, 30, True, INK)
        add_text(s, x + 0.22, 3.58, 3.4, 0.90, body, 10.5, False, INK2)
    add_rect(s, 0.62, 5.05, 12.09, 0.62, RGBColor(0xFF, 0xFB, 0xEB), RGBColor(0xFB, 0xBF, 0x24))
    add_text(s, 0.82, 5.05, 11.7, 0.62,
             "不能写：DAPO 显著优于 GRPO · RL 无效 · 容量是唯一原因 · held-out 提升等于 E 提升",
             10.5, True, AMBER, MSO_ANCHOR.MIDDLE)
    add_text(s, 0.62, 6.05, 12.0, 0.50,
             "读法：左卡看统计，中卡看迁移，右卡看决策；所有“提升”都带分布与 n 的限定。", 10, False, MUTED)

    # S3 questions
    s = add_slide(prs, "01 / 问题", "三个可证伪问题，先写判定再跑实验",
                  "SFT 选型、RL 方法比较、K12 风险—覆盖；判定规则预注册。",
                  notes("【35s】三个问题都可被数据否定：A2/A3 选型、DAPO 是否优于 GRPO、RL 能否改善 K12 覆盖。判定先写死：MDE 1.5pp、paired CI、E 只评一次。"))
    rows = [
        ("RQ1 起点", "0.6B SFT 选 A2 还是 A3？", "宏平均 Δ≥MDE 且 CI 不含 0", "A2/A3 差 0.26pp，选 A2"),
        ("RQ2 方法", "DAPO 是否优于 DPO/PPO/GRPO？", "E paired macro Δ≥1.5pp 且 CI 不含 0", "未观察到显著差异"),
        ("RQ3 业务", "RL 能否改善 K12 风险—覆盖？", "wrong-accept≤5% 下 coverage Δ≥2pp", "三臂都未同时满足"),
    ]
    add_table(s, 0.62, 2.20, [1.65, 4.55, 3.6, 2.3], [0.34, 0.82, 0.82, 0.82], [("问题", "内容", "判定", "结果")] + rows, font=10.5, header_font=9.5)
    add_rect(s, 0.62, 5.05, 12.09, 0.55, PANEL2 if False else PANEL)
    add_text(s, 0.82, 5.05, 11.7, 0.55,
             "预注册：MDE 1.5pp · paired bootstrap 10k · E 只评一次 · |Δ|<MDE 或 CI 跨 0 写“未观察到显著差异”", 10, True, TEAL, MSO_ANCHOR.MIDDLE)
    add_text(s, 0.62, 6.00, 12.0, 0.55,
             "这一页决定了后面所有“未观察到”都不是事后解释，而是提前写好的判定。", 10, False, MUTED)

    # S4 data split
    s = add_slide(prs, "02 / 设计 · 数据", "数据切分：题级互斥，E 只评一次",
                  "A 训 SFT；B_band 训 RL；C/D1 只做 dev；E 只评一次。",
                  notes("【30s】A 池训 SFT；B_band 481 条训 RL，DPO pairs 也来自它；C/D1 只做早停和选型；E 2,519 题只在最后评一次。"))
    rows = [
        ("D-SFT-TRAIN-A", "10,900", "SFT 主训练"),
        ("D-RL-TRAIN-BBAND", "481", "RL 训练分布（A2 0.2–0.8）"),
        ("D-RL-PAIRS-BBAND", "503", "DPO 离线偏好对"),
        ("D-SFT-DEV-C / D-RL-DEV-D1", "300 / 150", "dev / gate"),
        ("D-EVAL-TEST-E", "2,519", "最终 test，只评一次"),
    ]
    add_table(s, 0.62, 2.15, [3.45, 1.45, 3.75], [0.34] + [0.48] * 5,
              [("canonical", "行数", "角色")] + rows, font=10.5, header_font=9.5)
    add_text(s, 8.55, 2.15, 4.2, 0.30, "流水线", 10.5, True, TEAL)
    steps = [("A → SFT A2", BLUE), ("RL 四方法", TEAL), ("gate（D1）", MUTED), ("E once", RED), ("secondary", MUTED)]
    for i, (label, color) in enumerate(steps):
        y = 2.55 + i * 0.52
        add_rect(s, 8.55, y, 2.0, 0.38, PANEL)
        add_rect(s, 8.55, y, 0.05, 0.38, color)
        add_text(s, 8.70, y, 1.80, 0.38, label, 10.5, True, INK, MSO_ANCHOR.MIDDLE)
    add_text(s, 10.75, 2.55, 1.95, 2.55,
             "SFT 10,900\nRL 481\nE 2,519\n\nE 不进入训练/选型/阈值", 10, False, INK2)
    add_rect(s, 0.62, 5.55, 12.09, 0.62, RGBColor(0xFF, 0xFB, 0xEB), RGBColor(0xFB, 0xBF, 0x24))
    add_text(s, 0.82, 5.55, 11.7, 0.62,
             "边界：K12⊂A6（非 held-out）· E_business⊂E_GSM8K（业务视图，不是第二个 test）· B_band 不外推到 B 全池",
             10, False, INK2, MSO_ANCHOR.MIDDLE)

    # S5 SFT selection
    s = add_slide(prs, "02 / 设计 · SFT", "SFT 起点：A2 与 A3 打平，选 A2",
                  "A2/A3 宏平均 39.32 vs 39.06，差 0.26pp；A2 更稳、更快。",
                  notes("【35s】A2 与 A3 宏平均 39.32 对 39.06，差 0.26pp，小于 2 seed 可分辨范围；A2 的 GSM-Symbolic 更稳、评测更快，所以选 A2 进 RL。"))
    add_picture_fit(s, FIG / "F3_sft_select.png", 0.62, 2.15, 6.55, 2.8)
    add_text(s, 7.55, 2.20, 4.9, 0.30, "选择依据", 11, True, TEAL)
    bullets = [
        "A2 与 A3 差 0.26pp，未观察到稳定差异",
        "A2：GSM-Symbolic +2.2pp，GSM8K +0.6pp",
        "A2 评测约 61min，A3 约 108min",
        "不写“A2 显著优于 A3”",
    ]
    add_text(s, 7.55, 2.60, 4.95, 2.60, "\n".join("• " + b for b in bullets), 10.5, False, INK2)

    # S6 methods/gate
    s = add_slide(prs, "02 / 设计 · RL", "四个 RL 方法同 B_band、同预算；gate 只验链路",
                  "DPO/PPO/GRPO/DAPO 用同一 B_band 与 250 步；gate PASS≠方法结论。",
                  notes("【30s】四方法同 B_band、同 250 步预算；DAPO 四机制实现完成，不等于每个都有效；gate 只验证 EOS/trunc/KL/reward 链路，不拿来比方法。"))
    rows = [
        ("DPO", "503 pairs", "62 步早停", "离线偏好对（D1 best）"),
        ("GRPO", "B_band 481", "250 步", "KL=0.02"),
        ("PPO", "B_band 481", "250 步", "KL=0.02"),
        ("DAPO", "B_band 481", "250 步", "KL=0；四机制"),
    ]
    add_table(s, 0.62, 2.15, [1.5, 2.6, 2.6, 3.8], [0.34] + [0.55] * 4,
              [("方法", "数据", "步数", "关键 recipe")] + rows, font=10.5, header_font=9.5)
    add_rect(s, 0.62, 4.95, 12.09, 0.72, PANEL)
    add_text(s, 0.82, 4.95, 11.7, 0.72,
             "gate v2.3.8：D1 n=150，46/0 PASS；只代表链路稳定，不能写“方法提升”。",
             11, True, TEAL, MSO_ANCHOR.MIDDLE)
    add_text(s, 0.62, 5.95, 12.0, 0.45,
             "DAPO 与 GRPO 的差异是 recipe 级（KL + 四机制），所以只写方法级结论，不写“纯算法差异”。",
             10, False, MUTED)

    # S7 E primary
    s = add_slide(prs, "03 / 证据 · E PRIMARY", "E 主结果：DAPO 最高，但不显著优于 GRPO",
                  "DAPO 40.84 / GRPO 40.62；Δ=GRPO−DAPO -0.22pp，CI 跨 0。",
                  notes("【50s】E 上 DAPO 40.84、GRPO 40.62。注意方向：Δ=GRPO−DAPO=-0.22pp，也就是 DAPO 点估计高 0.22pp，但 CI 跨 0，|Δ| 小于 MDE，所以只能写未观察到显著差异。"))
    add_picture_fit(s, FIG / "F1_e_macro.png", 0.62, 2.15, 6.2, 2.65)
    add_text(s, 7.35, 2.20, 5.1, 0.30, "三点读数", 11, True, TEAL)
    add_text(s, 7.35, 2.62, 5.15, 2.30,
             "DAPO 40.84%\nGRPO 40.62%\nSFT 39.65%\n\nΔ=GRPO−DAPO -0.22pp\n95% CI 跨 0；MDE 1.5pp",
             14, False, INK2)
    add_text(s, 7.35, 5.05, 5.15, 0.55,
             "DAPO−SFT +1.28pp（s42 paired），也未达 MDE。", 10.5, True, AMBER)

    # S8 attribution compact
    s = add_slide(prs, "03 / 证据 · 归因", "E 归因：bounded null，不是 RL 无效",
                  "当前设计只能排除 >1.5pp 的稳定提升，不能排除小效应。",
                  notes("【45s】结果不显著的原因是统计上 CI 跨 0、效应小于 MDE。竞争解释很多：250 步预算、B_band 到 E 的迁移、0.6B 容量、机制 no-op、recipe 差异；这些不能分离，所以只能写 bounded null。"))
    rows = [
        ("假设", "DAPO 四机制在 0.6B + B_band + 250 步下应优于 GRPO"),
        ("对照", "GRPO 2 seed；SFT A2 锚点；BC/DPO/KL0/DS 单 seed 辅助"),
        ("结果", "Δ=GRPO−DAPO -0.22pp；CI 跨 0；未观察到显著差异"),
        ("直接原因", "CI 跨 0；|Δ| < MDE；0.22pp 约 MDE 的 1/7"),
        ("竞争解释", "预算 / 迁移 / 容量 / 机制 no-op / recipe 差异，非互斥"),
        ("不能说明", "不能写 DAPO 无效；不含 7B；不能归因单一原因"),
        ("决策", "不作上线候选；不追加 0.6B 同配方预算"),
    ]
    add_table(s, 0.62, 2.15, [2.2, 9.8], [0.34] + [0.52] * 7, [("字段", "内容")] + rows, font=10.5, header_font=9.5)

    # S9 held-out
    s = add_slide(prs, "03 / 证据 · HELD-OUT", "B_band held-out：分布内有提升，但不能当 E",
                  "SFT 18.63 / GRPO 21.81 / DAPO 24.26；DAPO−SFT +5.63pp，描述性。",
                  notes("【40s】held-out 204：SFT 18.63、GRPO 21.81、DAPO 24.26，DAPO 对 SFT +5.63pp；但这是同分布描述性分析，没有 CI；DAPO s42 还有 1 条 verifier timeout，按错误计入。"))
    add_picture_fit(s, FIG / "F4_holdout.png", 0.62, 2.15, 6.0, 2.8)
    add_text(s, 7.05, 2.20, 5.4, 0.30, "读法", 11, True, TEAL)
    add_text(s, 7.05, 2.60, 5.45, 2.30,
             "SFT 18.63%\nGRPO 21.81%\nDAPO 24.26%\n\nDAPO−SFT +5.63pp\nDAPO−GRPO +2.45pp\n描述性，无 CI",
             12, False, INK2)
    add_text(s, 7.05, 5.00, 5.45, 0.60,
             "DAPO s42 有 1 条 verify_timeout；排除为 22.17%，表内仍按错误计 22.06%。", 10, False, MUTED)

    # S10 transfer
    s = add_slide(prs, "03 / 证据 · 迁移", "迁移归因：提升集中在分布内，没有迁移到 E",
                  "held-out +5.63/+3.18 → E +1.28/+1.01，CI 全部跨 0。",
                  notes("【35s】同一个对照：DAPO−SFT 在 held-out 是 +5.63pp、GRPO−SFT 是 +3.18pp；到 E 只剩 +1.28 和 +1.01，CI 全跨 0。所以收益是分布内适配，不是通用推理提升。"))
    add_picture_fit(s, FIG / "F5_transfer.png", 0.62, 2.15, 6.20, 2.75)
    add_text(s, 7.15, 2.20, 5.25, 0.30, "三个解释", 11, True, TEAL)
    add_text(s, 7.15, 2.62, 5.25, 2.20,
             "1. B_band 是 A2 难度带，不是 E\n"
             "2. 250 步只够分布内适配\n"
             "3. 奖励只奖励 final answer，不奖励推理过程",
             11, False, INK2)
    add_text(s, 7.15, 5.05, 5.2, 0.55,
             "结论：分布内适配 ≠ 通用 reasoning 提升。", 10.5, True, AMBER)

    # S11 boundary evidence
    s = add_slide(prs, "03 / 证据 · 边界", "边界证据：pass@k、abstention、1.7B 都不支持上线",
                  "三项 secondary 都没有给出可上线的正向证据。",
                  notes("【40s】pass@k 250 条 DAPO pass@8 59.2 低于 GRPO 60.0；abstention 里 GRPO coverage 最高，DAPO wrong-accept 8.5 最差；1.7B 只有 100 步单 seed 的方向性，不能外推。"))
    cards = [
        ("pass@k 250", "59.2 vs 60.0", "DAPO pass@8 < GRPO；无稳定采样优势。"),
        ("abstention", "52.0 / 8.5", "DAPO coverage 52.0、wrong-accept 8.5，风险—覆盖不优。"),
        ("1.7B", "52.4", "100 步/单 seed/E_math500；方向性，不证明容量。"),
    ]
    for i, (k, big, body) in enumerate(cards):
        x = 0.62 + i * 4.13
        add_rect(s, x, 2.25, 3.90, 2.55, PANEL)
        add_text(s, x + 0.22, 2.42, 3.4, 0.24, k, 9, True, TEAL)
        add_text(s, x + 0.22, 2.78, 3.4, 0.65, big, 26, True, INK)
        add_text(s, x + 0.22, 3.65, 3.45, 0.90, body, 10.5, False, INK2)
    add_text(s, 0.62, 5.25, 12.0, 0.55,
             "共同边界：pass@k 只是 E_math500 前 250 条；abstention 是 K12 业务代理；1.7B 不是 full E。", 10, False, MUTED)

    # S12 engineering
    s = add_slide(prs, "03 / 证据 · 工程", "工程可信度：verifier 卡死修复，PPO 失败隔离",
                  "204 条从 96/204 卡死到 204/204；PPO invalid 不进方法结论。",
                  notes("【40s】held-out 跑到 96/204 后卡死，定位到 sympy 病态 LaTeX；用 verify_one 子进程硬超时，204/204 跑完，timeout 计错。PPO s42 退化、s43 挂死，记为 invalid + protocol deviation。"))
    add_text(s, 0.62, 2.15, 6.4, 0.30, "verifier 卡死修复", 11, True, TEAL)
    add_text(s, 0.62, 2.55, 6.35, 2.50,
             "现象：96/204 后无输出，GPU/CPU 0%，日志 mtime >1h\n"
             "定位：batch 96–103 病态 LaTeX，sympy gcd_terms\n"
             "修复：verify_one.py + --verify-subprocess，超时 kill\n"
             "结果：204/204 跑完；DAPO s42 1 条 timeout 按错误计入",
             10.5, False, INK2)
    add_picture_fit(s, FIG / "F9_ppo.png", 7.15, 2.15, 5.3, 2.3)
    add_text(s, 7.15, 4.62, 5.3, 0.60,
             "PPO：s42 reward→0、EOS→0、trunc→1；s43 step312 挂死；invalid。", 10, True, RED)

    # S13 decision
    s = add_slide(prs, "04 / 决策", "决策：不上线 DAPO，保留 SFT/GRPO 基线",
                  "主结论是 no-go；下一步按成本排序，不直接上 7B。",
                  notes("【40s】DAPO 不进部署候选；保留 SFT/GRPO；不基于本轮结果替换线上模型；不在 K12 部署 abstention。下一步先分布匹配，再 1.7B 250 步 2 seed，最后才谈 7B。"))
    dec = [
        ("01", "DAPO 不进入部署候选", "E 无显著优势；held-out 不迁移；风险—覆盖更差"),
        ("02", "保留 SFT / GRPO 基线", "SFT 39.65%；GRPO 40.62%；成本更低"),
        ("03", "不替换线上模型", "E 只评一次；secondary 不是上线证据"),
        ("04", "不在 K12 部署 abstention", "校准→评测已有风险偏移"),
    ]
    for i, (n, t, b) in enumerate(dec):
        y = 2.15 + i * 0.88
        add_rect(s, 0.62, y, 6.1, 0.74, PANEL)
        add_text(s, 0.78, y + 0.08, 0.45, 0.26, n, 12.5, True, RED if i == 0 else TEAL)
        add_text(s, 1.25, y + 0.06, 5.2, 0.25, t, 11, True, INK)
        add_text(s, 1.25, y + 0.34, 5.2, 0.34, b, 10, False, INK2)
    add_text(s, 7.05, 2.15, 5.4, 0.26, "如果继续：按成本排序", 10.5, True, TEAL)
    add_text(s, 7.05, 2.55, 5.4, 2.7,
             "① 分布匹配评估：用真实业务分布\n"
             "② 1.7B：250 步 × 2 seed × full E\n"
             "③ 7B：仅在 ② 稳定正向后再考虑\n\n"
             "不接受：直接上 7B 碰运气；用 held-out 替代 E。",
             10.5, False, INK2)

    # S14 closing
    s = add_slide(prs, "05 / 收尾", "负结果项目的价值：避免无效上线 + 可复现评测 + 归因",
                  "DAPO 没有显著更好；但项目把为什么 null、哪里有效、哪里不能上线讲清楚了。",
                  notes("【25s】这是一个负结果项目：结论是不上线 DAPO；交付价值是避免一次无效上线、留下可复现的评测包和负结果归因，而不是包装成涨点故事。"))
    add_rect(s, 0.62, 2.25, 12.09, 1.25, INK)
    add_text(s, 0.92, 2.25, 11.5, 1.25,
             "DAPO 没有显著优于 GRPO；B_band 有描述性提升，但没有迁移到 E。",
             18, True, WHITE, MSO_ANCHOR.MIDDLE)
    add_text(s, 0.62, 3.85, 12.0, 0.30, "交付物", 11, True, TEAL)
    add_text(s, 0.62, 4.22, 12.0, 1.20,
             "最终报告 · 决策备忘 · E primary 证据 · B_band/迁移分析 · verifier 修复 · 可复现包 · 面试讲稿",
             12, False, INK2)

    for i, slide in enumerate(prs.slides, 1):
        footer(slide, i, 14)

    prs.save(PPT)
    print("saved", PPT)
    print("slides", len(prs.slides))
    print("notes", sum(len(s.notes_slide.notes_text_frame.text) for s in prs.slides))


if __name__ == "__main__":
    build()
