"""Self-check the generated full-story deck against the FACT_LEDGER constraints."""
from __future__ import annotations

import json
import re
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu
from pptx.enum.shapes import MSO_SHAPE_TYPE

PROJ = Path(__file__).resolve().parents[1]
PPT = PROJ / "reports" / "ppt_full" / "项目2_后训练实验_完整版_20261208.pptx"
MD = PROJ / "reports" / "ppt_full" / "项目2_后训练实验_完整版_20261208.md"
OUT = PROJ / "reports" / "ppt_full" / "SELF_CHECK.md"
TOTAL = 18
EMU = 914400

EXPECTED_TABLES = {4: 1, 6: 1, 7: 1, 8: 1, 10: 2, 11: 1, 12: 1, 13: 3, 15: 1}
EXPECTED_TABLE_DIMS = {
    4: [(4, 4)], 6: [(8, 4)], 7: [(3, 6)], 8: [(7, 5)],
    10: [(8, 2), (4, 4)], 11: [(8, 2)], 12: [(4, 3)],
    13: [(4, 4), (4, 2), (4, 2)], 15: [(5, 2)],
}
EXPECTED_CHARTS = {10: 1, 12: 1}
EXPECTED_CHART = {
    10: {
        "categories": ["SFT", "BC", "DPO", "GRPO", "KL0", "DS", "DAPO"],
        "series": [39.65, 39.69, 40.26, 40.62, 40.63, 40.69, 40.84],
    },
    12: {
        "categories": ["GRPO − SFT", "DAPO − SFT"],
        "series": [[3.18, 5.63], [1.01, 1.28]],
    },
}
FORBIDDEN = ["TODO", "TBD", "undefined", "占位", "Lorem", "XXX", "SOTA", "显著提升", "首次", "突破", "领先", "K12", "业务", "abstention", "wrong-accept", "E_business", "coverage"]
CJK = re.compile(r"[\u4e00-\u9fff]")


def text_runs(shape):
    if shape.has_text_frame:
        for p in shape.text_frame.paragraphs:
            for r in p.runs:
                yield r


