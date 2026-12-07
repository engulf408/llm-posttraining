"""Refine PPT v2 for the 10-minute interview cut.

This is a post-processor over the generated deck:
- font floor 8.5pt / key pages 9pt
- notes trimmed to ~2.1k chars
- main/backup badges
- S2 wording, S14 boundary label, S9 compact attribution
- S18 contribution cards
- S16 de-duplicate
- appendices: full E attribution + LOO

Input/output:
  projects/project2-posttrain/reports/interview/ppt_v2/项目2_后训练实验_面试汇报_v2_20261207.pptx
"""
from __future__ import annotations

import copy
import shutil
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[3]
PPT = ROOT / "projects" / "project2-posttrain" / "reports" / "interview" / "ppt_v2" / "项目2_后训练实验_面试汇报_v2_20261207.pptx"
BAK = PPT.with_name("项目2_后训练实验_面试汇报_v2_20261207_base.pptx")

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

MAIN = {1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 14, 15, 18}
BACKUP = {5, 12, 13, 16, 17}


def find_text_shapes(slide, needle: str):
    out = []
    for sh in slide.shapes:
        if sh.has_text_frame and needle in sh.text:
            out.append(sh)
    return out


def replace_text(slide, old: str, new: str) -> int:
    n = 0
    for sh in slide.shapes:
        if sh.has_text_frame and old in sh.text:
            sh.text_frame.text = sh.text.replace(old, new)
            n += 1
    return n


def set_min_font(prs: Presentation) -> None:
    for slide in prs.slides:
        for sh in slide.shapes:
            if sh.has_text_frame:
                for para in sh.text_frame.paragraphs:
                    for run in para.runs:
                        if run.font.size is not None and run.font.size.pt < 8.5:
                            run.font.size = Pt(8.5)
            if sh.has_table:
                for row in sh.table.rows:
                    for cell in row.cells:
                        for para in cell.text_frame.paragraphs:
                            for run in para.runs:
                                if run.font.size is not None and run.font.size.pt < 8.5:
                                    run.font.size = Pt(8.5)


def add_badge(slide, text: str, color: RGBColor) -> None:
    box = slide.shapes.add_textbox(Inches(11.25), Inches(0.22), Inches(1.55), Inches(0.24))
    p = box.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = text
    r.font.size = Pt(8.5)
    r.font.bold = True
    r.font.name = "Microsoft YaHei"
    r.font.color.rgb = color
    p.alignment = PP_ALIGN.RIGHT


def add_textbox(slide, x, y, w, h, text, size=9, bold=False, color=INK2):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.01)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.name = "Microsoft YaHei"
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


def add_table(slide, x, y, col_w, row_h, rows, font=8.5, header_font=8.5):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y),
                                   Inches(sum(col_w)), Inches(sum(row_h)))
    table = shape.table
    for i, w in enumerate(col_w):
        table.columns[i].width = Inches(w)
    for i, h in enumerate(row_h):
        table.rows[i].height = Inches(h)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = table.cell(r, c)
            cell.text = str(val)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.name = "Microsoft YaHei"
                    run.font.size = Pt(header_font if r == 0 else font)
                    run.font.bold = r == 0 or c == 0
                    run.font.color.rgb = WHITE if r == 0 else INK2
            if r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = INK
            elif r % 2 == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = PANEL
    return table


def add_footer(slide, page: int, total: int, appendix: bool = False) -> None:
    add_textbox(slide, 0.62, 7.16, 9.5, 0.22,
                "项目 2 后训练实验 · v2 · 2026-12-07 · 数字口径：FINAL_RESULTS_SUMMARY_20261207",
                8.5, False, MUTED)
    add_textbox(slide, 10.2, 7.16, 2.51, 0.22, f"{page:02d} / {total}", 8.5, False, MUTED)


