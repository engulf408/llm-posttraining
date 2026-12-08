"""Replace legacy dataset symbols with readable short dataset names.

Ordering is intentional: long phrases first, and BBAND/D1 before their generic forms
to avoid double replacement (RL-RL-BBAND).
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[3]
PPT = ROOT / "projects" / "project2-posttrain" / "reports" / "ppt_explainer" / "项目2_后训练项目全解_20261208.pptx"

REPL = [
    ("B_band held-out", "RL-BHOLDOUT"),
    ("B_band_holdout", "RL-BHOLDOUT"),
    ("E_math500", "MATH-500"),
    ("E_gsm8k", "GSM8K"),
    ("E_gsmsymbolic", "GSM-Symbolic"),
    ("E_livemathbench", "LiveMathBench"),
    ("E_business", "BIZ-EBUSINESS"),
    ("BBAND", "RL-BBAND"),
    ("B / B_band", "RL-B / RL-BBAND"),
    ("B_band", "RL-BBAND"),
    ("DPO pairs", "DPO-BBAND"),
    ("A 10,900", "SFT-A 10,900"),
    ("A 池", "SFT-A 池"),
    ("A 训", "SFT-A 训"),
    ("A 是", "SFT-A 是"),
    ("SFT 用 A", "SFT 用 SFT-A"),
    ("B 池", "RL-B 池"),
    ("B 全池", "RL-B 全池"),
    ("B 是", "RL-B 是"),
    ("D1 dev", "RL-D1 dev"),
    ("D1 gate", "RL-D1 gate"),
    ("D1 n=150", "RL-D1 n=150"),
    ("D1 early", "RL-D1 early"),
    ("D1 best", "RL-D1 best"),
    ("D1 只", "RL-D1 只"),
    ("C/D1", "SFT-C/RL-D1"),
    ("C / D1", "SFT-C / RL-D1"),
    ("gate / E", "gate / EVAL-E"),
    ("C dev", "SFT-C dev"),
    ("结果 · RL-BBAND", "结果 · RL-BHOLDOUT"),
    ("E primary", "EVAL-E primary"),
    ("E once", "EVAL-E once"),
    ("E 上", "EVAL-E 上"),
    ("E 只评", "EVAL-E 只评"),
    ("E 2,519", "EVAL-E 2,519"),
    ("E macro", "EVAL-E macro"),
    ("E 结论", "EVAL-E 结论"),
    ("E 不参与", "EVAL-E 不参与"),
    ("E 的题型", "EVAL-E 的题型"),
    ("E 的", "EVAL-E 的"),
    ("不是 E", "不是 EVAL-E"),
    ("full E", "full EVAL-E"),
    ("非 E", "非 EVAL-E"),
]


def replace_run(run):
    txt = run.text
    new = txt
    for a, b in REPL:
        if a in new:
            new = new.replace(a, b)
    if new != txt:
        run.text = new


def main():
    prs = Presentation(PPT)
    last = len(prs.slides)
    for si, slide in enumerate(prs.slides, 1):
        if si in (4, last):  # pipeline slide already uses short names; glossary appendix
            continue
        for sh in slide.shapes:
            if sh.has_text_frame:
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        replace_run(r)
            if sh.has_table:
                for row in sh.table.rows:
                    for cell in row.cells:
                        for p in cell.text_frame.paragraphs:
                            for r in p.runs:
                                replace_run(r)
                        if cell.text.strip() == "A":
                            cell.text = "SFT-A"
                        elif cell.text.strip() == "E":
                            cell.text = "EVAL-E"

    # S7 conclusion: keep it short after names are localized
    s7 = prs.slides[6]
    for sh in s7.shapes:
        if sh.has_text_frame and sh.text.startswith("SFT 用"):
            sh.text_frame.text = "SFT 用 SFT-A；RL 用 RL-BBAND；DPO 用 DPO-BBAND；EVAL-E 只评。"
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9.8)

    # S3 title shortened after replacements; legend maps short names to canonical.
    s3 = prs.slides[2]
    for sh in s3.shapes:
        if sh.has_text_frame and sh.text.startswith("数据全景"):
            sh.text_frame.text = "数据全景：四类 split 与 EVAL-E 只评一次"
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(21)

    box = s3.shapes.add_textbox(Inches(0.62), Inches(6.02), Inches(12.09), Inches(0.90))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = ("数据短名：SFT-A = D-SFT-TRAIN-A；RL-B = D-RL-TRAIN-B；"
              "RL-BBAND = D-RL-TRAIN-BBAND；DPO-BBAND = D-RL-PAIRS-BBAND；"
              "SFT-C = D-SFT-DEV-C；RL-D1 = D-RL-DEV-D1；"
              "EVAL-E = D-EVAL-TEST-E；RL-BHOLDOUT = D-RL-EVAL-BHOLDOUT。")
    r.font.name = "Microsoft YaHei"
    r.font.size = Pt(8.5)
    r.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
    prs.save(PPT)
    print("saved", PPT)


if __name__ == "__main__":
    main()