def main():
    issues = []
    lines = ["# SELF_CHECK — 项目 2 完整故事版", ""]
    if not PPT.exists():
        raise SystemExit(f"missing pptx: {PPT}")
    prs = Presentation(str(PPT))
    if len(prs.slides) != TOTAL:
        issues.append(f"slide_count={len(prs.slides)} != {TOTAL}")
    if abs(prs.slide_width / EMU - 13.333) > 0.01 or abs(prs.slide_height / EMU - 7.5) > 0.01:
        issues.append(f"slide_size={prs.slide_width/EMU:.3f}x{prs.slide_height/EMU:.3f}")

    all_text = []
    table_counts = {}
    chart_counts = {}
    notes_counts = []
    title_sizes = []
    titles_found = []
    body_min = []
    bullets = []
    margins = []

    for i, slide in enumerate(prs.slides, 1):
        title = None
        for sh in slide.shapes:
            if sh.name == "Title" and sh.has_text_frame:
                title = sh.text.strip()
                titles_found.append(title)
                for r in text_runs(sh):
                    if r.font.size:
                        title_sizes.append((i, r.font.size.pt))
            if sh.has_text_frame:
                all_text.append(sh.text)
            if sh.has_table:
                table_counts[i] = table_counts.get(i, 0) + 1
                for row in sh.table.rows:
                    if len(row.cells) < 1:
                        issues.append(f"s{i} table row has <1 cell")
                    for cell in row.cells:
                        all_text.append(cell.text)
                        for p in cell.text_frame.paragraphs:
                            for r in p.runs:
                                if r.font.size and r.font.size.pt < 11:
                                    issues.append(f"s{i} table font {r.font.size.pt} < 11: {cell.text[:20]}")
                                if r.font.size:
                                    table_counts.setdefault("font_min", 99)
                                    table_counts["font_min"] = min(table_counts["font_min"], r.font.size.pt)
            if sh.has_table:
                dims = (len(sh.table.rows), len(sh.table.columns))
                table_counts.setdefault("dims", [])
                table_counts["dims"].append((i, dims))
            if sh.has_chart:
                chart_counts[i] = chart_counts.get(i, 0) + 1
            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                issues.append(f"s{i} contains picture (not allowed for text)")
            # margins: skip full-bleed background and footer; footer ends at 7.0
            try:
                left = sh.left / EMU
                top = sh.top / EMU
                right = (sh.left + sh.width) / EMU
                bottom = (sh.top + sh.height) / EMU
            except TypeError:
                continue
            if sh.width >= prs.slide_width - 1000:
                continue
            if bottom > 7.001 or left < 0.499 or right > 12.834 or top < 0.499:
                margins.append((i, sh.name, round(left, 2), round(top, 2), round(right, 2), round(bottom, 2)))
            # body fonts: text boxes below lede and above footer
            if sh.has_text_frame and 1.85 <= top < 6.80 and sh.text.strip():
                for r in text_runs(sh):
                    if r.font.size:
                        body_min.append((i, r.font.size.pt, r.text[:30]))
            if sh.has_text_frame:
                for p in sh.text_frame.paragraphs:
                    t = p.text.strip()
                    if t.startswith("•"):
                        bullets.append((i, len(t) - 1, t))
        if not title:
            issues.append(f"s{i} empty title")
        n = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
        notes_counts.append((i, len(n), len(CJK.findall(n))))
        if not n:
            issues.append(f"s{i} empty notes")
        if len(CJK.findall(n)) < 60 or len(CJK.findall(n)) > 120:
            issues.append(f"s{i} note Chinese chars {len(CJK.findall(n))} outside 60-120")
        if "我" not in n:
            issues.append(f"s{i} notes missing first person")
        if i in EXPECTED_TABLES and table_counts.get(i, 0) != EXPECTED_TABLES[i]:
            issues.append(f"s{i} table count {table_counts.get(i,0)} != {EXPECTED_TABLES[i]}")
        if i in EXPECTED_CHARTS and chart_counts.get(i, 0) != EXPECTED_CHARTS[i]:
            issues.append(f"s{i} chart count {chart_counts.get(i,0)} != {EXPECTED_CHARTS[i]}")

    actual_dims = {}
    for i, dims in table_counts.get("dims", []):
        actual_dims.setdefault(i, []).append(dims)
    for i, expected in EXPECTED_TABLE_DIMS.items():
        if actual_dims.get(i) != expected:
            issues.append(f"s{i} table dims {actual_dims.get(i)} != {expected}")

    blob = "\n".join(all_text)
    for word in FORBIDDEN:
        if word in blob:
            issues.append(f"forbidden text {word}")
    for i, size in title_sizes:
        if size < 28:
            issues.append(f"s{i} title font {size} < 28")
    if any(s < 14 for _, s, _ in body_min):
        bad = [(i, s, t) for i, s, t in body_min if s < 14]
        issues.append(f"body font <14: {bad[:6]} (total {len(bad)})")
    for i, n, t in bullets:
        if n > 30:
            issues.append(f"s{i} bullet {n} chars >30: {t}")
    if len(bullets) > 5 * TOTAL:
        issues.append(f"bullets count {len(bullets)}")
    if margins:
        issues.append(f"margin violations: {margins[:8]} (total {len(margins)})")

    # charts
    for i, slide in enumerate(prs.slides, 1):
        if i not in EXPECTED_CHART:
            continue
        charts = [sh.chart for sh in slide.shapes if sh.has_chart]
        if len(charts) != 1:
            continue
        chart = charts[0]
        cats = [str(c) for c in chart.plots[0].categories]
        exp = EXPECTED_CHART[i]
        if cats != exp["categories"]:
            issues.append(f"s{i} chart categories {cats} != {exp['categories']}")
        vals = []
        for series in chart.plots[0].series:
            vals.append([round(float(v), 2) for v in series.values])
        if i == 10:
            if not vals or vals[0] != exp["series"]:
                issues.append(f"s{i} chart values {vals} != {exp['series']}")
        else:
            if vals != exp["series"]:
                issues.append(f"s{i} chart values {vals} != {exp['series']}")

    # markdown companion
    if not MD.exists():
        issues.append("markdown missing")
    else:
        md = MD.read_text(encoding="utf-8")
        if md.count("## ") < TOTAL:
            issues.append(f"markdown sections {md.count('## ')} < {TOTAL}")

    lines += [
        f"- slides: {len(prs.slides)}",
        f"- slide size: {prs.slide_width/EMU:.3f} x {prs.slide_height/EMU:.3f} in",
        f"- titles found: {len(titles_found)} / 18",
        f"- title font range: {min((s for _, s in title_sizes), default=0):.1f}–{max((s for _, s in title_sizes), default=0):.1f} pt",
        f"- body font min: {min((s for _, s, _ in body_min), default=0):.1f} pt",
        f"- table font min: {table_counts.get('font_min', 0):.1f} pt",
        f"- tables: {sum(v for k,v in table_counts.items() if isinstance(k,int))} total",
        f"- charts: {sum(chart_counts.values())} total",
        f"- bullets: {len(bullets)}; max chars: {max((n for _, n, _ in bullets), default=0)}",
        f"- notes Chinese chars: {notes_counts}",
        f"- issues: {len(issues)}",
        "",
    ]
    if issues:
        lines += ["## Issues", ""] + [f"- {x}" for x in issues]
    else:
        lines += ["## Issues", "", "- none"]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