NOTES = {
    1: "这不是“跑 DAPO 涨点”的项目，而是完整后训练实验链、负结果归因和 no-go 决策。先给结论：DAPO 没有显著优于 GRPO，本轮不上线。",
    2: "一页速览：统计上 Δ=GRPO−DAPO -0.22pp，DAPO 点估计高 0.22pp、CI 跨 0；分布内有提升但没迁移；决策是不上线 DAPO。",
    3: "三个可证伪问题：SFT 选型、RL 方法比较、K12 风险—覆盖。判定规则提前写死：MDE 1.5pp、paired CI、E 只评一次。",
    4: "数据题级互斥：A 训 SFT，B_band 训 RL，C/D1 做 dev，E 只评一次。B_band 是 A2 难度带 0.2–0.8，结论不外推。",
    5: "备用页：证据地图。只有 E primary 能决定方法结论；held-out、pass@k、abstention、1.7B、PPO 都只是诊断。",
    6: "SFT 选型：A2 与 A3 宏平均 39.32 对 39.06，差 0.26pp，未观察到稳定差异；A2 更稳、评测更快，所以选 A2。",
    7: "四个 RL 方法同 B_band、同 250 步预算；DAPO 四机制实现完成不等于每个都有效；gate 只验证链路，不作方法结论。",
    8: "E 主结果：DAPO 40.84、GRPO 40.62。Δ=GRPO−DAPO -0.22pp，DAPO 高 0.22pp，CI 跨 0；DAPO 对 SFT +1.28pp 也未过 MDE。",
    9: "E 归因：当前设计能排除大于 1.5pp 的稳定提升，不能排除小效应；这是 bounded null，不是 RL 无效。",
    10: "held-out 204：SFT 18.63、GRPO 21.81、DAPO 24.26。DAPO 对 SFT +5.63pp，描述性；s42 有 1 条 verifier timeout，按错误计入。",
    11: "迁移：分布内 +5.63/+3.18，到 E 只剩 +1.28/+1.01，CI 全部跨 0；RL 学到的是分布内适配。",
    12: "备用页：pass@k 250 条，DAPO pass@8 59.2 低于 GRPO 60.0；没有稳定采样优势，不能拿 250 条代表完整 E。",
    13: "备用页：abstention，GRPO coverage 55.4 最高；DAPO wrong-accept 8.5 最差；三臂都没有同时满足业务条件。",
    14: "1.7B：DAPO 52.4 > GRPO 51.0 > SFT 49.8；0.6B DAPO E_math500 34.8，低于 1.7B；方向性支持容量，但 100 步/单 seed 不能证明唯一原因。",
    15: "PPO：s42 退化到 EOS=0、trunc=1、reward=0；s43 step312 挂死；invalid + protocol deviation，不进方法结论。",
    16: "备用页：verifier 从 96/204 卡死到 204/204 跑完；修的是评测基础设施，不是模型效果。",
    17: "备用页：归因总表。一个 bounded null + 五个非互斥解释；不能写容量唯一原因，也不能写 RL 无效。",
    18: "决策：不上线 DAPO，保留 SFT/GRPO；下一步按成本排序，先分布匹配，再 1.7B 250 步 2 seed，最后才谈 7B。",
    19: "附录 A1：完整 E primary 归因表，供面试官追问时逐项展开。",
    20: "附录 A2：DAPO LOO 单 seed 诊断；没有稳定可归因机制，不写机制显著。",
}


def main() -> None:
    if not BAK.exists():
        shutil.copy2(PPT, BAK)
    prs = Presentation(PPT)

    # content fixes
    if len(prs.slides) >= 2:
        s2 = prs.slides[1]
        replace_text(s2, "Δ −0.22pp", "Δ(GRPO−DAPO) −0.22pp")
        for sh in s2.shapes:
            if sh.has_text_frame and "Δ(GRPO−DAPO)" in sh.text:
                sh.text_frame.text = "Δ(GRPO−DAPO) −0.22pp"
                for para in sh.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.size = Pt(16)
        replace_text(s2, "DAPO vs SFT +1.28pp", "DAPO−SFT +1.28pp（s42 paired）")
        # fixed-height cards: shorten body so 8.5pt does not overflow
        for sh in s2.shapes:
            if sh.has_text_frame and "DAPO 40.84% vs GRPO" in sh.text:
                sh.text_frame.text = ("DAPO 40.84% / GRPO 40.62%；CI 跨 0。\n"
                                      "Δ=GRPO−DAPO −0.22pp；DAPO−SFT +1.28pp（s42），未达 MDE。")
                for para in sh.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.size = Pt(8.5)
            if sh.has_text_frame and "B_band held-out 204 条" in sh.text:
                sh.text_frame.text = ("held-out 204：DAPO 24.26% vs SFT 18.63%（+5.63pp，描述性）。\n"
                                      "E 上 +1.28pp，CI 跨 0：收益没有迁移。")
                for para in sh.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.size = Pt(8.5)
    if len(prs.slides) >= 8:
        s8 = prs.slides[7]
        for sh in s8.shapes:
            if sh.has_text_frame and "DAPO 没有显著优于 GRPO：40.84" in sh.text:
                sh.text_frame.text = ("结论｜DAPO 40.84 vs GRPO 40.62；Δ=GRPO−DAPO -0.22pp，CI 跨 0；未观察到显著差异。")
                for para in sh.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.size = Pt(10.8)
    if len(prs.slides) >= 14:
        s14 = prs.slides[13]
        replace_text(s14, "反例｜", "参照｜")
        replace_text(s14, "反例", "参照")
        for sh in s14.shapes:
            if sh.has_text_frame and "0.6B DAPO 在 E_math500" in sh.text:
                sh.text_frame.text = ("参照｜0.6B DAPO E_math500 34.8%，低于 1.7B 52.4%。\n"
                                      "→ 0.6B null 可能部分来自容量，但 1.7B 也不足以证明。")
                for para in sh.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.size = Pt(9)

    # S9 compact: keep 6 attribution rows
    if len(prs.slides) >= 9:
        s9 = prs.slides[8]
        keep = {"出发点/假设", "对照", "结果", "直接原因", "不能说明什么", "决策含义"}
        for sh in list(s9.shapes):
            if not sh.has_table:
                continue
            tbl = sh.table
            for idx in range(len(tbl.rows) - 1, 0, -1):
                label = tbl.cell(idx, 0).text.strip()
                if label not in keep:
                    tbl._tbl.remove(tbl.rows[idx]._tr)
        add_rect(s9, 0.62, 5.02, 12.09, 1.28, PANEL)
        add_textbox(s9, 0.82, 5.12, 11.7, 1.05,
                    "怎么读｜结果行是 Δ=GRPO−DAPO：负值表示 DAPO 点估计更高，但 CI 跨 0。\n"
                    "完整 11 字段见附录 A1；这里只保留 6 个便于投影的字段。",
                    9, False, INK2)

    # S16 de-duplicate: remove bottom attribution table and title
    if len(prs.slides) >= 16:
        s16 = prs.slides[15]
        remove_shapes = []
        for sh in s16.shapes:
            if sh.has_text_frame and "归因/复盘表" in sh.text:
                remove_shapes.append(sh)
            if sh.has_table and sh.table.cell(0, 0).text.strip() != "Arm":
                remove_shapes.append(sh)
        for sh in remove_shapes:
            sh._element.getparent().remove(sh._element)
        for sh in s16.shapes:
            if sh.has_text_frame and "sympy/math_verify 对病态" in sh.text:
                sh.text_frame.text = "根因｜sympy 缺硬超时；SIGALRM 与 --verify-timeout 打不断 → 主进程阻塞"
                for para in sh.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.size = Pt(9)
        add_rect(s16, 0.62, 5.62, 12.09, 0.58, RGBColor(0xEC, 0xF7, 0xF5), TEAL)
        add_textbox(s16, 0.82, 5.62, 11.7, 0.58,
                    "结论｜修复的是评测基础设施：204/204 跑完；生产化应把 verifier 放独立服务/队列。",
                    9, True, TEAL)

    # S4 reduce: remove "why this split" panel
    if len(prs.slides) >= 4:
        s4 = prs.slides[3]
        for sh in list(s4.shapes):
            if sh.has_text_frame and ("为什么这样切" in sh.text or sh.text.startswith("① 题级互斥")):
                sh._element.getparent().remove(sh._element)
            # empty panel left by the removed "why this split" block
            try:
                top = sh.top / 914400
                left = sh.left / 914400
                if 7.4 < left < 7.7 and 5.7 < top < 5.9 and not sh.has_text_frame:
                    sh._element.getparent().remove(sh._element)
            except Exception:
                pass
        add_rect(s4, 7.55, 5.78, 5.16, 1.04, PANEL)
        add_textbox(s4, 7.69, 5.86, 4.9, 0.20, "读法", 8.5, True, TEAL)
        add_textbox(s4, 7.69, 6.08, 4.9, 0.64,
                    "A 训 SFT；B_band 训 RL；C/D1 只做 dev；E 只评一次。\nsecondary 不参与 E 结论。",
                    9, False, INK2)

    # S18: replace contribution strip with 4 cards
    if len(prs.slides) >= 18:
        s18 = prs.slides[17]
        for sh in list(s18.shapes):
            if sh.has_text_frame and sh.text.startswith("我负责｜"):
                sh._element.getparent().remove(sh._element)
        cards = [
            ("设计", "预注册 / MDE / CI / E once"),
            ("工程", "gate+full 编排 / resume / verifier"),
            ("证据", "E / held-out / pass@k / 1.7B"),
            ("交付", "报告 / PPT / repro / 决策备忘"),
        ]
        x0, y0, w, gap = 0.62, 5.64, 2.90, 0.13
        for i, (k, b) in enumerate(cards):
            x = x0 + i * (w + gap)
            add_rect(s18, x, y0, w, 0.56, WHITE, LINE)
            add_textbox(s18, x + 0.10, y0 + 0.035, w - 0.18, 0.18, k, 8.5, True, TEAL)
            add_textbox(s18, x + 0.10, y0 + 0.23, w - 0.18, 0.28, b, 8.5, False, INK2)

    # badges
    for i, slide in enumerate(prs.slides, 1):
        if i in MAIN:
            add_badge(slide, f"主线 {sorted(MAIN).index(i)+1}/13", TEAL)
        elif i in BACKUP:
            add_badge(slide, "备用", MUTED)

    # notes trimmed
    for i, slide in enumerate(prs.slides, 1):
        if i in NOTES:
            suffix = " 数字口径：FINAL_RESULTS_SUMMARY；证据：reports/evidence。"
            slide.notes_slide.notes_text_frame.text = NOTES[i] + suffix

    set_min_font(prs)
    # key evidence pages: 9pt floor
    for idx in (4, 9):
        slide = prs.slides[idx - 1]
        for sh in slide.shapes:
            if sh.has_text_frame:
                for para in sh.text_frame.paragraphs:
                    for run in para.runs:
                        if run.font.size is not None and run.font.size.pt < 9:
                            run.font.size = Pt(9)
            if sh.has_table:
                for row in sh.table.rows:
                    for cell in row.cells:
                        for para in cell.text_frame.paragraphs:
                            for run in para.runs:
                                if run.font.size is not None and run.font.size.pt < 9:
                                    run.font.size = Pt(9)
    # footers: 20 total slides
    for slide in prs.slides:
        for sh in slide.shapes:
            if sh.has_text_frame and sh.text.strip().endswith("/ 18"):
                sh.text_frame.text = sh.text.replace("/ 18", "/ 20")
                for para in sh.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.size = Pt(9)
    # terminology: targeted primary contrasts (including table cells)
    for i, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if sh.has_text_frame and "2seed" in sh.text:
                sh.text_frame.text = sh.text.replace("2seed", "2 seed")
            if sh.has_text_frame and i in (8, 9, 17) and "DAPO vs GRPO" in sh.text:
                sh.text_frame.text = sh.text.replace("DAPO vs GRPO", "GRPO − DAPO")
            if sh.has_table:
                for row in sh.table.rows:
                    for cell in row.cells:
                        for para in cell.text_frame.paragraphs:
                            for run in para.runs:
                                if "2seed" in run.text:
                                    run.text = run.text.replace("2seed", "2 seed")
                                if i in (8, 9, 17) and "DAPO vs GRPO" in run.text:
                                    run.text = run.text.replace("DAPO vs GRPO", "GRPO − DAPO")

    # appendices
    def blank():
        return prs.slides.add_slide(prs.slide_layouts[6])

    # A1 full attribution
    s = blank()
    add_textbox(s, 0.62, 0.48, 12.0, 0.26, "附录 A1 · E PRIMARY", 8.5, True, TEAL)
    add_textbox(s, 0.62, 0.80, 12.0, 0.62, "完整 E primary 归因表", 22, True, INK)
    add_textbox(s, 0.62, 1.40, 12.0, 0.36,
                "结论｜主 deck 只放 6 行；这里保留 11 字段，供追问时展开。", 10.8, False, TEAL)
    rows = [
        ("归因字段", "内容"),
        ("出发点/假设", "DAPO 四机制在 0.6B + B_band + 250 步下应优于 GRPO"),
        ("自变量", "DAPO recipe（四机制全开，KL=0）vs GRPO（KL=0.02）"),
        ("对照", "GRPO 2 seed；SFT A2 锚点；BC/DPO/KL0/DS control 单 seed 辅助"),
        ("数据/评测", "D-EVAL-TEST-E 2,519 题，benchmark-macro pass@1，2 seed"),
        ("判定标准", "Δ ≥ MDE 1.5pp 且 paired bootstrap 95% CI 不含 0"),
        ("结果", "DAPO 40.84 / GRPO 40.62 / SFT 39.65；Δ=GRPO−DAPO -0.22pp（DAPO 高 0.22pp）"),
        ("直接原因", "CI 跨 0；|Δ| < MDE；0.22pp 约 MDE 的 1/7"),
        ("竞争解释", "250 步 / B_band→E 迁移 / 0.6B 容量 / 机制 no-op / recipe 差异"),
        ("证据强度", "强：否定 >1.5pp 稳定大效应；弱：不能排除小效应"),
        ("不能说明什么", "不能写 DAPO 无效；不含 7B；不能归因单一原因"),
        ("决策含义", "不作上线候选；不追加 0.6B 同配方预算"),
    ]
    add_table(s, 0.62, 1.86, [2.05, 10.02], [0.30] + [0.32] * 11, rows, font=8.5, header_font=8.5)
    add_footer(s, 19, 20, True)

    # A2 LOO
    s = blank()
    add_textbox(s, 0.62, 0.48, 12.0, 0.26, "附录 A2 · DAPO LOO", 8.5, True, TEAL)
    add_textbox(s, 0.62, 0.80, 12.0, 0.62, "DAPO LOO：没有稳定可归因机制", 22, True, INK)
    add_textbox(s, 0.62, 1.40, 12.0, 0.36,
                "结论｜单 seed 诊断；no_token/no_ds 有方向性下降，但不能写机制显著。", 10.8, False, TEAL)
    rows = [
        ("Arm", "GSM8K", "MATH-500"),
        ("完整 DAPO s42（E 参考）", "63.31%", "34.80%"),
        ("no_ds", "61.71%", "32.20%"),
        ("no_clip_high", "62.32%", "34.40%"),
        ("no_token_level", "58.61%", "36.20%"),
        ("no_overlong", "63.99%", "35.20%"),
    ]
    add_table(s, 0.62, 1.90, [4.6, 1.8, 1.8], [0.34] + [0.44] * 5, rows, font=9.5, header_font=9.5)
    add_rect(s, 0.62, 4.90, 12.09, 1.30, RGBColor(0xFF, 0xFB, 0xEB), AMBER)
    add_textbox(s, 0.82, 4.98, 11.7, 1.10,
                "解读｜LOO MATH-500 与完整 DAPO 同量级（32.2–36.2 vs 34.8），不存在“MATH 异常大”。"
                "GSM8K 上 no_token -4.7pp、no_ds -1.6pp 是方向性；单 seed，不能写机制显著。"
                "RQ2 只能写“未观察到稳定可归因机制贡献”。", 10.2, False, INK2)
    add_rect(s, 9.45, 1.90, 3.15, 2.95, PANEL)
    add_textbox(s, 9.62, 2.02, 2.82, 0.24, "读法", 9, True, TEAL)
    add_textbox(s, 9.62, 2.30, 2.82, 2.35,
                "完整 DAPO 34.8 是 E_math500 的正确值；\n"
                "LOO 32.2–36.2 与其同量级。\n\n"
                "GSM8K 的 -4.7/-1.6 是单 seed 方向性，\n"
                "不能写成机制显著。", 8.5, False, INK2)
    add_footer(s, 20, 20, True)

    prs.save(PPT)
    print(f"saved {PPT}")
    print(f"slides={len(prs.slides)} notes={sum(len(s.notes_slide.notes_text_frame.text) for s in prs.slides)}")


if __name__ == "__main__":
    main()
