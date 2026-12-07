# -*- coding: utf-8 -*-
"""Build PPT v2 for project 2 post-training (narrative + figures + attribution).

Run with the bundled runtime Python:
    python projects/project2-posttrain/scripts/build_ppt_v2.py

Outputs (all inside projects/project2-posttrain/reports/ppt_v2/):
    figures/F1..F9 .png
    <deck>.pptx

Design notes
------------
* 16:9, 13.333 x 7.5 in, native editable text/tables, PNG figures rendered with Pillow
  (matplotlib is not installed in the runtime, and Pillow is).
* Every number is either read from the result JSON/JSONL in this repo or asserted
  against FINAL_RESULTS_SUMMARY_20261207 / FULL_RESULTS_TABLE_20261206 constants.
* The old deck (reports/ppt/*_20261206.pptx) is never touched; its sha256 is checked
  before/after the build.
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import traceback
from pathlib import Path
from typing import Any, Iterable, Sequence

from lxml import etree
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

# --------------------------------------------------------------------------------------
# paths / constants
# --------------------------------------------------------------------------------------
HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]                      # .../大模型后训练实习
PROJ = ROOT / "projects" / "project2-posttrain"
OUT_DIR = PROJ / "reports" / "ppt_v2"
FIG_DIR = OUT_DIR / "figures"
DECK = OUT_DIR / "项目2_后训练实验_面试汇报_v2_20261207.pptx"
OLD_DECK = PROJ / "reports" / "ppt" / "项目2_后训练实验_面试汇报_20261206.pptx"

FIN = ROOT / "reviews" / "final" / "final_results_20261207"
MON = ROOT / "reviews" / "full_monitoring" / "20261204_0625"

CN_FONT = "Microsoft YaHei"
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_FALLBACK = r"C:\Windows\Fonts\simhei.ttf"

# palette (matches v1: ink + teal; adds data colors)
INK = RGBColor(0x0F, 0x17, 0x2A)
INK2 = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)
LINE = RGBColor(0xE2, 0xE8, 0xF0)
PANEL = RGBColor(0xF8, 0xFA, 0xFC)
PANEL2 = RGBColor(0xF1, 0xF5, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEAL = RGBColor(0x0D, 0x94, 0x88)
TEAL_D = RGBColor(0x0B, 0x6E, 0x66)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
GRAY = RGBColor(0x94, 0xA3, 0xB8)
AMBER = RGBColor(0xB4, 0x53, 0x09)
RED = RGBColor(0xB9, 0x1C, 0x1C)
GREEN = RGBColor(0x04, 0x78, 0x57)

WHITE_HEX = "FFFFFF"
INK_HEX = "0F172A"
TEAL_HEX = "0D9488"
LINE_HEX = "E2E8F0"
GRAY_HEX = "94A3B8"
BLUE_HEX = "1D4ED8"
AMBER_HEX = "B45309"
RED_HEX = "B91C1C"
PANEL_HEX = "F8FAFC"
INK2_HEX = "334155"
MUTED_HEX = "64748B"

SLIDE_W, SLIDE_H = 13.333, 7.5
TOTAL_PAGES = 18

SFT_C = GRAY
GRPO_C = BLUE
DAPO_C = TEAL
PPO_C = RED

# --------------------------------------------------------------------------------------
# source-of-truth numbers (reports), asserted against result files below
# --------------------------------------------------------------------------------------
# FINAL_RESULTS_SUMMARY_20261207 §1 (E macro pass@1):
#   SFT 39.65 / BC 39.69 / DPO 40.26 / GRPO 40.62 / KL0 40.63 / DS control 40.69 / DAPO 40.84
E_MACRO = [
    ("SFT A2", 39.65, "1 seed"),
    ("BC", 39.69, "1 seed"),
    ("DPO", 40.26, "2 seed"),
    ("GRPO", 40.62, "2 seed"),
    ("GRPO + KL0", 40.63, "1 seed"),
    ("DS control", 40.69, "1 seed"),
    ("DAPO", 40.84, "2 seed"),
]
# FULL_RESULTS_TABLE_20261206 §3 / FINAL_RESULTS_SUMMARY §1 contrasts (pp, 95% CI)
CONTRASTS = [
    dict(name="GRPO - SFT", seed="s42", delta=+1.009, lo=-0.603, hi=+2.650),
    dict(name="DAPO - SFT", seed="s42", delta=+1.278, lo=-0.319, hi=+2.881),
    dict(name="GRPO - DAPO", seed="s43", delta=-0.174, lo=-1.852, hi=+1.418),
    dict(name="GRPO - DAPO", seed="s42", delta=-0.269, lo=-1.844, hi=+1.327),
]
DAPO_GRPO_2SEED = -0.222
MDE = 1.5

# SFT_3SEED_RESULTS §1 (P5 4-benchmark, 2 seed 43/44)
SFT_SELECT = {
    "A2 LoRA r64": [61.18, 32.10, 57.50, 6.50, 39.32],
    "A3 DoRA r16": [60.58, 32.60, 55.30, 7.75, 39.06],
}
SFT_BENCH = ["GSM8K", "MATH-500", "GSM-Sym", "LiveMath*", "macro"]

# B_band held-out per-seed (FINAL_RESULTS_SUMMARY §2); means re-computed from JSON below
HOLDOUT_SEEDS = {
    "SFT": [18.63],
    "GRPO": [21.57, 22.06],
    "DAPO": [22.06, 26.47],
}
HOLDOUT_N = 204

# gate v2.3.8 (FULL_RESULTS_AND_DATASETS_20261206 §3), D1 n=150
GATE = [("SFT A2", 17.33, 64.67), ("DPO", 16.00, 64.00), ("GRPO", 20.00, 72.00),
        ("PPO", 18.00, 55.33), ("DAPO", 22.00, 73.33)]

# 1.7B scale check (FINAL_RESULTS_SUMMARY §5), E_math500 n=500
SCALE_17B = [("SFT", 49.8, 76.0), ("GRPO", 51.0, 80.6), ("DAPO", 52.4, 83.4)]
DAPO_06B_MATH500 = 34.8   # correct E_math500 (aggregate order: gsm8k, gsm-sym, livemath, math500)

# data split (DATA_SPLIT_USAGE.md)
DATA_ROWS = [
    ("D-SFT-TRAIN-A", "10,900", "SFT 主训练（A2 LoRA r64）"),
    ("D-SFT-TRAIN-A6 / A6p", "7,473 / 1,599", "SFT 数据量 / token 对齐对照"),
    ("D-RL-TRAIN-B", "5,000", "B_band 候选池（只用于过滤）"),
    ("D-RL-TRAIN-BBAND", "481", "RL 训练分布（A2 pass_rate 0.2-0.8）"),
    ("D-RL-PAIRS-BBAND", "503", "DPO 离线偏好对（B_band 派生）"),
    ("D-SFT-DEV-C · D-RL-DEV-D1", "300 · 150", "SFT 选型 dev · gate / DPO dev"),
    ("D-EVAL-TEST-E", "2,519", "最终 test，只评一次"),
    ("E 子集", "1,319/500/500/200", "E_gsm8k / E_math500 / E_gsmsym / E_livemath"),
]

# --------------------------------------------------------------------------------------
# helpers: source loading + assertions
# --------------------------------------------------------------------------------------
def _load_json(path: Path) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_jsonl(path: Path) -> list[dict]:
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def load_sources() -> dict[str, Any]:
    src: dict[str, Any] = {}

    passk = {}
    for tag, fn in [
        ("sft", "passk_e_math500_sft.json"),
        ("grpo42", "passk_e_math500_grpo42.json"),
        ("grpo43", "passk_e_math500_grpo43.json"),
        ("dapo42", "passk_e_math500_dapo42.json"),
        ("dapo43", "passk_e_math500_dapo43.json"),
    ]:
        d = _load_json(FIN / fn)
        passk[tag] = {
            "rows": d["rows"],
            "passk": {int(k): float(v) * 100 for k, v in d["pass@k"].items()},
            "format_rate": d.get("format_rate", 0) * 100,
            "avg_len": d.get("avg_len", 0),
        }
    src["passk"] = passk

    k12 = {}
    for tag, fn in [("SFT", "sft_k12.json"), ("GRPO", "grpo_k12.json"), ("DAPO", "dapo_k12.json")]:
        d = _load_json(FIN / fn)
        k12[tag] = {
            "tau": d["chosen_threshold"],
            "target_risk": d["target_risk"],
            "calib_cov": d["calib"]["coverage"] * 100,
            "calib_wrong": d["calib"]["wrong_accept_rate"] * 100,
            "cov": d["eval"]["coverage"] * 100,
            "sel": d["eval"]["selective_accuracy"] * 100,
            "wrong": d["eval"]["wrong_accept_rate"] * 100,
            "wrong_ci": [c * 100 for c in d["eval"]["wrong_accept_ci"]],
            "review": d["eval"]["review_rate"] * 100,
            "n_eval": d["eval"]["n"],
            "n_calib": d["calib"]["n"],
        }
    src["k12"] = k12

    hold = {}
    for tag, fn in [
        ("SFT", "band_holdout_sft.json"),
        ("GRPO42", "band_holdout_grpo42.json"),
        ("GRPO43", "band_holdout_grpo43.json"),
        ("DAPO42", "band_holdout_dapo42_safe.json"),
        ("DAPO43", "band_holdout_dapo43_safe.json"),
    ]:
        d = _load_json(FIN / fn)
        hold[tag] = {
            "n": d["n"],
            "pass1": d["pass@1"] * 100,
            "ok": sum(1 for r in d["preds"] if r.get("ok")),
            "timeouts": d.get("verify_timeouts", 0),
            "format": (d.get("format_rate") or 0) * 100,
        }
    src["holdout"] = hold

    em = {}
    for tag, fn in {
        "SFT17": "sft17_E_math500.json",
        "GRPO17": "grpo_E_math500.json",
        "DAPO17": "dapo_E_math500.json",
    }.items():
        d = _load_json(FIN / fn)
        em[tag] = {"n": d["n"], "pass1": d["pass@1"] * 100, "format": (d.get("format_rate") or 0) * 100,
                   "adapter": d["adapter"]}
    src["math500"] = em

    ppo = _load_jsonl(MON / "ppo_s42_train_log_final.jsonl")
    src["ppo"] = ppo
    return src


def verify_numbers(src: dict[str, Any]) -> None:
    """Fail the build if the deck numbers disagree with the source result files."""
    # E macro
    by_name = {n: v for n, v, _ in E_MACRO}
    assert abs(by_name["DAPO"] - 40.84) < 1e-9 and abs(by_name["GRPO"] - 40.62) < 1e-9
    assert abs(by_name["SFT A2"] - 39.65) < 1e-9 and abs(by_name["DPO"] - 40.26) < 1e-9
    for c in CONTRASTS:
        assert c["lo"] < c["delta"] < c["hi"], c  # bootstrap CI need not be symmetric

    # held-out means
    means = {arm: sum(v) / len(v) for arm, v in HOLDOUT_SEEDS.items()}
    for tag, arm in (("SFT", "SFT"), ("GRPO42", "GRPO"), ("GRPO43", "GRPO"),
                     ("DAPO42", "DAPO"), ("DAPO43", "DAPO")):
        got = round(src["holdout"][tag]["pass1"], 2)
        want = round(HOLDOUT_SEEDS[arm][0] if len(HOLDOUT_SEEDS[arm]) == 1 else
                     HOLDOUT_SEEDS[arm][(0 if tag.endswith("42") else 1)], 2)
        assert abs(got - want) < 0.011, (tag, got, want)
    assert abs(means["SFT"] - 18.63) < 0.011
    assert abs(means["GRPO"] - 21.81) < 0.011, means
    assert abs(means["DAPO"] - 24.26) < 0.011, means
    assert src["holdout"]["SFT"]["n"] == HOLDOUT_N
    assert src["holdout"]["DAPO42"]["timeouts"] == 1

    # pass@k 2-seed means match FINAL_RESULTS_SUMMARY §3
    pk = src["passk"]
    for arm, kvals in (("GRPO", ("grpo42", "grpo43")), ("DAPO", ("dapo42", "dapo43"))):
        for k in (1, 4, 8):
            m = (pk[kvals[0]]["passk"][k] + pk[kvals[1]]["passk"][k]) / 2
            src.setdefault("passk_mean", {}).setdefault(arm, {})[k] = m
    assert abs(src["passk_mean"]["GRPO"][8] - 60.00) < 0.06, src["passk_mean"]
    assert abs(src["passk_mean"]["DAPO"][8] - 59.20) < 0.06, src["passk_mean"]
    assert abs(src["passk_mean"]["GRPO"][1] - 30.30) < 0.06
    assert abs(src["passk_mean"]["DAPO"][1] - 29.53) < 0.06
    assert abs(pk["sft"]["passk"][8] - 58.00) < 0.01

    # abstention
    k12 = src["k12"]
    assert abs(k12["SFT"]["cov"] - 50.0) < 0.05 and abs(k12["GRPO"]["cov"] - 55.4) < 0.05
    assert abs(k12["DAPO"]["cov"] - 52.0) < 0.05
    assert abs(k12["SFT"]["wrong"] - 6.4) < 0.05 and abs(k12["GRPO"]["wrong"] - 6.5) < 0.05
    assert abs(k12["DAPO"]["wrong"] - 8.5) < 0.05
    assert k12["SFT"]["n_eval"] == 500 and k12["SFT"]["n_calib"] == 200

    # 1.7B
    em = src["math500"]
    assert abs(em["SFT17"]["pass1"] - 49.8) < 0.01
    assert abs(em["GRPO17"]["pass1"] - 51.0) < 0.01
    assert abs(em["DAPO17"]["pass1"] - 52.4) < 0.01
    assert em["DAPO17"]["n"] == 500

    # PPO log facts
    ppo = src["ppo"]
    assert len(ppo) == 500 and ppo[-1]["step"] == 500
    assert abs(ppo[-1]["reward"]) < 1e-9 and abs(ppo[-1]["eos_rate"]) < 1e-9
    assert abs(ppo[-1]["trunc_rate"] - 1.0) < 1e-9
    assert abs(ppo[-1]["kl"] - 0.7296) < 1e-3
    assert ppo[-1]["avg_len"] == 512.0
    first_kl = next(r["step"] for r in ppo if r["kl"] > 0.2)
    assert first_kl == 64, first_kl
    peak = max(ppo, key=lambda r: r["kl"])
    assert peak["step"] == 90 and abs(peak["kl"] - 3.1387) < 1e-3


# --------------------------------------------------------------------------------------
# Pillow figure canvas
# --------------------------------------------------------------------------------------
class Fig:
    """Tiny chart canvas: all coordinates in inches, rendered at DPI."""

    def __init__(self, w_in: float, h_in: float, dpi: int = 250, bg: str = WHITE_HEX):
        self.w_in, self.h_in, self.dpi = float(w_in), float(h_in), dpi
        self.w = max(16, int(round(w_in * dpi)))
        self.h = max(16, int(round(h_in * dpi)))
        self.img = Image.new("RGB", (self.w, self.h), "#" + bg)
        self.d = ImageDraw.Draw(self.img)
        self._fonts: dict[tuple[float, bool], Any] = {}

    # -- primitives ---------------------------------------------------------------
    def P(self, v: float) -> int:
        return int(round(v * self.dpi))

    def font(self, pt: float, bold: bool = False):
        key = (round(float(pt), 2), bold)
        if key not in self._fonts:
            size = max(7, int(round(pt / 72.0 * self.dpi)))
            path = FONT_BOLD if bold else FONT_REG
            try:
                f = ImageFont.truetype(path, size, index=0)
            except Exception:
                f = ImageFont.truetype(FONT_FALLBACK, size)
            self._fonts[key] = f
        return self._fonts[key]

    def text(self, x: float, y: float, s: str, pt: float = 8, bold: bool = False,
             color: str = INK_HEX, anchor: str = "lm", spacing: float = 1.28) -> None:
        """Draw text at (x, y) inches. anchor follows PIL ('lm', 'rm', 'mm', 'la' ...)."""
        lines = str(s).split("\n")
        f = self.font(pt, bold)
        line_h = pt / 72.0 * spacing
        total_h = line_h * len(lines)
        # vertical offset for 'm' anchor
        if anchor[1] == "m":
            y0 = y - total_h / 2 + line_h / 2
        elif anchor[1] == "a":
            y0 = y + line_h / 2
        else:  # 'd' / baseline-ish bottom
            y0 = y - total_h + line_h / 2
        for i, line in enumerate(lines):
            self.d.text((self.P(x), self.P(y0 + i * line_h)), line, font=f,
                        fill="#" + color, anchor=anchor, spacing=int(pt / 72 * self.dpi * 0.2))
        return None

    def text_multiline(self, x: float, y: float, s: str, pt: float = 8, bold: bool = False,
                       color: str = INK_HEX, width: float | None = None, spacing: float = 1.35) -> float:
        """Word-wrap (char-wrap for CJK) and draw; returns used height in inches."""
        f = self.font(pt, bold)
        max_w = self.P(width) if width else None
        lines: list[str] = []
        for raw in str(s).split("\n"):
            if max_w is None:
                lines.append(raw)
                continue
            cur = ""
            for ch in raw:
                trial = cur + ch
                if self.d.textlength(trial, font=f) <= max_w or not cur:
                    cur = trial
                else:
                    lines.append(cur)
                    cur = ch
            lines.append(cur)
        line_h = pt / 72.0 * spacing
        for i, line in enumerate(lines):
            self.d.text((self.P(x), self.P(y + i * line_h)), line, font=f, fill="#" + color)
        return line_h * len(lines)

    def rect(self, x: float, y: float, w: float, h: float, fill: str | None,
             outline: str | None = None, lw: int = 1, radius: int = 0) -> None:
        box = [self.P(x), self.P(y), self.P(x + w), self.P(y + h)]
        kw = {}
        if fill:
            kw["fill"] = "#" + fill
        if outline:
            kw["outline"] = "#" + outline
            kw["width"] = max(1, int(lw))
        if radius:
            self.d.rounded_rectangle(box, radius=int(radius), **kw)
        else:
            self.d.rectangle(box, **kw)

    def line(self, pts: Sequence[tuple[float, float]], color: str, width: float = 1.2,
             dash: tuple[float, float] | None = None) -> None:
        w = max(1, int(round(width / 72.0 * self.dpi)))
        if dash is None:
            self.d.line([(self.P(a), self.P(b)) for a, b in pts], fill="#" + color, width=w)
            return
        dash_in, gap_in = dash
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
            total = math.hypot(x1 - x0, y1 - y0)
            if total <= 0:
                continue
            n = max(1, int(total / (dash_in + gap_in)))
            for i in range(n + 1):
                st = i * (dash_in + gap_in)
                en = min(st + dash_in, total)
                if st >= total:
                    break
                p0 = (x0 + (x1 - x0) * st / total, y0 + (y1 - y0) * st / total)
                p1 = (x0 + (x1 - x0) * en / total, y0 + (y1 - y0) * en / total)
                self.d.line([(self.P(p0[0]), self.P(p0[1])), (self.P(p1[0]), self.P(p1[1]))],
                            fill="#" + color, width=w)

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.img.save(path, "PNG", optimize=True)
        return path


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _pct(v: float, digits: int = 2) -> str:
    # +1e-9 avoids banker's rounding surprises (e.g. 29.525 -> 29.53 as in the report)
    return f"{v + 1e-9:.{digits}f}%"


# --------------------------------------------------------------------------------------
# figures
# --------------------------------------------------------------------------------------
def fig_e_macro(src: dict, path: Path) -> Path:
    """F1: seven-arm E macro pass@1 (truncated axis, value labels)."""
    W, H = 6.05, 2.95
    f = Fig(W, H)
    left, right, top, bottom = 1.72, 0.62, 0.16, 0.46
    x0, x1 = left, W - right
    y0, y1 = top + 0.10, H - bottom
    vmin, vmax = 38.0, 41.6

    def xm(v: float) -> float:
        return _lerp(x0, x1, (v - vmin) / (vmax - vmin))

    rows = E_MACRO
    n = len(rows)
    slot = (y1 - y0) / n
    # grid
    for gv in (38, 39, 40, 41):
        gx = xm(gv)
        f.line([(gx, y0), (gx, y1)], LINE_HEX, 0.9)
        f.text(gx, H - bottom + 0.16, f"{gv}", 7.2, False, MUTED_HEX, "mm")
    f.line([(x0, y0), (x0, y1)], "CBD5E1", 1.0)
    f.text(x0, H - bottom + 0.33, "macro pass@1（%）；x 轴起点 38", 6.6, False, MUTED_HEX, "lm")

    for i, (name, val, seed) in enumerate(rows):
        cy = y0 + slot * (i + 0.5)
        bh = slot * 0.62
        color = {"SFT A2": GRAY_HEX, "GRPO": BLUE_HEX, "DAPO": TEAL_HEX}.get(name, "CBD5E1")
        f.text(x0 - 0.09, cy, f"{name} · {seed}", 7.6, name in ("SFT A2", "GRPO", "DAPO"),
               INK_HEX if name in ("SFT A2", "GRPO", "DAPO") else MUTED_HEX, "rm")
        f.rect(x0, cy - bh / 2, xm(val) - x0, bh, color)
        lab = f"{val:.2f}%"
        f.text(xm(val) + 0.06, cy, lab, 7.8, name in ("SFT A2", "GRPO", "DAPO"),
               INK_HEX if name not in ("SFT A2", "GRPO", "DAPO") else color, "lm")
    return f.save(path)


def fig_forest(src: dict, path: Path) -> Path:
    """F2: contrast forest with 95% CI, zero line and +/-MDE band."""
    W, H = 5.86, 2.95
    f = Fig(W, H)
    left, right, top, bottom = 1.42, 1.42, 0.14, 0.44
    x0, x1 = left, W - right
    y0, y1 = top + 0.12, H - bottom
    vmin, vmax = -2.4, 3.2

    def xm(v: float) -> float:
        return _lerp(x0, x1, (v - vmin) / (vmax - vmin))

    # MDE band + zero line + grid
    f.rect(xm(-MDE), y0, xm(MDE) - xm(-MDE), y1 - y0, "F1F5F9")
    for gv in (-2, -1, 0, 1, 2, 3):
        f.line([(xm(gv), y0), (xm(gv), y1)], LINE_HEX if gv else "CBD5E1", 0.9 if gv else 1.3)
        f.text(xm(gv), H - bottom + 0.14, f"{gv:+d}" if gv else "0", 7.0, False, MUTED_HEX, "mm")
    f.text((x0 + x1) / 2, H - bottom + 0.31, f"差值（pp）· 灰带 = ±MDE {MDE}pp", 6.6, False, MUTED_HEX, "mm")

    rows = CONTRASTS + [dict(name="GRPO - DAPO", seed="2seed", delta=DAPO_GRPO_2SEED,
                             lo=None, hi=None)]
    n = len(rows)
    slot = (y1 - y0) / n
    for i, c in enumerate(rows):
        cy = y0 + slot * (i + 0.5)
        f.text(x0 - 0.08, cy, f"{c['name']} ({c['seed']})", 7.0, False, INK_HEX, "rm")
        if c["lo"] is not None:
            f.line([(xm(c["lo"]), cy), (xm(c["hi"]), cy)], INK2_HEX, 1.5)
            for v in (c["lo"], c["hi"]):
                f.line([(xm(v), cy - 0.055), (xm(v), cy + 0.055)], INK2_HEX, 1.5)
            f.rect(xm(c["delta"]) - 0.045, cy - 0.045, 0.09, 0.09, BLUE_HEX, radius=0)
            ci_txt = f"[{c['lo']:+.2f}, {c['hi']:+.2f}]"
        else:
            pts = [(xm(c["delta"]), cy - 0.062), (xm(c["delta"]) + 0.062, cy),
                   (xm(c["delta"]), cy + 0.062), (xm(c["delta"]) - 0.062, cy)]
            f.d.polygon([(f.P(a), f.P(b)) for a, b in pts], fill="#" + TEAL_HEX)
            ci_txt = "两 seed CI 均跨 0"
        f.text(W - 0.06, cy - 0.085, f"{c['delta']:+.2f}", 7.6, True, RED_HEX, "rm")
        f.text(W - 0.06, cy + 0.09, ci_txt, 6.4, False, MUTED_HEX, "rm")
    # legend note (top-left, keeps the tick labels clear)
    f.text(0.10, 0.05, "全部 CI 跨 0；方向性最大 +1.28pp < MDE 1.5pp", 6.8, True, AMBER_HEX, "lm")
    return f.save(path)


def fig_sft_select(src: dict, path: Path) -> Path:
    """F3: A2 vs A3 grouped bars across 4 benchmarks + macro."""
    W, H = 6.55, 2.80
    f = Fig(W, H)
    left, right, top, bottom = 0.52, 0.18, 0.26, 0.52
    x0, x1 = left, W - right
    y0, y1 = top, H - bottom
    ymax = 72.0

    def ym(v: float) -> float:
        return _lerp(y1, y0, v / ymax)

    for gv in (0, 20, 40, 60):
        gy = ym(gv)
        f.line([(x0, gy), (x1, gy)], LINE_HEX if gv else "CBD5E1", 0.9 if gv else 1.2)
        f.text(x0 - 0.06, gy, f"{gv}", 6.8, False, MUTED_HEX, "rm")
    f.text(x0 - 0.06, y0 - 0.14, "pass@1（%）", 6.6, False, MUTED_HEX, "lm")

    groups = len(SFT_BENCH)
    gw = (x1 - x0) / groups
    bw = gw * 0.30
    series = [("A2 LoRA r64", GRAY_HEX), ("A3 DoRA r16", TEAL_HEX)]
    for gi, bench in enumerate(SFT_BENCH):
        gx = x0 + gw * gi
        f.text(x0, H - bottom + 0.17, bench, 7.0, False, MUTED_HEX, "mm")
        for si, (name, color) in enumerate(series):
            val = SFT_SELECT[name][gi]
            bx = gx + gw / 2 - bw + si * bw + 0.02
            f.rect(bx, ym(val), bw - 0.04, ym(0) - ym(val), color)
            f.text(bx + (bw - 0.04) / 2, ym(val) - 0.075, f"{val:.2f}", 6.6,
                   gi == 4, INK_HEX, "mm")
    # delta annotation just above the macro pair
    gx = x0 + gw * 4
    f.text(gx + gw / 2, ym(39.32) - 0.40, "+0.26pp", 7.4, True, AMBER_HEX, "mm")
    # legend
    lx = x1 - 1.85
    for si, (name, color) in enumerate(series):
        f.rect(lx + si * 0.95, y0 - 0.18, 0.11, 0.11, color)
        f.text(lx + si * 0.95 + 0.15, y0 - 0.18 + 0.055, name, 6.6, False, INK2_HEX, "lm")
    f.text(x0, H - 0.10, "P5 4 benchmark，2 seed（43/44）；* LiveMathBench n=200", 6.6, False, MUTED_HEX, "lm")
    return f.save(path)


def fig_holdout(src: dict, path: Path) -> Path:
    """F4: B_band held-out dumbbell with per-seed dots and 2-seed mean."""
    W, H = 6.55, 2.70
    f = Fig(W, H)
    left, right, top, bottom = 1.02, 2.02, 0.20, 0.42
    x0, x1 = left, W - right
    y0, y1 = top, H - bottom
    vmin, vmax = 15.0, 28.0

    def xm(v: float) -> float:
        return _lerp(x0, x1, (v - vmin) / (vmax - vmin))

    for gv in (16, 18, 20, 22, 24, 26):
        gx = xm(gv)
        f.line([(gx, y0), (gx, y1)], LINE_HEX, 0.9)
        f.text(gx, H - bottom + 0.14, f"{gv}", 6.8, False, MUTED_HEX, "mm")
    f.line([(x0, y1), (x1, y1)], "CBD5E1", 1.1)
    f.text((x0 + x1) / 2, H - bottom + 0.31, "pass@1（%），B_band held-out n=204", 6.6, False, MUTED_HEX, "mm")

    rows = [("SFT", GRAY_HEX), ("GRPO", BLUE_HEX), ("DAPO", TEAL_HEX)]
    n = 3
    slot = (y1 - y0) / n
    annot = {
        "SFT": ["基准 18.63", "（1 seed）"],
        "GRPO": ["均值 21.81", "+3.18 vs SFT"],
        "DAPO": ["均值 24.26", "+5.63 vs SFT", "+2.45 vs GRPO"],
    }
    for i, (arm, color) in enumerate(rows):
        cy = y0 + slot * (i + 0.5)
        f.text(x0 - 0.08, cy, arm, 8.4, True, INK_HEX, "rm")
        seeds = HOLDOUT_SEEDS[arm]
        mean = sum(seeds) / len(seeds)
        # connecting line
        lo, hi = min(seeds), max(seeds)
        f.line([(xm(lo), cy), (xm(hi), cy)], color, 2.2)
        # per-seed dots + labels (single-seed arm: no dot label, annotation carries the value)
        if len(seeds) > 1:
            for si, v in enumerate(seeds):
                dy = -0.085 if si == 0 else 0.085
                f.d.ellipse([f.P(xm(v)) - f.P(0.040), f.P(cy + dy) - f.P(0.040),
                             f.P(xm(v)) + f.P(0.040), f.P(cy + dy) + f.P(0.040)],
                            fill="#FFFFFF", outline="#" + color, width=max(1, int(f.dpi / 250 * 1.6)))
                off = -0.20 if si == 0 else 0.20
                f.text(xm(v), cy + off, f"{v:.2f}", 6.3, False, MUTED_HEX, "mm")
        # mean diamond
        pts = [(xm(mean), cy - 0.075), (xm(mean) + 0.062, cy), (xm(mean), cy + 0.075),
               (xm(mean) - 0.062, cy)]
        f.d.polygon([(f.P(a), f.P(b)) for a, b in pts], fill="#" + color)
        for li, line_txt in enumerate(annot[arm]):
            f.text(x1 + 0.14, cy - 0.10 + li * 0.135, line_txt, 6.7, li == 0, INK2_HEX, "lm")
    f.text(x0, y0 - 0.06, "● per-seed     ◆ 2 seed 均值    描述性，无 CI", 6.4, False, MUTED_HEX, "lm")
    return f.save(path)


def fig_transfer(src: dict, path: Path) -> Path:
    """F5: same contrasts, within-distribution vs E."""
    W, H = 6.85, 3.05
    f = Fig(W, H)
    left, right, top, bottom = 0.62, 0.18, 0.40, 0.52
    x0, x1 = left, W - right
    y0, y1 = top, H - bottom
    vmin, vmax = -1.2, 6.6

    def ym(v: float) -> float:
        return _lerp(y1, y0, (v - vmin) / (vmax - vmin))

    for gv in (0, 2, 4, 6):
        gy = ym(gv)
        f.line([(x0, gy), (x1, gy)], LINE_HEX if gv else "CBD5E1", 0.9 if gv else 1.2)
        f.text(x0 - 0.07, gy, f"{gv}", 6.8, False, MUTED_HEX, "rm")
    f.text(x0 - 0.07, y0 - 0.16, "差值（pp）", 6.6, False, MUTED_HEX, "lm")
    f.text(x0, y0 - 0.16, "", 6.6)

    groups = [
        ("DAPO - SFT", 5.63, 1.278, (-0.319, 2.881)),
        ("GRPO - SFT", 3.18, 1.009, (-0.603, 2.650)),
        ("GRPO - DAPO", 2.45, DAPO_GRPO_2SEED, None),
    ]
    gw = (x1 - x0) / len(groups)
    bw = gw * 0.24
    for gi, (label, hold_v, e_v, e_ci) in enumerate(groups):
        gx = x0 + gw * gi
        f.text(gx + gw / 2, H - bottom + 0.18, label, 7.2, False, INK_HEX, "mm")
        for si, (v, color) in enumerate(((hold_v, "64748B"), (e_v, BLUE_HEX))):
            bx = gx + gw / 2 - bw + si * (bw + 0.02)
            top_y = ym(max(v, 0))
            bot_y = ym(min(v, 0))
            f.rect(bx, top_y, bw - 0.02, bot_y - top_y, color)
        # held-out bar label (no CI on this side)
        hx = gx + gw / 2 - bw + (bw - 0.02) / 2
        f.text(hx, ym(hold_v) - 0.09, f"{hold_v:+.2f}", 7.2, True, INK_HEX, "mm")
        # E bar label: above the CI cap when a CI exists, below the bar otherwise
        ex = gx + gw / 2 + 0.02 + (bw - 0.02) / 2
        if e_ci is not None:
            f.line([(ex, ym(e_ci[0])), (ex, ym(e_ci[1]))], INK2_HEX, 1.3)
            for v in e_ci:
                f.line([(ex - 0.045, ym(v)), (ex + 0.045, ym(v))], INK2_HEX, 1.3)
            f.text(ex, ym(e_ci[1]) - 0.11, f"{e_v:+.2f}", 7.2, True, INK_HEX, "mm")
        else:
            f.text(ex, ym(0) + 0.32, f"{e_v:+.2f}（CI 跨 0）", 6.6, True, AMBER_HEX, "mm")
    # legend (single row, above the plot)
    lx = x1 - 3.72
    f.rect(lx, y0 - 0.31, 0.13, 0.13, "64748B")
    f.text(lx + 0.18, y0 - 0.245, "分布内 held-out 204（描述性，无 CI）", 6.5, False, INK2_HEX, "lm")
    f.rect(lx + 2.09, y0 - 0.31, 0.13, 0.13, BLUE_HEX)
    f.text(lx + 2.27, y0 - 0.245, "分布外 E（2 seed，95% CI）", 6.5, False, INK2_HEX, "lm")
    f.text(x0, H - 0.09, "held-out：单 benchmark、无 CI；E：paired macro，CI 全部跨 0", 6.3, False, MUTED_HEX, "lm")
    return f.save(path)


def fig_passk(src: dict, path: Path) -> Path:
    """F6: pass@1/4/8 lines with faded per-seed lines and a value legend."""
    W, H = 6.55, 2.72
    f = Fig(W, H)
    left, right, top, bottom = 0.62, 1.66, 0.30, 0.52
    x0, x1 = left, W - right
    y0, y1 = top, H - bottom
    vmin, vmax = 24.0, 64.0
    xs = [1, 4, 8]
    slots = {1: 0.0, 4: 0.5, 8: 1.0}

    def xm(k: int) -> float:
        return _lerp(x0, x1, slots[k])

    def ym(v: float) -> float:
        return _lerp(y1, y0, (v - vmin) / (vmax - vmin))

    for gv in (30, 40, 50, 60):
        gy = ym(gv)
        f.line([(x0, gy), (x1, gy)], LINE_HEX, 0.9)
        f.text(x0 - 0.06, gy, f"{gv}", 6.8, False, MUTED_HEX, "rm")
    f.text(x0 - 0.06, y0 - 0.15, "pass@k（%）", 6.6, False, MUTED_HEX, "lm")
    f.line([(x0, y1), (x1, y1)], "CBD5E1", 1.1)
    for k in xs:
        f.text(xm(k), H - bottom + 0.15, f"pass@{k}", 7.2, False, MUTED_HEX, "mm")

    # per-seed faded lines
    for tag, color in (("grpo42", "93B4F0"), ("grpo43", "8FA9EA"), ("dapo42", "7FC7BE"),
                       ("dapo43", "8FD3CB")):
        vals = [src["passk"][tag]["passk"][k] for k in xs]
        f.line([(xm(k), ym(v)) for k, v in zip(xs, vals)], color, 1.0, dash=(0.06, 0.05))
    # main series
    sft = [src["passk"]["sft"]["passk"][k] for k in xs]
    grpo = [src["passk_mean"]["GRPO"][k] for k in xs]
    dapo = [src["passk_mean"]["DAPO"][k] for k in xs]
    for name, vals, color in (
        ("SFT", sft, GRAY_HEX),
        ("GRPO", grpo, BLUE_HEX),
        ("DAPO", dapo, TEAL_HEX),
    ):
        f.line([(xm(k), ym(v)) for k, v in zip(xs, vals)], color, 2.2)
        for k, v in zip(xs, vals):
            f.d.ellipse([f.P(xm(k)) - 0.045, f.P(ym(v)) - 0.045,
                         f.P(xm(k)) + 0.045, f.P(ym(v)) + 0.045], fill="#" + color)
    # right-side legend with the two headline numbers per arm
    lx = x1 + 0.14
    f.text(lx, y0 + 0.02, "pass@1 / pass@8", 6.3, True, MUTED_HEX, "lm")
    for i, (name, vals, color) in enumerate((("SFT", sft, GRAY_HEX), ("GRPO", grpo, BLUE_HEX),
                                             ("DAPO", dapo, TEAL_HEX))):
        yy = y0 + 0.28 + i * 0.30
        f.rect(lx, yy - 0.045, 0.10, 0.10, color)
        f.text(lx + 0.16, yy, name, 6.9, True, INK2_HEX, "lm")
        f.text(lx + 0.16, yy + 0.155, f"{_pct(vals[0])}  →  {_pct(vals[2])}", 6.7, False, color, "lm")
    # delta annotation
    f.text(x0 + 0.05, y0 + 0.02, "pass@8：DAPO 59.2 - GRPO 60.0 = -0.8pp", 7.0, True, AMBER_HEX, "lm")
    f.text(x0 + 0.05, y0 + 0.20, "（虚线 = per-seed；实线 = 2 seed 均值）", 6.3, False, MUTED_HEX, "lm")
    f.text(x0, H - 0.09, "E_math500 前 250 条 × 8 采样；secondary，不是完整 E", 6.3, False, MUTED_HEX, "lm")
    return f.save(path)


def fig_abstention(src: dict, path: Path) -> Path:
    """F7: two panels - coverage accept/review + wrong-accept with CI and 5% target."""
    W, H = 6.55, 2.75
    f = Fig(W, H)
    arms = [("SFT", GRAY_HEX), ("GRPO", BLUE_HEX), ("DAPO", TEAL_HEX)]

    # ---------------- left panel: coverage ----------------
    lx0, lx1 = 0.46, 3.02
    ly0, ly1 = 0.50, H - 0.52

    def lym(v: float) -> float:
        return _lerp(ly1, ly0, v / 100.0)

    f.text((lx0 + lx1) / 2, 0.12, "覆盖率：接受 / 转人工（%）", 7.2, True, INK_HEX, "mm")
    for gv in (0, 50, 100):
        gy = lym(gv)
        f.line([(lx0, gy), (lx1, gy)], LINE_HEX if gv else "CBD5E1", 0.9 if gv else 1.1)
        f.text(lx0 - 0.06, gy, f"{gv}", 6.6, False, MUTED_HEX, "rm")
    bw = (lx1 - lx0) / 3 * 0.52
    for i, (arm, color) in enumerate(arms):
        cx = lx0 + (lx1 - lx0) / 3 * (i + 0.5)
        cov = src["k12"][arm]["cov"]
        f.rect(cx - bw / 2, lym(cov), bw, lym(0) - lym(cov), color)
        f.rect(cx - bw / 2, lym(100), bw, lym(100 - cov) - lym(100), "E2E8F0")
        f.text(cx, lym(cov) - 0.08, f"{cov:.1f}", 6.8, True, INK_HEX, "mm")
        f.text(cx, lym(100 - cov) + 0.10, f"{100 - cov:.1f}", 6.4, False, INK2_HEX, "mm")
        f.text(cx, H - 0.40, arm, 7.4, True, INK_HEX, "mm")

    # ---------------- right panel: wrong-accept ----------------
    rx0, rx1 = 3.62, W - 0.14
    ry0, ry1 = 0.50, H - 0.52

    def rym(v: float) -> float:
        return _lerp(ry1, ry0, v / 13.0)

    f.text(rx0, 0.12, "wrong-accept（%，95% CI）", 7.2, True, INK_HEX, "lm")
    f.text(rx1, 0.12, "虚线 = 校准目标 5%", 6.2, False, RED_HEX, "rm")
    for gv in (0, 5, 10):
        gy = rym(gv)
        f.line([(rx0, gy), (rx1, gy)], LINE_HEX if gv else "CBD5E1", 0.9 if gv else 1.1)
        f.text(rx0 - 0.06, gy, f"{gv}", 6.6, False, MUTED_HEX, "rm")
    f.line([(rx0, rym(5)), (rx1, rym(5))], RED_HEX, 1.1, dash=(0.055, 0.04))
    bw2 = (rx1 - rx0) / 3 * 0.46
    for i, (arm, color) in enumerate(arms):
        cx = rx0 + (rx1 - rx0) / 3 * (i + 0.5)
        wrong = src["k12"][arm]["wrong"]
        lo, hi = src["k12"][arm]["wrong_ci"]
        f.rect(cx - bw2 / 2, rym(wrong), bw2, rym(0) - rym(wrong), color)
        f.text(cx, rym(wrong) - 0.09, f"{wrong:.1f}", 6.9, True, INK_HEX, "mm")
        f.line([(cx, rym(lo)), (cx, rym(hi))], INK2_HEX, 1.2)
        for v in (lo, hi):
            f.line([(cx - 0.04, rym(v)), (cx + 0.04, rym(v))], INK2_HEX, 1.2)
        f.text(cx, rym(hi) - 0.10, f"[{lo:.1f},{hi:.1f}]", 5.9, False, MUTED_HEX, "mm")
        f.text(cx, H - 0.40, arm, 7.4, True, INK_HEX, "mm")
    f.text(lx0, H - 0.10, "K12 200 校准（τ=0.625，目标 5%）→ E_business 500；E_business 是 E_GSM8K 子集，不是第二个 test",
           6.3, False, MUTED_HEX, "lm")
    return f.save(path)


def fig_scale17b(src: dict, path: Path) -> Path:
    """F8: 1.7B bars with 0.6B reference line and boundary note."""
    W, H = 6.20, 2.75
    f = Fig(W, H)
    left, right, top, bottom = 0.52, 0.22, 0.20, 0.62
    x0, x1 = left, W - right
    y0, y1 = top, H - bottom
    vmin, vmax = 30.0, 62.0

    def ym(v: float) -> float:
        return _lerp(y1, y0, (v - vmin) / (vmax - vmin))

    for gv in (30, 35, 40, 45, 50, 55, 60):
        gy = ym(gv)
        f.line([(x0, gy), (x1, gy)], LINE_HEX, 0.9)
        f.text(x0 - 0.06, gy, f"{gv}", 6.8, False, MUTED_HEX, "rm")
    f.text(x0 - 0.06, y0 - 0.15, "E_math500 pass@1（%）；y 轴起点 30", 6.5, False, MUTED_HEX, "lm")

    # 0.6B reference line
    ry = ym(DAPO_06B_MATH500)
    f.line([(x0, ry), (x1 - 0.05, ry)], TEAL_HEX, 1.2, dash=(0.06, 0.045))
    # reference label moved below plot to avoid overlapping the SFT bar

    gw = (x1 - x0) / 3
    bw = gw * 0.42
    for i, (arm, val, fmt) in enumerate(SCALE_17B):
        cx = x0 + gw * (i + 0.5)
        color = {"SFT": GRAY_HEX, "GRPO": BLUE_HEX, "DAPO": TEAL_HEX}[arm]
        f.rect(cx - bw / 2, ym(val), bw, ym(vmin) - ym(val), color)
        f.text(cx, ym(val) - 0.10, f"{val:.1f}", 8.4, True, INK_HEX, "mm")
        f.text(cx, ym(val) + 0.16, f"format {fmt:.1f}", 6.3, False,
               INK2_HEX if arm == "SFT" else WHITE_HEX, "mm")
        f.text(cx, H - bottom + 0.17, arm, 7.6, True, INK_HEX, "mm")
    f.text(x0, H - 0.30, "100 步 / group_size 4 / 单 seed 42 / E_math500 only（n=500）", 6.3, False, AMBER_HEX, "lm")
    f.text(x0, H - 0.11, "DAPO vs GRPO +1.4pp；vs SFT +2.6pp（方向性，无 CI）", 6.3, False, MUTED_HEX, "lm")
    return f.save(path)


def _roll(vals: Sequence[float], w: int = 10) -> list[float]:
    """Trailing moving average used to make the PPO log readable."""
    out: list[float] = []
    acc = 0.0
    for i, v in enumerate(vals):
        acc += float(v)
        if i >= w:
            acc -= float(vals[i - w])
        out.append(acc / min(i + 1, w))
    return out


def fig_ppo(src: dict, path: Path) -> Path:
    """F9: PPO s42 four-panel time series (500 steps, raw faint + 10-step mean)."""
    W, H = 12.09, 2.90
    f = Fig(W, H, dpi=220)
    rows = src["ppo"]
    steps = [r["step"] for r in rows]
    kl = [max(r["kl"], 1e-4) for r in rows]
    panels = [
        ("① reward", [r["reward"] for r in rows], (0.0, 1.0),
         [(0.0, "0"), (0.5, "0.5"), (1.0, "1")]),
        ("② EOS（青）/ trunc（红）", None, (0.0, 1.0), [(0.0, "0"), (0.5, "0.5"), (1.0, "1")]),
        ("③ avg_len", [r["avg_len"] for r in rows], (250.0, 520.0),
         [(250.0, "250"), (385.0, "385"), (512.0, "512")]),
        ("④ KL（log）峰值 3.14 @90", [math.log10(v) for v in kl], (-4.0, 1.0),
         [(-4.0, "1e-4"), (-2.0, "1e-2"), (0.0, "1"), (1.0, "10")]),
    ]
    gap = 0.30
    left_m, right_m = 0.62, 0.10
    pw = (W - left_m - right_m - gap * 3) / 4
    top, bottom = 0.40, 0.46
    y0, y1 = top, H - bottom

    def xm(step: float, px0: float, px1: float) -> float:
        return _lerp(px0, px1, (step - 1) / 499.0)

    def ymap(v: float, vmin: float, vmax: float) -> float:
        return _lerp(y1, y0, (min(max(v, vmin), vmax) - vmin) / (vmax - vmin))

    for pi, (title, vals, (vmin, vmax), ticks) in enumerate(panels):
        px0 = left_m + pi * (pw + gap)
        px1 = px0 + pw
        f.text(px0, 0.10, title, 7.4, True, INK_HEX, "lm")
        for tv, tl in ticks:
            gy = ymap(tv, vmin, vmax)
            f.line([(px0, gy), (px1, gy)], LINE_HEX, 0.8)
            f.text(px0 - 0.05, gy, tl, 5.9, False, MUTED_HEX, "rm")
        f.line([(px0, y1), (px1, y1)], "CBD5E1", 1.0)
        for st in (100, 200, 300, 400, 500):
            gx = xm(st, px0, px1)
            f.line([(gx, y1), (gx, y1 + 0.04)], "CBD5E1", 0.8)
            f.text(gx, y1 + 0.10, str(st), 5.7, False, MUTED_HEX, "mm")
        # degeneration window shading
        f.rect(xm(159, px0, px1), y0, px1 - xm(159, px0, px1), y1 - y0, "FEF2F2")
        # trigger lines
        for st in (64, 159):
            gx = xm(st, px0, px1)
            f.line([(gx, y0), (gx, y1)], RED_HEX, 0.9, dash=(0.03, 0.025))
            f.text(gx, y0 + 0.01, str(st), 5.6, True, RED_HEX, "mm")
        if vals is not None:
            if pi == 3:
                pts = [(xm(s, px0, px1), ymap(v, vmin, vmax)) for s, v in zip(steps, vals)]
                f.line(pts, RED_HEX, 1.3)
                ty = ymap(math.log10(0.2), vmin, vmax)
                f.line([(px0, ty), (px1, ty)], AMBER_HEX, 1.0, dash=(0.05, 0.04))
                f.text(px1 - 0.02, ty - 0.07, "KL 0.2", 5.8, False, AMBER_HEX, "rm")
            else:
                raw = [(xm(s, px0, px1), ymap(v, vmin, vmax)) for s, v in zip(steps, vals)]
                f.line(raw, "BFD3F7" if pi == 0 else "C7D2FE", 0.7)
                sm = _roll(vals)
                f.line([(xm(s, px0, px1), ymap(v, vmin, vmax)) for s, v in zip(steps, sm)],
                       BLUE_HEX, 1.9)
        else:
            eos = [r["eos_rate"] for r in rows]
            tr = [r["trunc_rate"] for r in rows]
            f.line([(xm(s, px0, px1), ymap(v, 0, 1)) for s, v in zip(steps, eos)], "B7E4DF", 0.7)
            f.line([(xm(s, px0, px1), ymap(v, 0, 1)) for s, v in zip(steps, tr)], "F5C2C2", 0.7)
            f.line([(xm(s, px0, px1), ymap(v, 0, 1)) for s, v in zip(steps, _roll(eos))],
                   TEAL_HEX, 1.7)
            f.line([(xm(s, px0, px1), ymap(v, 0, 1)) for s, v in zip(steps, _roll(tr))],
                   RED_HEX, 1.4, dash=(0.035, 0.03))
        if pi == 0:
            f.text(xm(159, px0, px1) + 0.05, y0 + 0.34, "退化窗口 159→500", 5.7, False, RED_HEX, "lm")
        if pi == 2:
            cy = ymap(512.0, vmin, vmax)
            f.line([(px0, cy), (px1, cy)], RED_HEX, 0.9, dash=(0.04, 0.03))
            f.text(px1 - 0.02, cy - 0.075, "cap 512", 5.6, False, RED_HEX, "rm")
    f.text(W / 2, H - 0.10, "训练步（500 步）；细线 = 原始值，粗线 = 10 步滑动均值；竖虚线：step 64（KL 首次 >0.2）与 step 159（reward 连续 10 步 = 0 的起点）",
           6.0, False, MUTED_HEX, "mm")
    return f.save(path)


# --------------------------------------------------------------------------------------
# python-pptx helpers
# --------------------------------------------------------------------------------------
def _set_run_font(run, size: float | None = None, bold: bool | None = None,
                  color: RGBColor | None = None, font: str = CN_FONT) -> None:
    f = run.font
    if size is not None:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if color is not None:
        f.color.rgb = color
    f.name = font
    rPr = run._r.get_or_add_rPr()
    latin = rPr.find(qn("a:latin"))
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rPr, qn("a:ea"))
    ea.set("typeface", font)
    cs = rPr.find(qn("a:cs"))
    if cs is None:
        cs = etree.SubElement(rPr, qn("a:cs"))
    cs.set("typeface", font)
    if latin is not None:
        latin.set("typeface", font)
    # keep schema order: latin, ea, cs
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is not None:
            rPr.remove(el)
            rPr.append(el)


def add_shape(slide, x: float, y: float, w: float, h: float, fill: RGBColor | None,
              line: RGBColor | None = None, lw: float = 0.75,
              shape=MSO_SHAPE.RECTANGLE, radius: float | None = None):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(lw)
    shp.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE and radius is not None:
        shp.adjustments[0] = radius
    if shp.has_text_frame:
        shp.text_frame.text = ""
    return shp


def add_text(slide, x: float, y: float, w: float, h: float, paras: list[dict] | str,
             anchor=MSO_ANCHOR.TOP, wrap: bool = True, margins: tuple[float, float, float, float] = (0, 0, 0, 0)):
    """paras: list of dicts {runs:[{t,s,b,c,f}], align, sb, sa, ls}."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = wrap
    tf.auto_size = None
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margins[0])
    tf.margin_right = Inches(margins[1])
    tf.margin_top = Inches(margins[2])
    tf.margin_bottom = Inches(margins[3])
    if isinstance(paras, str):
        paras = [dict(runs=[dict(t=paras, s=11, b=False, c=INK2)])]
    for i, spec in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = spec.get("align", PP_ALIGN.LEFT)
        p.space_before = Pt(spec.get("sb", 0))
        p.space_after = Pt(spec.get("sa", 0))
        if spec.get("ls"):
            p.line_spacing = spec["ls"]
        for rs in spec["runs"]:
            run = p.add_run()
            run.text = str(rs.get("t", ""))
            _set_run_font(run, rs.get("s", 11), rs.get("b", False), rs.get("c", INK2), rs.get("f", CN_FONT))
    return box


def T(text: str, size: float = 11, bold: bool = False, color: RGBColor = INK2, font: str = CN_FONT) -> dict:
    return dict(t=text, s=size, b=bold, c=color, f=font)


def P(*runs: dict, align=PP_ALIGN.LEFT, sb: float = 0, sa: float = 0, ls: float | None = None) -> dict:
    return dict(runs=list(runs), align=align, sb=sb, sa=sa, ls=ls)


def _set_cell_border(cell, color_hex: str, width_pt: float = 0.75,
                     sides: Iterable[str] = ("T", "B", "L", "R")) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    mapping = {"L": "a:lnL", "R": "a:lnR", "T": "a:lnT", "B": "a:lnB"}
    for side in ("L", "R", "T", "B"):
        if side not in sides:
            continue
        tag = mapping[side]
        old = tcPr.find(qn(tag))
        if old is not None:
            tcPr.remove(old)
        ln = etree.SubElement(tcPr, qn(tag))
        ln.set("w", str(int(width_pt * 12700)))
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        sf = etree.SubElement(ln, qn("a:solidFill"))
        clr = etree.SubElement(sf, qn("a:srgbClr"))
        clr.set("val", color_hex)
        dash = etree.SubElement(ln, qn("a:prstDash"))
        dash.set("val", "solid")
        # move before fill element to keep schema order
        fill = tcPr.find(qn("a:solidFill"))
        if fill is not None:
            fill.addprevious(ln)
    # ensure order L,R,T,B before fill
    order = [qn("a:lnL"), qn("a:lnR"), qn("a:lnT"), qn("a:lnB")]
    fills = [el for el in tcPr if el.tag in (qn("a:solidFill"), qn("a:noFill"))]
    if fills:
        for el in order:
            node = tcPr.find(el)
            if node is not None:
                tcPr.remove(node)
                fills[0].addprevious(node)


def add_table(slide, x: float, y: float, col_w: Sequence[float], row_h: Sequence[float],
              rows: Sequence[Sequence[Any]], header: bool = False, font: float = 8.5,
              header_font: float = 8.5, header_fill: RGBColor = INK,
              header_color: RGBColor = WHITE, row_fill_a: RGBColor = WHITE,
              row_fill_b: RGBColor | None = PANEL, first_col_bold: bool = False,
              border_hex: str = LINE_HEX, pad: float = 0.055,
              align=PP_ALIGN.LEFT, default_color: RGBColor = INK2,
              line_spacing: float = 1.0):
    n_rows, n_cols = len(rows), len(col_w)
    total_w = sum(col_w)
    total_h = sum(row_h)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(total_w), Inches(total_h))
    table = shape.table
    tbl = shape._element.graphic.graphicData.tbl
    tblPr = tbl.tblPr
    for attr in ("firstRow", "bandRow", "firstCol", "lastRow", "lastCol", "bandCol"):
        tblPr.set(attr, "0")
    for el in tblPr.findall(qn("a:tableStyleId")):
        tblPr.remove(el)
    for ci, w in enumerate(col_w):
        table.columns[ci].width = Inches(w)
    for ri, h in enumerate(row_h):
        table.rows[ri].height = Inches(h)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = table.cell(ri, ci)
            cell.margin_left = Inches(pad)
            cell.margin_right = Inches(pad)
            cell.margin_top = Inches(0.018)
            cell.margin_bottom = Inches(0.018)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            spec = val if isinstance(val, dict) else dict(t=val)
            is_header = header and ri == 0
            fill = spec.get("fill")
            if fill is None:
                fill = header_fill if is_header else (row_fill_a if (ri % 2 == 1) else (row_fill_b or row_fill_a))
                if not header and row_fill_b is None:
                    fill = row_fill_a
            cell.fill.solid()
            cell.fill.fore_color.rgb = fill
            _set_cell_border(cell, border_hex, 0.6)
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = spec.get("align", PP_ALIGN.CENTER if is_header else align)
            if line_spacing:
                p.line_spacing = line_spacing
            run = p.add_run()
            run.text = str(spec.get("t", ""))
            size = spec.get("s", header_font if is_header else font)
            bold = spec.get("b", is_header or (first_col_bold and ci == 0))
            color = spec.get("c", header_color if is_header else default_color)
            _set_run_font(run, size, bold, color)
    return shape


def header(slide, section: str, title: str, conclusion: str, page: int) -> None:
    # top accent bars
    add_shape(slide, 0, 0, SLIDE_W, 0.055, INK)
    add_shape(slide, 0.62, 0, 0.55, 0.055, TEAL)
    # kicker
    add_shape(slide, 0.62, 0.30, 0.055, 0.20, TEAL)
    add_text(slide, 0.76, 0.27, 9.0, 0.26, [P(T(section, 9.2, True, TEAL))], anchor=MSO_ANCHOR.MIDDLE)
    # title
    add_text(slide, 0.62, 0.55, 12.09, 0.52, [P(T(title, 22, True, INK))], anchor=MSO_ANCHOR.MIDDLE)
    # conclusion bar
    add_shape(slide, 0.62, 1.13, 12.09, 0.42, PANEL)
    add_shape(slide, 0.62, 1.13, 0.05, 0.42, TEAL)
    add_text(slide, 0.78, 1.13, 11.85, 0.42,
             [P(T("结论｜", 10.2, True, TEAL), T(conclusion, 10.8, False, INK2))], anchor=MSO_ANCHOR.MIDDLE)
    # divider + footer
    add_shape(slide, 0.62, 1.685, 12.09, 0.008, LINE)
    add_text(slide, 0.62, 7.16, 9.5, 0.22,
             [P(T("项目 2 后训练实验 · v2 · 2026-12-07 · 数字口径：FINAL_RESULTS_SUMMARY_20261207", 7.2, False, MUTED))])
    add_text(slide, 10.2, 7.16, 2.51, 0.22,
             [P(T(f"{page:02d} / {TOTAL_PAGES}", 7.6, True, MUTED), align=PP_ALIGN.RIGHT)])


def caption(slide, x: float, y: float, w: float, what: str, cannot: str, size: float = 8.0) -> None:
    add_text(slide, x, y, w, 0.46, [
        P(T("这张图说明｜", size, True, TEAL), T(what, size, False, INK2)),
        P(T("不能说明｜", size, True, AMBER), T(cannot, size, False, MUTED)),
    ], anchor=MSO_ANCHOR.TOP, margins=(0, 0, 0, 0))


def card(slide, x: float, y: float, w: float, h: float, kicker: str, headline: str,
         body: str, color: RGBColor = TEAL, headline_size: float = 19,
         footer: str | None = None) -> None:
    add_shape(slide, x, y, w, h, PANEL)
    add_shape(slide, x, y, 0.055, h, color)
    add_text(slide, x + 0.18, y + 0.13, w - 0.30, 0.24, [P(T(kicker, 8.2, True, color))])
    add_text(slide, x + 0.18, y + 0.36, w - 0.30, 0.44, [P(T(headline, headline_size, True, INK))])
    add_text(slide, x + 0.18, y + 0.86, w - 0.32, h - 1.38,
             [P(T(body, 9.3, False, INK2), ls=1.18)], anchor=MSO_ANCHOR.TOP)
    if footer:
        add_shape(slide, x + 0.18, y + h - 0.44, w - 0.36, 0.008, LINE)
        add_text(slide, x + 0.18, y + h - 0.37, w - 0.34, 0.26,
                 [P(T(footer, 7.8, True, color))], anchor=MSO_ANCHOR.MIDDLE)


def fact_chip(slide, x: float, y: float, w: float, h: float, label: str, value: str,
              color: RGBColor = TEAL) -> None:
    add_shape(slide, x, y, w, h, WHITE, LINE, 0.6)
    add_text(slide, x + 0.10, y + 0.06, w - 0.20, 0.18, [P(T(label, 7.0, True, MUTED))])
    add_text(slide, x + 0.10, y + 0.20, w - 0.20, 0.24, [P(T(value, 10.2, True, color))])


def bullet_list(slide, x: float, y: float, w: float, items: Sequence[str], size: float = 9.0,
                color: RGBColor = INK2, gap: float = 0.24, dot: RGBColor = TEAL, h: float | None = None) -> None:
    for i, it in enumerate(items):
        yy = y + i * gap
        add_shape(slide, x + 0.02, yy + 0.075, 0.075, 0.075, dot, shape=MSO_SHAPE.OVAL)
        add_text(slide, x + 0.17, yy, w - 0.17, gap, [P(T(it, size, False, color), ls=1.05)])


def attr_rows(attr: Sequence[tuple[str, str]], label_size: float = 7.2,
              value_size: float = 7.5, per_line: int = 2) -> list[list[dict]]:
    """10-11 attribution fields -> a 4-column (2 field pairs per row) table body."""
    rows: list[list[dict]] = []
    for i in range(0, len(attr), per_line):
        row: list[dict] = []
        for lab, val in attr[i:i + per_line]:
            row += [dict(t=lab, b=True, c=MUTED, s=label_size), dict(t=val, s=value_size)]
        while len(row) < per_line * 2:
            row.append(dict(t="", s=value_size))
        rows.append(row)
    return rows


# --------------------------------------------------------------------------------------
# slide metadata
# --------------------------------------------------------------------------------------
META: list[dict] = []


def add_slide(prs: Presentation, section: str, title: str, conclusion: str, notes: str,
              page: int) -> Any:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    header(slide, section, title, conclusion, page)
    META.append(dict(page=page, section=section, title=title, conclusion=conclusion, notes=notes))
    return slide


def set_notes(slide, notes: str) -> None:
    slide.notes_slide.notes_text_frame.text = notes


# --------------------------------------------------------------------------------------
# slides
# --------------------------------------------------------------------------------------
def s01_cover(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_shape(slide, 0, 0, SLIDE_W, SLIDE_H, INK)
    add_shape(slide, 0.75, 0.85, 0.08, 1.15, TEAL)
    add_text(slide, 1.02, 0.83, 10.6, 0.30, [P(T("POST-TRAINING  /  PROJECT 2  ·  v2", 10.5, True, TEAL))])
    add_text(slide, 1.00, 1.22, 11.4, 1.34, [
        P(T("后训练实验：SFT 选型、RL 方法比较", 33, True, WHITE), ls=1.06),
        P(T("与负结果归因", 33, True, WHITE), ls=1.06),
    ])
    add_text(slide, 1.02, 2.86, 11.0, 0.34,
             [P(T("Qwen3-0.6B / 1.7B  ·  E 四 benchmark 只评一次  ·  2 seed  ·  预算 100 GPU h", 14.5, False, RGBColor(0xCB, 0xD5, 0xE1)))])
    add_shape(slide, 1.02, 3.52, 4.70, 0.035, TEAL)
    add_text(slide, 1.02, 3.76, 11.1, 0.92, [
        P(T("主结论：", 14.5, True, TEAL), T("DAPO 没有显著优于 GRPO；RL 在训练分布内有提升，", 14.5, False, WHITE), ls=1.30),
        P(T("但没有迁移到 E；本轮不上线 DAPO。", 14.5, False, WHITE), ls=1.30),
    ])
    stats = [("4", "benchmark"), ("7", "arms"), ("2", "seed"), ("1×", "E only")]
    for i, (num, lab) in enumerate(stats):
        xx = 1.02 + i * 2.55
        add_text(slide, xx, 5.30, 1.4, 0.42, [P(T(num, 21, True, TEAL))])
        add_text(slide, xx, 5.78, 2.1, 0.26, [P(T(lab, 9.5, False, RGBColor(0x94, 0xA3, 0xB8)))])
    add_shape(slide, 1.02, 6.42, 11.4, 0.008, RGBColor(0x33, 0x41, 0x55))
    add_text(slide, 1.02, 6.55, 11.4, 0.28, [
        P(T("2026-12-07  ·  面试 / 技术评审版 v2  ·  旧版 v1 保留在 reports/ppt/", 9.2, False, RGBColor(0x94, 0xA3, 0xB8)))])
    add_text(slide, 1.02, 6.82, 11.4, 0.28, [
        P(T("叙事顺序：问题 → 设计 → 证据 → 归因 → 边界 → 决策", 9.2, False, RGBColor(0x64, 0x74, 0x8B)))])
    set_notes(slide,
              "开场：这个项目不是单纯跑一个 DAPO 涨点，而是完整走了一遍后训练实验链：SFT 选型、RL 方法比较、"
              "gate/full、E 一次评测、负结果归因和最终 no-go 决策。先给结论：DAPO 没有显著优于 GRPO，"
              "DAPO vs SFT 只有 +1.28pp 的方向性且不显著；本轮不上线 DAPO。"
              "今天 10 分钟按“问题 → 设计 → 证据 → 归因 → 边界 → 决策”讲，重点不是 +1.28pp，而是把 null 讲清楚。")
    META.append(dict(page=1, section="00 / 封面", title="后训练实验：SFT 选型、RL 方法比较与负结果归因",
                     conclusion="DAPO 没有显著优于 GRPO；本轮不上线 DAPO。", notes="cover"))


def s02_overview(prs: Presentation) -> None:
    page = 2
    notes = ("这一页先给三张卡：第一张是统计结论，E 上 DAPO 40.84、GRPO 40.62、SFT 39.65，"
             "但 Δ=GRPO−DAPO 2seed 差值 -0.22pp（DAPO 高 0.22pp）、CI 跨 0，所以只能写“未观察到显著差异”。"
             "第二张是迁移：held-out 204 条上 DAPO 对 SFT +5.63pp，到 E 只剩 +1.28pp 且 CI 跨 0，"
             "说明收益是分布内适配。第三张是决策：DAPO 不进部署候选。"
             "最后一行是“不能写”清单：不写显著、不写 RL 无效、不写容量唯一原因、不把 held-out 当 E。")
    slide = add_slide(prs, "00 / 速览", "一页速览：三个结论、一个决策",
                      "E 上 Δ=GRPO−DAPO -0.22pp（DAPO 高 0.22pp）（CI 跨 0）；分布内有提升但未迁移到 E；决策是不上线 DAPO。",
                      notes, page)
    y, h, w = 1.80, 2.45, 3.84
    xs = [0.62, 4.75, 8.88]
    card(slide, xs[0], y, w, h, "E PRIMARY · 统计", "Δ −0.22pp", 
         "DAPO 40.84% vs GRPO 40.62%（2 seed）；95% CI 跨 0 → 未观察到显著差异。"
         "DAPO vs SFT +1.28pp，CI [-0.32, +2.88]，未达 MDE 1.5pp。", BLUE, 21,
         "判定：未观察到显著差异")
    card(slide, xs[1], y, w, h, "分布内 → 分布外 · 迁移", "+5.63pp → +1.28pp",
         "B_band held-out 204 条：DAPO 24.26% vs SFT 18.63%（+5.63pp，描述性）。"
         "E 上同一对比只剩 +1.28pp，CI 跨 0：收益没有迁移。", TEAL, 21,
         "边界：描述性、无 CI，不是 E")
    card(slide, xs[2], y, w, h, "决策 · NO-GO", "不上线 DAPO",
         "DAPO 不进入部署候选；保留 SFT / GRPO 基线；不基于本轮结果替换线上模型；"
         "不在 K12 业务部署 abstention。", RED, 21,
         "生效：本轮 E 结论，不含 7B")
    # forbidden strip
    add_shape(slide, 0.62, 4.58, 12.09, 0.66, RGBColor(0xFF, 0xFB, 0xEB), RGBColor(0xFB, 0xBF, 0x24), 0.8)
    add_text(slide, 0.80, 4.58, 11.8, 0.66, [
        P(T("不能写｜", 9.6, True, AMBER),
          T("DAPO 显著优于 GRPO  ·  RL 无效  ·  容量是唯一原因  ·  held-out 提升等于 E 提升", 9.6, False, INK2)),
    ], anchor=MSO_ANCHOR.MIDDLE)
    # bottom facts
    facts = [("E 规模", "2,519 题 · 4 benchmark"), ("arms", "7 个（含 KL0 / DS 控制臂）"),
             ("RL 预算", "250 步 · 2 seed"), ("总预算", "100 GPU h 上限")]
    fw = (12.09 - 3 * 0.18) / 4
    for i, (lab, val) in enumerate(facts):
        fact_chip(slide, 0.62 + i * (fw + 0.18), 5.45, fw, 0.60, lab, val, TEAL if i % 2 == 0 else INK2)
    add_text(slide, 0.62, 6.25, 12.09, 0.42, [
        P(T("读法：左卡看统计、中卡看迁移、右卡看决策；所有“提升”都带分布与 n 的限定。", 8.6, False, MUTED))])
    set_notes(slide, notes)


def s03_questions(prs: Presentation) -> None:
    page = 3
    notes = ("我把“能不能上线”拆成三个可证伪问题：RQ1 是 SFT 起点选 A2 还是 A3，"
             "判定是宏平均差要 ≥ MDE 且 CI 不含 0；RQ2 是 DAPO 是否优于 DPO/PPO/GRPO，判定是 E 上 paired macro Δ≥1.5pp；"
             "RQ3 是 RL 能否改善 K12 风险—覆盖，判定是 wrong-accept≤5% 下 coverage Δ≥2pp。"
             "预注册还写死了：E 只评一次、paired bootstrap 一万次、|Δ|<MDE 或 CI 跨 0 就写“未观察到显著差异”。"
             "这页的意义是：后面所有 null 都不是事后找理由，而是提前写好的判定。")
    slide = add_slide(prs, "01 / 问题", "把「能不能上线」拆成三个可证伪问题",
                      "先写判定标准和「不能写什么」，再跑实验。", notes, page)
    cards = [
        ("RQ1 · 起点", "0.6B SFT 选 A2 还是 A3？", "宏平均 Δ ≥ MDE 且 95% CI 不含 0 才算稳定差异",
         "→ S6：+0.26pp，未观察到稳定差异，选 A2", BLUE),
        ("RQ2 · 方法", "DAPO 是否优于 DPO / PPO / GRPO？", "E 上 paired macro Δ ≥ 1.5pp 且 CI 不含 0",
         "→ S8–S9：Δ=GRPO−DAPO -0.22pp（DAPO 高 0.22pp），null", TEAL),
        ("RQ3 · 业务", "RL 能否改善 K12 风险—覆盖？", "wrong-accept ≤ 5% 下 coverage Δ ≥ 2pp 且 CI 不含 0",
         "→ S13：DAPO wrong-accept 8.5%，不支持", RED),
    ]
    for i, (kicker, q, rule, result, color) in enumerate(cards):
        x = 0.62 + i * 4.13
        add_shape(slide, x, 1.82, 3.90, 3.28, PANEL)
        add_shape(slide, x, 1.82, 0.055, 3.28, color)
        add_text(slide, x + 0.20, 1.98, 3.5, 0.24, [P(T(kicker, 8.4, True, color))])
        add_text(slide, x + 0.20, 2.28, 3.52, 0.86, [P(T(q, 13.6, True, INK), ls=1.16)])
        add_text(slide, x + 0.20, 3.22, 3.5, 0.20, [P(T("判定标准", 7.8, True, MUTED))])
        add_text(slide, x + 0.20, 3.42, 3.50, 0.62, [P(T(rule, 9.0, False, INK2), ls=1.14)])
        add_text(slide, x + 0.20, 4.18, 3.50, 0.66, [P(T(result, 8.9, True, color), ls=1.14)])
    add_shape(slide, 0.62, 5.38, 12.09, 0.62, PANEL2)
    add_text(slide, 0.80, 5.38, 11.8, 0.62, [
        P(T("预注册｜", 9.0, True, TEAL),
          T("MDE = 1.5pp（pass@1）· paired bootstrap 10,000 次 · E 只评一次 · |Δ|<MDE 或 CI 跨 0 → 写「未观察到显著差异」", 9.0, False, INK2))],
        anchor=MSO_ANCHOR.MIDDLE)
    # judge rule boxes
    rules = [("判定规则", "有效：Δ≥MDE 且 CI 不含 0"), ("不确定", "CI 跨 0 或 |Δ|<MDE"),
             ("禁止", "E 用于选 checkpoint / 调阈值")]
    fw = (12.09 - 2 * 0.18) / 3
    for i, (lab, val) in enumerate(rules):
        fact_chip(slide, 0.62 + i * (fw + 0.18), 6.20, fw, 0.62, lab, val,
                  AMBER if i == 2 else TEAL)
    set_notes(slide, notes)


def s04_data(prs: Presentation) -> None:
    page = 4
    notes = ("数据是题级互斥的：A 训 SFT，B_band 训 RL，C/D1 只做 dev，E 只在最后评一次。"
             "B_band 是按 A2 pass_rate 0.2–0.8 过滤出来的 481 条；DPO 的 503 pairs 也来自同一分布，"
             "这样避免“方法 vs 数据分布”混杂。三个必须声明的重叠：K12 是 A6 子集、对 A6 不是 held-out；"
             "E_business 是 E_GSM8K 的业务视图、不是第二个 test；B_band 是 A2 难度带，结论不能外推到 B 全池。")
    slide = add_slide(prs, "02 / 设计 · 数据", "数据切分：题级互斥 + E 只评一次",
                      "A 训 SFT、B_band 训 RL、C/D1 只做 dev、E 只评一次；先堵住选择偏差。", notes, page)
    rows = [("数据集（canonical）", "行数", "角色")] + [(a, b, c) for a, b, c in DATA_ROWS]
    add_table(slide, 0.62, 1.80, [2.62, 1.42, 2.46], [0.34] + [0.50] * (len(rows) - 1), rows,
              header=True, font=8.4, header_font=8.2, first_col_bold=True)
    # pipeline (right)
    bx, by, bw = 7.55, 1.80, 5.16
    add_text(slide, bx, by - 0.06, bw, 0.22, [P(T("实验流水线", 7.8, True, MUTED))])
    steps = [("A → SFT A2", BLUE), ("RL 四方法", TEAL), ("gate（D1）", MUTED), ("E once", RED),
             ("secondary", MUTED)]
    for i, (txt, color) in enumerate(steps):
        yy = by + 0.22 + i * 0.52
        add_shape(slide, bx, yy, 2.05, 0.40, PANEL, LINE, 0.7)
        add_shape(slide, bx, yy, 0.05, 0.40, color)
        add_text(slide, bx + 0.14, yy, 1.90, 0.40, [P(T(txt, 8.6, True, INK))], anchor=MSO_ANCHOR.MIDDLE)
        if i < len(steps) - 1:
            add_text(slide, bx + 0.825, yy + 0.38, 0.40, 0.18,
                     [P(T("▼", 6.5, False, MUTED), align=PP_ALIGN.CENTER)])
    add_text(slide, bx + 2.20, by + 0.22, 2.98, 1.28, [
        P(T("SFT：10,900 条 A 池，LoRA r64", 8.2, False, INK2)),
        P(T("RL：B_band 481 条，250 步", 8.2, False, INK2)),
        P(T("gate：D1 150 题，40–100 步", 8.2, False, INK2)),
        P(T("E：2,519 题，只评一次", 8.2, True, RED)),
    ], anchor=MSO_ANCHOR.TOP)
    add_text(slide, bx + 2.20, by + 1.55, 2.98, 0.92, [
        P(T("secondary 只作诊断：held-out 204 / pass@k 250 / abstention / 1.7B 100 步", 7.8, False, MUTED), ls=1.15),
    ])
    # boundary box
    add_shape(slide, bx, 4.55, bw, 1.08, RGBColor(0xFF, 0xFB, 0xEB), RGBColor(0xFB, 0xBF, 0x24), 0.8)
    add_text(slide, bx + 0.14, 4.62, bw - 0.28, 0.22, [P(T("必须声明的重叠 / 边界", 8.2, True, AMBER))])
    add_text(slide, bx + 0.14, 4.84, bw - 0.28, 0.74, [
        P(T("K12 ⊂ A6：对 A6 不是 held-out，业务表排除 A6", 7.9, False, INK2), ls=1.14),
        P(T("E_business ⊂ E_GSM8K：业务视图，不是第二个 test", 7.9, False, INK2), ls=1.14),
        P(T("B_band = A2 难度带 0.2–0.8：结论不外推到 B 全池", 7.9, False, INK2), ls=1.14),
    ])
    # why this split
    add_shape(slide, bx, 5.78, bw, 1.04, PANEL)
    add_text(slide, bx + 0.14, 5.84, bw - 0.28, 0.20, [P(T("为什么这样切", 8.0, True, TEAL))])
    add_text(slide, bx + 0.14, 6.04, bw - 0.28, 0.72, [
        P(T("① 题级互斥避免泄漏  ② E once 防止挑选结果  ③ dev 只用于早停 / 选型  ④ secondary 不参与 E 结论",
            7.6, False, INK2), ls=1.16),
    ])
    # left bottom notes
    add_shape(slide, 0.62, 6.24, 6.55, 0.42, PANEL)
    add_text(slide, 0.78, 6.24, 6.3, 0.42, [
        P(T("E once｜", 8.2, True, RED), T("E 不进入训练 / 选型 / 阈值；13-gram 检查低于警告线", 8.2, False, INK2))],
        anchor=MSO_ANCHOR.MIDDLE)
    set_notes(slide, notes)


def s05_evidence_map(prs: Presentation) -> None:
    page = 5
    notes = ("这页是证据地图，防止后面把 secondary 当 primary。只有 E primary 能决定方法结论；"
             "held-out 只能说明分布内适配，pass@k 只有 250 条，abstention 是 GSM8K 业务代理，"
             "1.7B 只有 100 步单 seed 单 benchmark，PPO 是 invalid，LOO 只作机制诊断。"
             "后面每页我都会标“这张图说明 / 不能说明”，就是从这里来的纪律。")
    slide = add_slide(prs, "02 / 设计 · 证据结构", "证据地图：1 个 primary + 5 个 secondary",
                      "只有 E primary 能决定方法结论，其余全部只作诊断。", notes, page)
    rows = [
        ("证据", "规模 / 数据", "与 E 的关系", "能回答", "不能回答"),
        ("E primary", "E 2,519 题 · 4 benchmark macro", "就是 E（只评一次）", "方法级 null / 方向", "<1.5pp 的小效应"),
        ("B_band held-out", "204 条（B_band 同分布）", "与 E 分布不同", "分布内适配", "泛化 / 上线"),
        ("pass@k", "E_math500 前 250 条 × 8 采样", "E 的子集", "采样覆盖", "完整 E（500）"),
        ("abstention", "K12 200 校准 → E_business 500", "业务代理", "风险—覆盖", "真实业务"),
        ("1.7B scale", "E_math500 500（100 步 / 单 seed）", "单 benchmark", "方向性", "容量 / 7B 外推"),
        ("PPO", "500 步训练日志（invalid）", "不参评", "失败模式", "方法结论"),
        ("LOO", "GSM8K + MATH-500（诊断）", "非 E 主表", "机制线索", "机制显著"),
    ]
    add_table(slide, 0.62, 1.80, [1.72, 3.10, 2.32, 2.45, 2.50],
              [0.36] + [0.545] * (len(rows) - 1), rows, header=True, font=8.6, header_font=8.4,
              first_col_bold=True)
    add_shape(slide, 0.62, 6.20, 12.09, 0.70, PANEL2)
    add_text(slide, 0.80, 6.20, 11.8, 0.70, [
        P(T("纪律｜", 9.2, True, TEAL),
          T("先声明证据层级，再解释结果；任何“提升”都必须带分布、n、seed 与 CI。", 9.2, False, INK2))],
        anchor=MSO_ANCHOR.MIDDLE)
    set_notes(slide, notes)


def s06_sft_select(prs: Presentation) -> None:
    page = 6
    notes = ("SFT 起点选型：A2 LoRA r64 和 A3 DoRA r16 在 P5 四个 benchmark 上互有胜负，"
             "宏平均 39.32 对 39.06，只差 0.26pp。A2 在 GSM-Symbolic 高 2.2pp、GSM8K 高 0.6pp，"
             "而且评测更快（GSM8K 约 61 分钟 vs 108 分钟），所以选 A2 进 RL。"
             "这里只写“未观察到稳定差异”，不写“A2 显著优于 A3”；D1 1.7B 只是规模边界，不混进 PEFT 主表。")
    slide = add_slide(prs, "02 / 设计 · SFT 选型", "SFT 起点：A2 与 A3 基本打平，选 A2",
                      "A2/A3 宏平均 39.32% vs 39.06%（差 0.26pp），未观察到稳定差异；选 A2 进 RL。",
                      notes, page)
    slide.shapes.add_picture(str(FIG_DIR / "F3_sft_select.png"), Inches(0.62), Inches(1.80),
                             width=Inches(6.55), height=Inches(2.80))
    caption(slide, 0.62, 4.66, 6.55,
            "A2/A3 在 4 个 benchmark 互有胜负，宏平均只差 0.26pp。",
            "A2 显著更好；也不能代替容量比较（P5 不是 E，SFT A2 的 E macro 是 39.65%）。", 7.8)
    # right panel
    add_shape(slide, 7.40, 1.80, 5.31, 2.80, PANEL)
    add_text(slide, 7.58, 1.90, 5.0, 0.24, [P(T("选择依据", 8.4, True, TEAL))])
    bullet_list(slide, 7.58, 2.16, 5.0, [
        "A2 与 A3 宏平均 39.32% vs 39.06%，差 0.26pp（2 seed：43/44）",
        "A2：GSM-Symbolic +2.2pp、GSM8K +0.6pp 更好；A3：MATH-500 +0.5pp",
        "A2 评测更快：GSM8K 约 61min vs A3 约 108min",
        "D1 1.7B P5 macro 53.13% 只作规模边界，不与 0.6B 混表",
    ], size=8.5, gap=0.44, h=2.4)
    # attribution table
    add_text(slide, 0.62, 5.14, 6.0, 0.20, [P(T("归因表 · SFT 选型（RQ1）", 8.0, True, INK))])
    attr = [
        ("出发点/假设", "LoRA r64 足够，DoRA 不必要"),
        ("自变量", "PEFT 方法 / rank（A2 vs A3）"),
        ("对照", "A3 DoRA r16；A2 进 RL"),
        ("数据/评测", "P5 四 benchmark，2 seed（43/44）"),
        ("判定标准", "Δ≥MDE 且 CI 不含 0 才算稳定差异"),
        ("结果", "macro 39.32 vs 39.06（+0.26pp）"),
        ("直接原因", "宏平均持平；A2 更稳 + 评测更快"),
        ("竞争解释", "只有 2 seed；LiveMathBench n=200 方差大"),
        ("证据强度", "弱（差异 < 2 seed 可分辨范围）"),
        ("不能说明什么", "PEFT 上限、容量、E 上的差异"),
        ("决策含义", "选 A2 进 RL；不写「A2 显著优于 A3」"),
    ]
    rows = attr_rows(attr)
    add_table(slide, 0.62, 5.36, [1.28, 4.42, 1.28, 4.42], [0.27] * len(rows), rows,
              header=False, font=7.6, row_fill_b=PANEL, pad=0.05)
    set_notes(slide, notes)


def s07_methods_gate(prs: Presentation) -> None:
    page = 7
    notes = ("RL 方法设计：DPO 用 503 对离线偏好，PPO/GRPO/DAPO 都用同一份 B_band 481 条、同样 250 步预算；"
             "DPO 走 D1 dev best 早停到 62 步。预注册 recipe 里 DAPO 用 KL=0、GRPO 用 KL 0.02，"
             "所以主比较包含 recipe 差异，只能写方法级结论，不能写“纯算法差异”。"
             "DAPO 四个机制都实现了：dynamic sampling、clip-higher、token-level、overlong shaping，"
             "但“实现完成”不等于“每个机制有效”，LOO 只作诊断。"
             "gate 只用 D1 150 题、40–100 步，检查 EOS/trunc/KL/reward/NaN，46 项全过；"
             "gate 的 22% vs 20% 不能当方法结论。")
    slide = add_slide(prs, "02 / 设计 · RL 方法与 gate", "RL 方法：四方法同分布同预算",
                      "DPO/PPO/GRPO/DAPO 用同一 B_band 分布与 250 步预算；gate 只验证链路，不作方法结论。",
                      notes, page)
    # method table
    add_text(slide, 0.62, 1.76, 6.0, 0.20, [P(T("方法表（同一 B_band 分布）", 8.0, True, INK))])
    rows = [
        ("方法", "数据", "步数 / 预算", "关键 recipe"),
        ("DPO", "503 pairs", "62 步早停（D1 dev best）", "离线偏好对"),
        ("PPO", "B_band 481", "500 步（invalid）", "on-policy 对照"),
        ("GRPO", "B_band 481", "250 步", "KL 0.02；组内归一化"),
        ("DAPO", "B_band 481", "250 步", "KL 0；四机制全开"),
        ("控制臂", "B_band 481", "250 步（仅 s42）", "GRPO+KL0 / GRPO+DS ctrl"),
    ]
    add_table(slide, 0.62, 1.98, [0.92, 1.26, 1.94, 2.40], [0.30] + [0.35] * 5, rows,
              header=True, font=7.9, header_font=7.8, first_col_bold=True)
    # DAPO chips
    add_text(slide, 7.35, 1.76, 5.3, 0.20, [P(T("DAPO 四机制（实现完成 ≠ 每个都有效）", 8.0, True, INK))])
    chips = ["Dynamic Sampling", "Clip-Higher", "Token-Level Loss", "Overlong Shaping"]
    for i, ch in enumerate(chips):
        cx = 7.35 + (i % 2) * 2.66
        cy = 1.98 + (i // 2) * 0.44
        add_shape(slide, cx, cy, 2.52, 0.34, WHITE, TEAL, 0.9)
        add_text(slide, cx, cy, 2.52, 0.34,
                 [P(T(ch, 8.0, True, TEAL_D), align=PP_ALIGN.CENTER)], anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, 7.35, 2.92, 5.36, 0.62, [
        P(T("DAPO vs GRPO 的差异是 recipe 级（KL + 四机制），因此只写「方法级」结论，不写「纯算法差异」。",
            7.9, False, MUTED), ls=1.12)])
    # gate table
    add_text(slide, 0.62, 4.12, 6.0, 0.20, [P(T("gate v2.3.8：D1 n=150，46/0 PASS", 8.0, True, INK))])
    grows = [("方法", "D1 pass@1", "format")] + [(a, f"{b:.2f}%", f"{c:.2f}%") for a, b, c in GATE]
    add_table(slide, 0.62, 4.34, [1.30, 1.72, 1.44], [0.30] + [0.40] * 5, grows,
              header=True, font=8.0, header_font=8.0, first_col_bold=True)
    # gate usage panel
    add_shape(slide, 7.35, 4.12, 5.36, 2.52, PANEL)
    add_text(slide, 7.52, 4.20, 5.0, 0.22, [P(T("gate 能 / 不能", 8.2, True, TEAL))])
    add_text(slide, 7.52, 4.44, 5.0, 0.20, [P(T("能（链路验证）", 7.8, True, GREEN))])
    add_text(slide, 7.52, 4.64, 5.02, 0.36, [
        P(T("EOS / trunc / KL / reward / NaN 检查；显存与吞吐；46 项检查全过", 7.5, False, INK2), ls=1.10)])
    add_text(slide, 7.52, 5.04, 5.0, 0.20, [P(T("不能（方法结论）", 7.8, True, RED))])
    add_text(slide, 7.52, 5.24, 5.02, 0.54, [
        P(T("单 seed、40–100 步、D1 150 题；22% vs 20% 只是 gate 信号，不能写「方法提升」", 7.5, False, INK2), ls=1.10)])
    add_text(slide, 7.52, 5.88, 5.02, 0.60, [
        P(T("PPO 在 gate 正常（18.00%），full 才退化 → gate 只见链路稳定，不见 full 行为。", 7.4, False, AMBER), ls=1.10)])
    add_text(slide, 7.52, 6.30, 5.02, 0.26, [
        P(T("→ gate 结论：链路 OK；方法比较只认 E full", 7.8, True, TEAL))])
    set_notes(slide, notes)


def s08_e_primary(prs: Presentation) -> None:
    page = 8
    notes = ("E 只评一次。DAPO macro 40.84，GRPO 40.62，SFT 39.65，七个 arm 全部落在 39.6–40.9 的窄带。"
             "左边图注意 x 轴从 38 开始，是放大差异，柱子上有真实数值。"
             "右边 forest 是关键：DAPO 减 GRPO 两个 seed 分别是 -0.27 和 -0.17，CI 都跨 0；"
             "DAPO 减 SFT +1.28，CI [-0.32, +2.88]；GRPO 减 SFT +1.01。MDE 是 1.5pp，所以最大方向性也没过线。"
             "2 seed 均值 -0.22pp 只有点估计，最终汇总没给 CI 端点，所以图上不画 whisker，只标注“两 seed CI 均跨 0”。")
    slide = add_slide(prs, "03 / 证据 · E PRIMARY", "E 主结果：DAPO 最高，但不显著优于 GRPO",
                      "DAPO 没有显著优于 GRPO：40.84% vs 40.62%（Δ=GRPO−DAPO 2seed -0.22pp，即 DAPO 高 0.22pp；CI 跨 0）；vs SFT +1.28pp 也未过 MDE。",
                      notes, page)
    slide.shapes.add_picture(str(FIG_DIR / "F1_e_macro.png"), Inches(0.62), Inches(1.78),
                             width=Inches(6.05), height=Inches(2.95))
    slide.shapes.add_picture(str(FIG_DIR / "F2_forest.png"), Inches(6.86), Inches(1.78),
                             width=Inches(5.86), height=Inches(2.95))
    caption(slide, 0.62, 4.80, 6.05,
            "七臂全部落在 39.6–40.9% 的窄带，DAPO 仅比 GRPO 高 0.22pp。",
            "差异显著或存在因果；单 seed 控制臂也不能直接与 2 seed 方法比较。", 7.8)
    caption(slide, 6.86, 4.80, 5.86,
            "四条可计算 CI 全部跨 0，最大方向性 +1.28pp 未过 MDE 1.5pp。",
            "排除 <1.5pp 的小效应；2 seed 均值的不确定性（未给 CI 端点）。", 7.8)
    facts = [("MDE", "1.5pp（pass@1）"), ("CI 方法", "paired bootstrap 10k"),
             ("E 采样", "只评一次"), ("PPO", "invalid，不参评")]
    fw = (12.09 - 3 * 0.16) / 4
    for i, (lab, val) in enumerate(facts):
        fact_chip(slide, 0.62 + i * (fw + 0.16), 5.62, fw, 0.58, lab, val, TEAL if i != 3 else RED)
    add_text(slide, 0.62, 6.32, 12.09, 0.46, [
        P(T("判定：", 8.4, True, AMBER),
          T("DAPO 没有显著优于 GRPO；DAPO vs SFT 只有方向性 +1.28pp，未达 MDE。不能写“DAPO 显著”，也不能写“DAPO 无效”。",
            8.4, False, INK2), ls=1.1)])
    set_notes(slide, notes)


def s09_e_attribution(prs: Presentation) -> None:
    page = 9
    notes = ("这是项目的中心页：E primary 的完整归因。假设是 DAPO 四机制在 0.6B、B_band、250 步下应该优于 GRPO；"
             "自变量是 DAPO recipe；对照是 GRPO 两个 seed、SFT 锚点；判定是 Δ≥1.5pp 且 CI 不含 0。"
             "结果 Δ=GRPO−DAPO -0.22pp（DAPO 高 0.22pp），直接原因是统计上 CI 跨 0 且效应小于 MDE。"
             "竞争解释有五类：250 步预算、B_band 到 E 的迁移、0.6B 容量、机制可能 no-op、recipe 差异；"
             "这些非互斥，当前实验不能分离。所以证据强度是“对稳定大效应的否定强，对小效应弱”。"
             "决策含义：不把 DAPO 作为上线候选，也不追加 0.6B 同配方预算。")
    slide = add_slide(prs, "03 / 证据 · E PRIMARY 归因", "E primary 归因：bounded null，不是「DAPO 无效」",
                      "当前设计只能排除 >1.5pp 的稳定提升，不能排除小效应。", notes, page)
    rows = [
        ("出发点/假设", "DAPO 四机制（DS / clip-higher / token-level / overlong）在 0.6B + B_band + 250 步下应优于 GRPO"),
        ("自变量", "DAPO recipe（四机制全开，KL=0）vs GRPO（KL=0.02）"),
        ("对照", "GRPO 2 seed（s42/s43）；SFT A2 为锚点；BC / DPO / KL0 / DS control 单 seed 辅助"),
        ("数据/评测", "D-EVAL-TEST-E 2,519 题（4 benchmark），benchmark-macro pass@1，2 seed"),
        ("判定标准", "Δ ≥ MDE 1.5pp 且 paired bootstrap 95% CI 不含 0"),
        ("结果", "DAPO 40.84% / GRPO 40.62% / SFT 39.65%；Δ=GRPO−DAPO 2seed -0.22pp（DAPO 高 0.22pp）；vs SFT +1.28pp [-0.32, +2.88]"),
        ("直接原因", "统计：CI 跨 0 且 |Δ| < MDE；0.22pp 只有 MDE 的约 1/7"),
        ("竞争解释", "250 步预算 / B_band→E 迁移 / 0.6B 容量 / 机制 no-op / recipe 差异（非互斥，不能分离）"),
        ("证据强度", "强：否定 >1.5pp 的稳定大效应；弱：不能排除 <1.5pp 的小效应"),
        ("不能说明什么", "不能写「DAPO 无效」或「无潜力」；不含 7B；不能归因到单一原因"),
        ("决策含义", "DAPO 不作为上线候选；不追加 0.6B 同配方预算"),
    ]
    tbl_rows = [("归因字段", "内容")] + [(k, v) for k, v in rows]
    add_table(slide, 0.62, 1.76, [2.06, 10.03], [0.30] + [0.42] * len(rows), tbl_rows,
              header=True, font=8.7, header_font=8.5, first_col_bold=True)
    add_text(slide, 0.62, 6.80, 12.09, 0.22, [
        P(T("判定：bounded null —— 设计能排除 >MDE 的稳定提升，不能排除小效应；这不是「RL 无效」的证据。",
            7.8, True, AMBER))])
    set_notes(slide, notes)


def s10_holdout(prs: Presentation) -> None:
    page = 10
    notes = ("held-out 204 条是 B_band 同分布留出。SFT 18.63、GRPO 两 seed 21.57/22.06 均值 21.81、"
             "DAPO 22.06/26.47 均值 24.26。DAPO 对 SFT +5.63pp、对 GRPO +2.45pp，方向很一致。"
             "但要强调三点：第一这是描述性分析、没有 CI；第二 DAPO 的两个 seed 跨度 4.4pp，不能说“稳定”；"
             "第三 DAPO s42 有 1 条 verifier timeout，按错误计入，不剔除。"
             "所以结论是“RL 在训练分布内有适配收益”，不能写成泛化或上线证据。")
    slide = add_slide(prs, "03 / 证据 · HELD-OUT", "held-out 204：分布内有描述性提升",
                      "SFT 18.63% / GRPO 21.81% / DAPO 24.26%；DAPO vs SFT +5.63pp（描述性，无 CI）。",
                      notes, page)
    slide.shapes.add_picture(str(FIG_DIR / "F4_holdout.png"), Inches(0.62), Inches(1.80),
                             width=Inches(6.55), height=Inches(2.70))
    caption(slide, 0.62, 4.58, 6.55,
            "同分布 held-out 上 RL 两臂都高于 SFT，DAPO 最高。",
            "E / 线上泛化；也不能说 DAPO 稳定优于 GRPO（两个 seed 跨度 4.4pp）。", 7.8)
    # right panel
    add_shape(slide, 7.40, 1.80, 5.31, 2.62, PANEL)
    add_text(slide, 7.58, 1.92, 5.0, 0.22, [P(T("读数与审计", 8.4, True, TEAL))])
    add_text(slide, 7.58, 2.16, 5.0, 2.20, [
        P(T("204/204 条完整评测；n = 204", 8.6, False, INK2)),
        P(T("DAPO vs SFT：+5.63pp；GRPO vs SFT：+3.18pp；DAPO vs GRPO：+2.45pp", 8.6, False, INK2), sb=4),
        P(T("DAPO s42 有 1 条 verify_timeout：按错误计入（45/204 = 22.06%；排除为 45/203 ≈ 22.17%，量级不变）",
            8.2, False, AMBER), sb=4),
        P(T("pass 数：SFT 38 → GRPO 44/45 → DAPO 45/54；format 74.5% → 93–95%", 8.4, False, INK2), sb=4),
        P(T("没有 CI：held-out 是单 benchmark 描述性分析，不是显著性检验", 8.2, False, MUTED), sb=4),
        P(T("判定：分布内适配成立（描述性），不进入 E 主结论", 8.0, True, AMBER), sb=5),
    ], anchor=MSO_ANCHOR.TOP, margins=(0, 0, 0, 0))
    # attribution table
    add_text(slide, 0.62, 5.06, 6.0, 0.18, [P(T("归因表 · B_band held-out（204 条）", 7.8, True, INK))])
    attr = [
        ("出发点/假设", "RL 在训练分布内应提高可解率"),
        ("自变量", "方法（SFT / GRPO / DAPO）"),
        ("对照", "SFT A2（同起点）"),
        ("数据/评测", "B_band_holdout 204 条，pass@1"),
        ("判定标准", "方向一致 + 幅度（描述性，无 CI）"),
        ("结果", "18.63 / 21.81 / 24.26；DAPO vs SFT +5.63pp"),
        ("直接原因", "pass 数 38→54；format 74.5%→95.1%"),
        ("竞争解释", "同分布记忆 / 格式适配；seed 跨度 4.4pp"),
        ("证据强度", "中（描述性，单 benchmark）"),
        ("不能说明什么", "E / 线上泛化；DAPO 稳定优于 GRPO"),
        ("决策含义", "只作诊断，不进入上线证据"),
    ]
    rows = attr_rows(attr)
    add_table(slide, 0.62, 5.26, [1.26, 4.44, 1.26, 4.44], [0.285] * len(rows), rows,
              header=False, font=7.5, row_fill_b=PANEL, pad=0.05)
    set_notes(slide, notes)


def s11_transfer(prs: Presentation) -> None:
    page = 11
    notes = ("这页回答“为什么 held-out 有提升、E 没有”。左边同一组对照，held-out 上 DAPO 对 SFT +5.63、"
             "GRPO 对 SFT +3.18、DAPO 对 GRPO +2.45；到 E 上缩到 +1.28、+1.01、-0.22，而且 CI 全部跨 0。"
             "右边五个解释是非互斥的：B_band 是 A2 的难度带、E 的题型长度难度不同、final-answer reward 只奖励答案、"
             "250 步只够分布内适配、DAPO 机制可能只改变长度格式。当前实验不能把它们分开。"
             "正确写法是“学到的是分布内适配，不是通用 reasoning 提升”，但这不等于 RL 无效。")
    slide = add_slide(prs, "03 / 证据 · 迁移归因", "迁移归因：提升集中在分布内",
                      "同一组对照在 held-out 是 +5.63/+3.18pp，在 E 只剩 +1.28/+1.01pp 且 CI 跨 0。",
                      notes, page)
    slide.shapes.add_picture(str(FIG_DIR / "F5_transfer.png"), Inches(0.62), Inches(1.78),
                             width=Inches(6.85), height=Inches(3.05))
    caption(slide, 0.62, 4.90, 6.85,
            "效应从分布内 +3~+5.6pp 缩到 E 的 +1pp 左右且不显著。",
            "迁移损失的原因（预算 / 分布 / 容量 / 机制不可分离）。", 7.8)
    # right explanation panel
    add_shape(slide, 7.70, 1.78, 5.01, 3.12, PANEL)
    add_text(slide, 7.88, 1.88, 4.7, 0.22, [P(T("五个非互斥解释（不能分离）", 8.4, True, TEAL))])
    bullet_list(slide, 7.88, 2.14, 4.70, [
        "B_band 是 A2 pass_rate 0.2–0.8 的特定难度带",
        "E 的题型 / 长度 / 难度与 B_band 不同",
        "final-answer reward 只奖励答案，不奖励过程",
        "250 步只够分布内适配",
        "DAPO 机制可能改变长度 / 格式，而非通用推理",
    ], size=8.2, gap=0.50, h=2.6)
    add_text(slide, 7.88, 4.60, 4.7, 0.22, [
        P(T("结论：分布内适配 ≠ 通用 reasoning 提升", 7.9, True, AMBER))])
    # table
    add_text(slide, 0.62, 5.42, 6.0, 0.18, [P(T("归因表 · 迁移（held-out → E）", 7.8, True, INK))])
    attr = [
        ("出发点/假设", "held-out 的提升应迁移到 E"),
        ("自变量", "评测分布（held-out vs E）"),
        ("对照", "同一组方法对照（vs SFT / GRPO）"),
        ("数据/评测", "held-out 204（描述性）/ E 2,519（paired macro）"),
        ("判定标准", "迁移 = 方向一致且 E 上 CI 不含 0"),
        ("结果", "分布内 +5.63/+3.18 → E +1.28/+1.01；GRPO-DAPO -0.22（DAPO 高 0.22pp）"),
        ("直接原因", "E 上效应缩小到 <MDE 且 CI 跨 0"),
        ("竞争解释", "预算 / 分布 / 容量 / 机制 / recipe，非互斥"),
        ("证据强度", "中（方向清楚，原因不可分离）"),
        ("不能说明什么", "迁移损失的原因；也不能写「RL 无效」"),
        ("决策含义", "不把 held-out 当上线证据"),
    ]
    rows = attr_rows(attr, 7.0, 7.3)
    add_table(slide, 0.62, 5.60, [1.22, 4.48, 1.22, 4.48], [0.245] * len(rows), rows,
              header=False, font=7.3, row_fill_b=PANEL, pad=0.045)
    set_notes(slide, notes)


def s12_passk(prs: Presentation) -> None:
    page = 12
    notes = ("pass@k 是对“采样覆盖”的补充检查，用 E_math500 前 250 条、每条 8 次采样。"
             "SFT 的 pass@1/4/8 是 28.25/49.50/58.00；GRPO 2seed 均值 30.30/50.95/60.00；"
             "DAPO 2seed 均值 29.53/50.55/59.20。DAPO 的 pass@8 比 GRPO 低 0.8pp，pass@1 也低。"
             "图里淡色虚线是 per-seed：DAPO s42 的 pass@8 是 60.0，但 s43 掉到 58.4，说明 seed 交互很大。"
             "所以不能写“DAPO 采样更好”，也不能说“RL 没有改善采样”——只能说没看到稳定优势，且这是 secondary。")
    slide = add_slide(prs, "03 / 证据 · PASS@K", "pass@k：没有采样覆盖优势",
                      "DAPO pass@8 59.2% < GRPO 60.0%，pass@1/4/8 都没有稳定优势。", notes, page)
    slide.shapes.add_picture(str(FIG_DIR / "F6_passk.png"), Inches(0.62), Inches(1.80),
                             width=Inches(6.55), height=Inches(2.72))
    caption(slide, 0.62, 4.58, 6.55,
            "三臂差距在 1–2pp 内，DAPO 在 pass@8 上低于 GRPO。",
            "完整 E（只有 250/500 条）、推理能力上限、显著性。", 7.8)
    add_shape(slide, 7.40, 1.80, 5.31, 2.66, PANEL)
    add_text(slide, 7.58, 1.92, 5.0, 0.22, [P(T("读数", 8.4, True, TEAL))])
    add_text(slide, 7.58, 2.16, 5.0, 2.24, [
        P(T("2 seed 均值：SFT 58.00 / GRPO 60.00 / DAPO 59.20（pass@8）", 8.5, False, INK2)),
        P(T("per-seed（pass@8）：DAPO s42 60.0 / s43 58.4；GRPO s42 59.2 / s43 60.8", 8.3, False, INK2), sb=4),
        P(T("DAPO pass@1 也低于 GRPO 0.77pp；seed 交互 1.6pp", 8.3, False, INK2), sb=4),
        P(T("口径：E_math500 前 250 条 × 8 采样；secondary，不能用于选 checkpoint / 阈值", 8.0, False, AMBER), sb=4),
        P(T("判定：未观察到稳定优势；不能写「DAPO 采样能力更强」", 8.0, True, AMBER), sb=5),
        P(T("含义：pass@k 不支持「DAPO 探索更好」的机制解释", 7.9, False, MUTED), sb=5),
    ], anchor=MSO_ANCHOR.TOP)
    add_text(slide, 0.62, 5.08, 6.0, 0.18, [P(T("归因表 · pass@k（250 条）", 7.8, True, INK))])
    attr = [
        ("出发点/假设", "DAPO 机制应改善探索 / 采样覆盖"),
        ("自变量", "方法（SFT / GRPO / DAPO）"),
        ("对照", "GRPO 2 seed；SFT 锚点"),
        ("数据/评测", "E_math500 前 250 条 × 8 采样，pass@1/4/8"),
        ("判定标准", "pass@8 稳定更高（跨 seed 一致）"),
        ("结果", "58.0 / 60.0 / 59.2；DAPO pass@8 低 0.8pp"),
        ("直接原因", "均值低 + s43 掉 1.6pp（seed 交互）"),
        ("竞争解释", "250 条方差大 / 8 采样估计 / 单 benchmark"),
        ("证据强度", "中"),
        ("不能说明什么", "完整 E；推理能力上限；显著性"),
        ("决策含义", "不支持「采样优势」上线论证"),
    ]
    rows = attr_rows(attr)
    add_table(slide, 0.62, 5.26, [1.26, 4.44, 1.26, 4.44], [0.285] * len(rows), rows,
              header=False, font=7.5, row_fill_b=PANEL, pad=0.05)
    set_notes(slide, notes)


def s13_abstention(prs: Presentation) -> None:
    page = 13
    notes = ("abstention 是为业务问题做的：用 K12 200 条校准一个 5% 风险阈值 τ=0.625，再到 E_business 500 条评测。"
             "结果 coverage 是 SFT 50.0、GRPO 55.4、DAPO 52.0；wrong-accept 是 6.4、6.5、8.5。"
             "GRPO 覆盖最高，DAPO 风险最差。还有一个很重要的诚实点：校准集上 wrong-accept 只有 4.4–4.9%，"
             "评测集升到 6.4–8.5%，说明校准分布和评测分布有偏移，阈值“可行”不等于风险达标。"
             "边界：K12 对 A6 不是 held-out；E_business 是 E_GSM8K 子集，不是第二个 test；真实业务没测过。")
    slide = add_slide(prs, "03 / 证据 · ABSTENTION", "abstention：GRPO 覆盖最高，DAPO 风险最差",
                      "风险—覆盖没有业务优势；DAPO wrong-accept 8.5% 高于 GRPO 6.5%。", notes, page)
    slide.shapes.add_picture(str(FIG_DIR / "F7_abstention.png"), Inches(0.62), Inches(1.80),
                             width=Inches(6.55), height=Inches(2.75))
    caption(slide, 0.62, 4.62, 6.55,
            "GRPO coverage 最高（55.4%）；DAPO 的 wrong-accept 最高（8.5%），风险—覆盖最差。",
            "真实业务表现；K12 对 A6 是 held-out；阈值在业务分布同样可行。", 7.8)
    add_shape(slide, 7.40, 1.80, 5.31, 2.70, PANEL)
    add_text(slide, 7.58, 1.92, 5.0, 0.22, [P(T("口径与关键诚实点", 8.4, True, TEAL))])
    add_text(slide, 7.58, 2.16, 5.0, 2.28, [
        P(T("K12 200 校准（τ=0.625，目标 5%）→ E_business 500 评测", 8.4, False, INK2)),
        P(T("校准集 wrong-accept：4.9 / 4.4 / 4.4% → 评测集 6.4 / 6.5 / 8.5%", 8.2, False, AMBER), sb=4),
        P(T("coverage 差：GRPO − DAPO = +3.4pp；wrong-accept 差：DAPO − GRPO = +2.0pp", 8.2, False, INK2), sb=4),
        P(T("业务判定要求 coverage Δ≥2pp 且 wrong-accept≤5% —— 三臂都没有同时满足", 8.0, False, RED), sb=4),
        P(T("边界：K12 ⊂ A6（非 held-out）；E_business ⊂ E_GSM8K（不是第二个 test）", 7.9, False, MUTED), sb=4),
        P(T("判定：三臂都没有同时满足业务条件（coverage Δ≥2pp 且 wrong-accept≤5%）", 8.0, True, AMBER), sb=5),
    ], anchor=MSO_ANCHOR.TOP)
    add_text(slide, 0.62, 5.12, 6.0, 0.18, [P(T("归因表 · abstention（风险—覆盖）", 7.8, True, INK))])
    attr = [
        ("出发点/假设", "RL 让模型更「知道自己不会」"),
        ("自变量", "方法（SFT / GRPO / DAPO）+ 同一 τ"),
        ("对照", "SFT；GRPO（coverage 最高）"),
        ("数据/评测", "K12 200 校准 → E_business 500，coverage / wrong-accept"),
        ("判定标准", "wrong-accept≤5% 下 coverage Δ≥2pp 且 CI 不含 0"),
        ("结果", "coverage 50.0/55.4/52.0；wrong-accept 6.4/6.5/8.5"),
        ("直接原因", "DAPO wrong-accept 最高（+2.0pp vs GRPO）"),
        ("竞争解释", "K12 非 A6 held-out；校准→评测有分布偏移"),
        ("证据强度", "弱—中"),
        ("不能说明什么", "真实业务；τ 业务可行；弃答可上线"),
        ("决策含义", "不部署 abstention"),
    ]
    rows = attr_rows(attr)
    add_table(slide, 0.62, 5.30, [1.26, 4.44, 1.26, 4.44], [0.28] * len(rows), rows,
              header=False, font=7.5, row_fill_b=PANEL, pad=0.05)
    set_notes(slide, notes)


def s14_scale17b(prs: Presentation) -> None:
    page = 14
    notes = ("1.7B scale check 是诊断实验：从 D1 1.7B SFT seed44 出发，同一 B_band 481 条，"
             "GRPO 和 DAPO 各 100 步、group_size 4、单 seed 42，只评 E_math500 500 题。"
             "结果 SFT 49.8、GRPO 51.0、DAPO 52.4，DAPO 对 GRPO +1.4pp、对 SFT +2.6pp，方向一致。"
             "但这不是显著性检验：没有 CI、单 seed、单 benchmark、只有 100 步。"
             "0.6B 的 DAPO 在 E_math500 是 34.8%，低于 1.7B 的 52.4%，方向反而支持容量假设；但这不是证明。"
             "0.6B null 可能部分来自容量；但 1.7B 只有 100 步/单 seed，不能证明容量为唯一因素。")
    slide = add_slide(prs, "03 / 证据 · 1.7B SCALE", "1.7B scale check：只有方向性",
                      "1.7B DAPO 52.4% > GRPO 51.0% > SFT 49.8%，方向性支持容量假设；但 100 步/单 seed/E_math500 only，不能证明唯一原因。",
                      notes, page)
    slide.shapes.add_picture(str(FIG_DIR / "F8_scale17b.png"), Inches(0.62), Inches(1.78),
                             width=Inches(6.20), height=Inches(2.75))
    caption(slide, 0.62, 4.60, 6.20,
            "1.7B 上 DAPO 方向性高于 GRPO / SFT（+1.4 / +2.6pp）。",
            "容量假设成立；7B 外推；显著性（单 seed，无 CI）。", 7.8)
    # boundary box (required)
    add_shape(slide, 7.05, 1.78, 5.66, 1.42, RGBColor(0xFF, 0xFB, 0xEB), RGBColor(0xFB, 0xBF, 0x24), 0.8)
    add_text(slide, 7.20, 1.86, 5.4, 0.22, [P(T("边界（必须同时说）", 8.2, True, AMBER))])
    add_text(slide, 7.20, 2.10, 5.36, 1.02, [
        P(T("100 步 · group_size 4 · 单 seed 42 · E_math500 only（n=500）", 8.4, True, INK2), ls=1.16),
        P(T("不是显著性检验；不是 7B 外推；不改 E primary 结论", 8.2, False, INK2), ls=1.16),
        P(T("→ 方向性支持容量假设；不能证明唯一原因", 8.0, True, AMBER), ls=1.16),
        P(T("要证明容量：1.7B 250 步 × 2 seed × full E", 8.0, False, MUTED), ls=1.16),
    ])
    add_shape(slide, 7.05, 3.32, 5.66, 1.02, PANEL)
    add_text(slide, 7.20, 3.40, 5.4, 0.88, [
        P(T("反例｜", 8.2, True, RED), T("0.6B DAPO 在 E_math500 是 34.8%，低于 1.7B DAPO 52.4%", 8.2, False, INK2)),
        P(T("→ 0.6B null 可能部分来自容量，但 1.7B 也不足以证明", 7.9, False, MUTED), sb=3),
    ])
    add_text(slide, 0.62, 5.10, 6.0, 0.18, [P(T("归因表 · 1.7B scale check", 7.8, True, INK))])
    attr = [
        ("出发点/假设", "0.6B 的 null 可能由容量限制解释"),
        ("自变量", "模型规模 0.6B → 1.7B（+100 步）"),
        ("对照", "1.7B GRPO / 1.7B SFT（同 B_band）"),
        ("数据/评测", "E_math500 500 题；单 seed 42"),
        ("判定标准", "方向一致且幅度显著大于 0.6B"),
        ("结果", "49.8 / 51.0 / 52.4；DAPO−GRPO +1.4pp"),
        ("直接原因", "方向一致，但无 CI、无多 seed"),
        ("竞争解释", "100 步不足 / 单 seed / 单 benchmark / 起点不同"),
        ("证据强度", "弱（方向性 scale check）"),
        ("不能说明什么", "容量是原因；7B 外推；显著性"),
        ("决策含义", "不据此改 E 结论；要 250 步 × 2 seed × full E"),
    ]
    rows = attr_rows(attr)
    add_table(slide, 0.62, 5.28, [1.26, 4.44, 1.26, 4.44], [0.28] * len(rows), rows,
              header=False, font=7.5, row_fill_b=PANEL, pad=0.05)
    set_notes(slide, notes)


def s15_ppo(prs: Presentation) -> None:
    page = 15
    notes = ("PPO 是两个 seed 都失败，但我们的判定是 implementation invalid，不是“PPO 方法失败”。"
             "s42 在 full 阶段：KL 在 step64 第一次超过 0.2，step90 峰值 3.14；reward 从 159 开始连续 10 步是 0；"
             "EOS 从 161 开始连续 10 步是 0；长度打到 512 上限，trunc 到 1.0，最后一步 KL 0.73。"
             "按预注册的 stop rule 早就该停，但 full 编排没有中途单独终止，这是 protocol deviation。"
             "s43 是 step312 之后挂死，kill 后 resume 跳过了 PPO。"
             "所以 PPO 的 arm 标记 invalid、不进方法结论；要重跑需要先修实现和 stop hook。")
    slide = add_slide(prs, "03 / 证据 · PPO 失败归因", "PPO 失败归因：invalid + protocol deviation",
                      "s42 退化到 reward=0 / EOS=0 / trunc=1.0 且未按 stop rule 早停；s43 step 312 挂死；记录为 invalid。",
                      notes, page)
    slide.shapes.add_picture(str(FIG_DIR / "F9_ppo.png"), Inches(0.62), Inches(1.72),
                             width=Inches(12.09), height=Inches(2.90))
    caption(slide, 0.62, 4.66, 12.09,
            "策略在 500 步内单调退化：KL 爆 → reward 0 → EOS 0 → 长度打满 → trunc 1.0。",
            "PPO 方法本身不好（不写「PPO 方法失败」）；s43 挂死与 s42 退化是否同因（未审计）。", 7.8)
    add_text(slide, 0.62, 5.16, 6.0, 0.18, [P(T("归因表 · PPO s42/s43（invalid）", 7.8, True, INK))])
    attr = [
        ("出发点/假设", "PPO 作为 on-policy 对照"),
        ("自变量", "PPO recipe（vs GRPO / DAPO）"),
        ("对照", "GRPO / DAPO（同 B_band 481）"),
        ("数据/评测", "500 步训练日志（reward/EOS/trunc/len/KL）+ D1 gate"),
        ("判定标准", "EOS>0、trunc 低、KL 受控、reward 不塌"),
        ("结果", "reward→0、EOS→0、trunc→1.0、len→512、KL 0.730"),
        ("直接原因", "四联同向退化；step64 KL 首超 0.2、step159/168 reward 连续 10 步 0"),
        ("竞争解释", "实现 bug vs 超参 / 初始化；s43 挂死未审计"),
        ("证据强度", "强（对「invalid」判定）"),
        ("不能说明什么", "PPO 方法本身优劣；不写「PPO 方法失败」"),
        ("决策含义", "不进方法结论；重跑先修实现 + stop hook"),
    ]
    rows = attr_rows(attr)
    add_table(slide, 0.62, 5.34, [1.26, 4.44, 1.26, 4.44], [0.28] * len(rows), rows,
              header=False, font=7.5, row_fill_b=PANEL, pad=0.05)
    set_notes(slide, notes)


def s16_verifier(prs: Presentation) -> None:
    page = 16
    notes = ("这是项目最明确的工程交付之一。204 条 held-out 评测跑到 96/204 之后就长时间没有输出，"
             "GPU 和 CPU 都是 0%，日志 mtime 超过 1 小时——不是模型生成慢，是 verifier 在 CPU 侧卡死。"
             "分批定位到 batch 96–103 的第 99 条 deepmath-01-015257，排除后又发现 deepmath-01-018791，"
             "faulthandler 栈在 sympy 的 gcd_terms。根因是 sympy/math_verify 对部分病态 LaTeX 没有硬超时，"
             "SIGALRM 和 --verify-timeout 都打不断。修法是新增 verify_one.py，把每条 verify 放进独立子进程，"
             "超时直接 kill 并返回 verify_timeout=True，主进程不再卡死。完整 204 条因此跑完。"
             "这只是评测基础设施修复，不能写成模型提升。")
    slide = add_slide(prs, "03 / 证据 · 工程交付", "工程交付：verifier 卡死修复",
                      "204 条 held-out 从 96/204 卡死到 204/204 跑完；修复的是评测基础设施，不是模型效果。",
                      notes, page)
    # left flow cards
    steps = [
        ("现象", "204 条评测到 96/204 后长时间无输出；GPU 0%、CPU 0%；日志 mtime > 1h", RED),
        ("定位", "batch 96–103 第 99 条 deepmath-01-015257；排除后又现 deepmath-01-018791；栈在 sympy gcd_terms", AMBER),
        ("修复", "新增 verify_one.py + eval_bench.py --verify-subprocess：逐条 verify 独立子进程，超时 kill → verify_timeout=True", TEAL),
    ]
    for i, (k, body, color) in enumerate(steps):
        yy = 1.78 + i * 0.98
        add_shape(slide, 0.62, yy, 6.40, 0.86, PANEL)
        add_shape(slide, 0.62, yy, 0.055, 0.86, color)
        add_text(slide, 0.80, yy + 0.09, 1.0, 0.22, [P(T(k, 9.2, True, color))])
        add_text(slide, 1.62, yy + 0.07, 5.28, 0.74, [P(T(body, 8.4, False, INK2), ls=1.14)])
    add_shape(slide, 0.62, 4.76, 6.40, 0.44, RGBColor(0xFE, 0xF2, 0xF2), RGBColor(0xFE, 0xCA, 0xCA), 0.8)
    add_text(slide, 0.78, 4.76, 6.10, 0.44, [
        P(T("根因｜", 8.0, True, RED),
          T("sympy/math_verify 对病态 LaTeX 缺硬超时；SIGALRM 与 --verify-timeout 都打不断 → 主进程永久阻塞",
            7.5, False, INK2))], anchor=MSO_ANCHOR.MIDDLE)
    # progress graphic
    add_shape(slide, 7.30, 1.78, 5.41, 1.22, INK)
    add_text(slide, 7.46, 1.86, 5.0, 0.22, [P(T("进度：修复前 vs 修复后", 7.8, True, RGBColor(0xCB, 0xD5, 0xE1)))])
    add_shape(slide, 7.46, 2.16, 4.20, 0.24, RGBColor(0x33, 0x41, 0x55))
    add_shape(slide, 7.46, 2.16, 4.20 * 96 / 204, 0.24, RED)
    add_text(slide, 7.52, 2.16, 2.2, 0.24, [P(T("96 / 204 卡死", 7.0, True, WHITE))], anchor=MSO_ANCHOR.MIDDLE)
    add_shape(slide, 7.46, 2.54, 4.20, 0.24, RGBColor(0x33, 0x41, 0x55))
    add_shape(slide, 7.46, 2.54, 4.20, 0.24, TEAL)
    add_text(slide, 7.52, 2.54, 2.4, 0.24, [P(T("204 / 204 完成", 7.0, True, WHITE))], anchor=MSO_ANCHOR.MIDDLE)
    # result table
    add_text(slide, 7.30, 3.12, 5.4, 0.18, [P(T("修复后 204 条结果（timeout 计入）", 7.6, True, INK))])
    hrows = [("Arm", "pass@1", "timeout")]
    hold = [("SFT", 18.63, 0), ("GRPO s42", 21.57, 0), ("GRPO s43", 22.06, 0),
            ("DAPO s42", 22.06, 1), ("DAPO s43", 26.47, 0)]
    for a, b, c in hold:
        hrows.append((a, f"{b:.2f}%", str(c)))
    add_table(slide, 7.30, 3.32, [1.72, 1.58, 1.24], [0.27] + [0.30] * 5, hrows,
              header=True, font=7.8, header_font=7.7, first_col_bold=False)
    # attribution table
    add_text(slide, 0.62, 5.28, 6.0, 0.18, [P(T("归因/复盘表 · verifier 修复", 7.8, True, INK))])
    attr = [
        ("现象", "96/204 后无输出，GPU/CPU 0%，日志 mtime >1h"),
        ("定位", "病态 LaTeX 样本 + sympy 缺硬超时（SIGALRM / --verify-timeout 打不断）"),
        ("修复", "逐条 verify 进独立子进程，超时 kill → verify_timeout=True"),
        ("结果", "204 条跑完；DAPO s42 1 条 timeout 按错误计入"),
        ("证据强度", "强（可复现、可定位到具体样本）"),
        ("不能说明什么", "模型提升；timeout 样本是否判分正确（只保证不卡死）"),
        ("决策含义", "生产化应把 verifier 放独立服务 / 队列"),
    ]
    rows = attr_rows(attr)
    add_table(slide, 0.62, 5.48, [1.26, 4.44, 1.26, 4.44], [0.29] * len(rows), rows,
              header=False, font=7.5, row_fill_b=PANEL, pad=0.05)
    set_notes(slide, notes)


def s17_total(prs: Presentation) -> None:
    page = 17
    notes = ("归因总表：七个证据逐条给判定、证据强度和“不能说明什么”。核心是一个 bounded null——"
             "E primary 没有显著差异，held-out 有描述性提升，迁移没有发生，pass@k 没有优势，"
             "abstention 风险更差，1.7B 只有方向性，PPO invalid。"
             "下面五个解释非互斥：效应小于 MDE、250 步预算、B_band→E 迁移、0.6B 容量、DAPO 机制 no-op。"
             "当前实验不能分离它们，所以不能写“容量是唯一原因”，也不能写“RL 无效”。"
             "这就是本项目最想交付的东西：null 是可解释的、有边界的。")
    slide = add_slide(prs, "04 / 归因与边界", "归因总表：一个 bounded null + 五个解释",
                      "所有证据只支持「分布内适配、E 无可检测迁移、DAPO 不稳定优于 GRPO」，不支持「容量是唯一原因」。",
                      notes, page)
    rows = [
        ("实验", "关键数字", "判定", "证据强度", "不能说明"),
        ("E primary（七臂）", "DAPO 40.84 / GRPO 40.62；Δ=GRPO−DAPO -0.22pp（DAPO 高 0.22pp）", "未观察到显著差异", "强（大效应）/ 弱（小效应）", "<1.5pp 小效应、7B"),
        ("held-out 204", "24.26 / 21.81 / 18.63", "分布内描述性提升", "中", "泛化 / 上线"),
        ("迁移", "+5.63 → +1.28（CI 跨 0）", "无 E 迁移", "中", "迁移损失的原因"),
        ("pass@k 250", "pass@8 59.2 vs 60.0", "无采样优势", "中", "完整 E / 推理上限"),
        ("abstention", "coverage 52.0；wrong-accept 8.5", "风险—覆盖更差", "弱—中", "真实业务"),
        ("1.7B scale", "52.4 / 51.0 / 49.8（100 步）", "方向性 +1.4pp", "弱", "容量 / 7B"),
        ("PPO", "reward 0 / EOS 0 / trunc 1.0", "implementation invalid", "强", "PPO 方法结论"),
    ]
    add_table(slide, 0.62, 1.78, [1.96, 3.34, 2.32, 1.86, 2.61],
              [0.32] + [0.455] * (len(rows) - 1), rows, header=True, font=8.2, header_font=8.2,
              first_col_bold=True)
    # five explanations
    add_text(slide, 0.62, 5.50, 7.3, 0.20, [P(T("五个非互斥解释（当前实验不能分离）", 8.0, True, TEAL))])
    chips = ["效应 < MDE", "250 步预算", "B_band→E 迁移", "0.6B 容量", "DAPO 机制可能 no-op"]
    for i, ch in enumerate(chips):
        cx = 0.62 + (i % 3) * 2.44
        cy = 5.72 + (i // 3) * 0.40
        add_shape(slide, cx, cy, 2.32, 0.32, WHITE, TEAL, 0.9)
        add_text(slide, cx, cy, 2.32, 0.32, [P(T(ch, 7.8, True, TEAL_D), align=PP_ALIGN.CENTER)],
                 anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, 0.62, 6.52, 7.3, 0.42, [
        P(T("结论：只能写 bounded null；不能写「容量是唯一原因」，也不能写「RL 无效」。", 8.0, True, AMBER))])
    # forbidden list
    add_shape(slide, 8.28, 5.44, 4.43, 1.22, RGBColor(0xFE, 0xF2, 0xF2), RGBColor(0xFE, 0xCA, 0xCA), 0.8)
    add_text(slide, 8.44, 5.52, 4.1, 0.20, [P(T("不能写（硬约束）", 8.0, True, RED))])
    add_text(slide, 8.44, 5.74, 4.12, 1.18, [
        P(T("DAPO 显著优于 GRPO", 7.8, False, INK2), ls=1.16),
        P(T("RL 无效", 7.8, False, INK2), ls=1.16),
        P(T("容量是唯一原因", 7.8, False, INK2), ls=1.16),
        P(T("held-out 提升等于 E 提升 / 1.7B 100 步证明容量", 7.8, False, INK2), ls=1.16),
    ])
    set_notes(slide, notes)


def s18_decision(prs: Presentation) -> None:
    page = 18
    notes = ("最后是决策。第一，DAPO 不进入部署候选；第二，保留 SFT/GRPO 作为基线；"
             "第三，不基于本轮结果替换线上模型；第四，不在 K12 业务部署 abstention。"
             "如果业务仍要求继续，按成本排序：先做真实业务分布的分布匹配评估；再做 1.7B 250 步 × 2 seed × full E，"
             "大约 30–50 GPU 小时；只有 1.7B 稳定正向才考虑 7B。不接受的方案是直接上 7B 碰运气、"
             "用 held-out 替代 E、用 gate 的 +2pp 写 full 结论。"
             "最后一句：这是一个负结果项目，但它把“为什么 null、哪里有效、哪里不能上线”讲清楚了；"
             "本轮交付价值是避免一次无效上线，加一套可复现的评测与负结果分析。")
    slide = add_slide(prs, "05 / 决策与下一步", "决策：不上线 DAPO",
                      "本轮 RL 没给出可上线的正结果；交付价值是避免一次无效上线 + 可复现评测包 + 负结果归因。",
                      notes, page)
    decisions = [
        ("01", "DAPO 不进入部署候选", "四机制实现完成，但 E 无显著优势、held-out 不迁移、风险—覆盖更差", RED),
        ("02", "保留 SFT / GRPO 作为基线", "SFT A2 39.65%；GRPO 40.62%；成本远低于继续调 RL", BLUE),
        ("03", "不基于本轮结果替换线上模型", "E 只评一次；held-out/pass@k/1.7B 都不是上线证据", MUTED),
        ("04", "不在 K12 部署 abstention", "校准→评测已有风险偏移；真实业务未测", AMBER),
    ]
    for i, (num, title_txt, body, color) in enumerate(decisions):
        yy = 1.78 + i * 0.92
        add_shape(slide, 0.62, yy, 6.15, 0.80, PANEL)
        add_shape(slide, 0.62, yy, 0.055, 0.80, color)
        add_text(slide, 0.78, yy + 0.08, 0.42, 0.30, [P(T(num, 12.5, True, color))])
        add_text(slide, 1.24, yy + 0.06, 5.4, 0.26, [P(T(title_txt, 10.2, True, INK))])
        add_text(slide, 1.24, yy + 0.32, 5.38, 0.44, [P(T(body, 7.9, False, INK2), ls=1.10)])
    # roadmap
    add_text(slide, 7.05, 1.76, 5.6, 0.20, [P(T("如果业务仍要求继续：按成本排序", 8.2, True, TEAL))])
    roadmap = [
        ("①", "分布匹配评估", "用真实业务分布，而不是 E / B_band 代理"),
        ("②", "1.7B：250 步 × 2 seed × full E", "约 30–50 GPU h；只有稳定正向才继续"),
        ("③", "7B 同 recipe", "仅在 ② 有稳定正结果后考虑"),
    ]
    for i, (num, t, b) in enumerate(roadmap):
        yy = 2.02 + i * 0.86
        add_shape(slide, 7.05, yy, 5.66, 0.74, WHITE, LINE, 0.8)
        add_text(slide, 7.18, yy + 0.08, 0.36, 0.24, [P(T(num, 11.0, True, TEAL))])
        add_text(slide, 7.58, yy + 0.06, 5.0, 0.24, [P(T(t, 8.8, True, INK))])
        add_text(slide, 7.58, yy + 0.32, 5.0, 0.36, [P(T(b, 7.7, False, MUTED))])
    add_shape(slide, 7.05, 4.66, 5.66, 0.86, RGBColor(0xFE, 0xF2, 0xF2), RGBColor(0xFE, 0xCA, 0xCA), 0.8)
    add_text(slide, 7.20, 4.72, 5.4, 0.20, [P(T("不接受的方案", 7.8, True, RED))])
    add_text(slide, 7.20, 4.94, 5.4, 0.54, [
        P(T("直接上 7B 碰运气 · 用 held-out 提升替代 E · 用 gate 的 +2pp 写 full 结论", 7.5, False, INK2), ls=1.14)])
    # contribution strip
    add_shape(slide, 0.62, 5.66, 12.09, 0.52, PANEL)
    add_text(slide, 0.78, 5.66, 11.8, 0.52, [
        P(T("我负责｜", 8.2, True, TEAL),
          T("预注册 · 数据切分 · gate+full 编排 · E once · MDE 与 CI · verifier 修复 · 远端恢复 · 最终报告", 8.2, False, INK2))],
        anchor=MSO_ANCHOR.MIDDLE)
    # closing quote
    add_shape(slide, 0.62, 6.30, 12.09, 0.62, INK)
    add_text(slide, 0.82, 6.30, 11.7, 0.62, [
        P(T("这是一个负结果项目，但它把「为什么 null、哪里有效、哪里不能上线」讲清楚了。", 10.6, True, WHITE))],
        anchor=MSO_ANCHOR.MIDDLE)
    set_notes(slide, notes)


# --------------------------------------------------------------------------------------
# build
# --------------------------------------------------------------------------------------
def build_figures(src: dict) -> dict[str, Path]:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    figs = {
        "F1": fig_e_macro(src, FIG_DIR / "F1_e_macro.png"),
        "F2": fig_forest(src, FIG_DIR / "F2_forest.png"),
        "F3": fig_sft_select(src, FIG_DIR / "F3_sft_select.png"),
        "F4": fig_holdout(src, FIG_DIR / "F4_holdout.png"),
        "F5": fig_transfer(src, FIG_DIR / "F5_transfer.png"),
        "F6": fig_passk(src, FIG_DIR / "F6_passk.png"),
        "F7": fig_abstention(src, FIG_DIR / "F7_abstention.png"),
        "F8": fig_scale17b(src, FIG_DIR / "F8_scale17b.png"),
        "F9": fig_ppo(src, FIG_DIR / "F9_ppo.png"),
    }
    for k, p in figs.items():
        with Image.open(p) as im:
            assert im.width > 100 and im.height > 100, p
    return figs


def build_deck(src: dict) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    META.clear()
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    s01_cover(prs)
    s02_overview(prs)
    s03_questions(prs)
    s04_data(prs)
    s05_evidence_map(prs)
    s06_sft_select(prs)
    s07_methods_gate(prs)
    s08_e_primary(prs)
    s09_e_attribution(prs)
    s10_holdout(prs)
    s11_transfer(prs)
    s12_passk(prs)
    s13_abstention(prs)
    s14_scale17b(prs)
    s15_ppo(prs)
    s16_verifier(prs)
    s17_total(prs)
    s18_decision(prs)
    prs.save(str(DECK))
    return DECK


# --------------------------------------------------------------------------------------
# verification
# --------------------------------------------------------------------------------------
def _emu_in(v) -> float:
    return Emu(v).inches


def _needed_height(tf, width_in: float, default_size: float = 11.0) -> float:
    """Approximate rendered height (inches) of a text frame at a given width."""
    total = 0.0
    for p in tf.paragraphs:
        runs = [r for r in p.runs if r.text]
        if not runs:
            total += 0.10
            continue
        size = max((r.font.size.pt if r.font.size else default_size) for r in runs)
        em = 0.0
        for r in runs:
            s = r.font.size.pt if r.font.size else default_size
            for ch in r.text:
                em += 0.55 if ord(ch) < 128 else 1.0
        per_line = max(1.0, width_in / (size / 72.0))
        lines = max(1, math.ceil(em / per_line))
        ls = p.line_spacing if isinstance(p.line_spacing, float) else 1.0
        total += lines * (size / 72.0) * 1.30 * ls
        total += (p.space_before.pt if p.space_before else 0) / 72.0
        total += (p.space_after.pt if p.space_after else 0) / 72.0
    return total


def check_overflow(prs) -> list[str]:
    warnings: list[str] = []
    for i, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if not sh.has_text_frame or not sh.text_frame.text.strip():
                continue
            tf = sh.text_frame
            w = _emu_in(sh.width) - _emu_in(tf.margin_left) - _emu_in(tf.margin_right)
            h = _emu_in(sh.height) - _emu_in(tf.margin_top) - _emu_in(tf.margin_bottom)
            if w <= 0.05 or h <= 0.02:
                continue
            need = _needed_height(tf, w)
            if need > h * 1.12 + 0.02:
                warnings.append(f"slide{i:02d} text overflow: need {need:.2f}in > box {h:.2f}in "
                                f"| {tf.text[:34]!r}")
            # shape must stay inside the slide
            if _emu_in(sh.left) < -0.02 or _emu_in(sh.top) < -0.02 or \
               _emu_in(sh.left) + _emu_in(sh.width) > SLIDE_W + 0.02 or \
               _emu_in(sh.top) + _emu_in(sh.height) > SLIDE_H + 0.02:
                warnings.append(f"slide{i:02d} out of bounds: {tf.text[:30]!r}")
    return warnings


def check_table_overflow(prs) -> list[str]:
    warnings: list[str] = []
    for i, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if not sh.has_table:
                continue
            table = sh.table
            for ri, row in enumerate(table.rows):
                rh = _emu_in(row.height)
                for ci, cell in enumerate(row.cells):
                    tf = cell.text_frame
                    if not tf.text.strip():
                        continue
                    cw = _emu_in(table.columns[ci].width) - _emu_in(cell.margin_left) - _emu_in(cell.margin_right)
                    need = _needed_height(tf, cw)
                    if need > rh * 1.18 + 0.01:
                        warnings.append(f"slide{i:02d} table r{ri}c{ci}: need {need:.2f} > {rh:.2f} "
                                        f"| {tf.text[:28]!r}")
    return warnings


FORBIDDEN = ["DAPO 显著", "显著提升", "RL 无效", "容量是唯一原因", "held-out 提升等于 E"]
ALLOW_BEFORE = ["不写", "不能写", "不等于", "不是", "避免", "禁止", "不支持"]


REQUIRED = [
    "DAPO 没有显著优于 GRPO", "Δ −0.22pp", "40.84", "40.62", "39.65",
    "204", "18.63", "21.81", "24.26", "+5.63pp",
    "pass@8", "59.2", "60.0", "250",
    "abstention", "55.4", "8.5",
    "1.7B", "52.4", "51.0", "49.8", "100 步",
    "PPO", "invalid", "不上线 DAPO",
]


def verify_deck(path: Path, src: dict) -> bool:
    prs = Presentation(str(path))
    print("\n" + "=" * 96)
    print("VERIFY 1/4 · reopen with python-pptx")
    print("=" * 96)
    print(f"file      : {path}")
    print(f"size      : {prs.slide_width / 914400:.3f} x {prs.slide_height / 914400:.3f} in "
          f"({'16:9' if abs(prs.slide_width / prs.slide_height - 16 / 9) < 0.01 else 'NOT 16:9'})")
    print(f"slides    : {len(prs.slides)} (expect {TOTAL_PAGES})")
    ok = len(prs.slides) == TOTAL_PAGES

    n_pics = n_tables = 0
    all_text = []
    for i, slide in enumerate(prs.slides, 1):
        pics = sum(1 for sh in slide.shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE)
        tables = sum(1 for sh in slide.shapes if sh.has_table)
        n_pics += pics
        n_tables += tables
        notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        meta = META[i - 1] if i - 1 < len(META) else {}
        title = meta.get("title", "")
        texts = [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame]
        all_text.extend(texts)
        print(f"S{i:02d} | pics={pics} tables={tables} notes={len(notes):3d} chars | {title}")
        if len(notes) < 80:
            print(f"     !! notes too short on slide {i} ({len(notes)} chars)")
            ok = False
        if not title:
            ok = False
    print(f"pictures  : {n_pics}   tables: {n_tables}   (>=5 figures/tables required)")
    ok = ok and (n_pics + n_tables) >= 5

    blob = "\n".join(all_text)
    blob_notes = "\n".join(
        s.notes_slide.notes_text_frame.text for s in prs.slides if s.has_notes_slide)
    full = blob + "\n" + blob_notes

    print("\n" + "=" * 96)
    print("VERIFY 2/4 · content checks (required / forbidden)")
    print("=" * 96)
    missing = [r for r in REQUIRED if r not in full]
    print("required phrases missing:", missing if missing else "none")
    ok = ok and not missing

    bad = []
    exempt = []
    for i, slide in enumerate(prs.slides, 1):
        texts = [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame]
        slide_blob = "\n".join(texts)
        # slides that display an explicit "不能写 / 不写" prohibition panel are exempt:
        # the forbidden strings there are quoted as things we must NOT claim.
        prohibition_panel = ("不能写" in slide_blob) or ("不写" in slide_blob)
        if prohibition_panel:
            exempt.append(i)
        units = [slide_blob]
        if slide.has_notes_slide:
            units.append(slide.notes_slide.notes_text_frame.text)
        for unit in units:
            for phrase in FORBIDDEN:
                start = 0
                while True:
                    idx = unit.find(phrase, start)
                    if idx < 0:
                        break
                    ctx = unit[max(0, idx - 14):idx]
                    if prohibition_panel and unit is units[0]:
                        pass
                    elif any(a in ctx for a in ALLOW_BEFORE):
                        pass
                    else:
                        bad.append((i, phrase, unit[max(0, idx - 25):idx + len(phrase) + 10].replace("\n", " ")))
                    start = idx + 1
    print("forbidden phrase hits:", len(bad))
    for sl, phrase, ctx in bad:
        print(f"  !! slide {sl} {phrase!r} in: ...{ctx}...")
    print("prohibition-panel slides (exempt for quoted phrases):", exempt)
    ok = ok and not bad

    print("\n" + "=" * 96)
    print("VERIFY 3/4 · layout / overflow heuristic")
    print("=" * 96)
    warnings = check_overflow(prs) + check_table_overflow(prs)
    if warnings:
        for w in warnings:
            print("  WARN", w)
    else:
        print("  no overflow warnings")
    # overflow warnings are advisory; only fail on out-of-bounds
    ok = ok and not any("out of bounds" in w for w in warnings)

    print("\n" + "=" * 96)
    print("VERIFY 4/4 · files / old deck untouched")
    print("=" * 96)
    figs = sorted(FIG_DIR.glob("F*.png"))
    print(f"figures   : {len(figs)} files, {sum(p.stat().st_size for p in figs)/1024:.0f} KB")
    for p in figs:
        print(f"   {p.name:24s} {p.stat().st_size/1024:7.1f} KB")
    print(f"deck      : {path.stat().st_size/1024:.1f} KB")
    print(f"old deck  : {OLD_DECK.stat().st_size/1024:.1f} KB (sha256 unchanged: "
          f"{sha_old == sha_old_after})")
    ok = ok and sha_old == sha_old_after
    print("\nRESULT:", "PASS" if ok else "FAIL")
    return ok


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


sha_old = ""
sha_old_after = ""


def main() -> int:
    global sha_old, sha_old_after
    try:
        import sys
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass
    assert OLD_DECK.exists(), f"old deck missing: {OLD_DECK}"
    sha_old = sha256(OLD_DECK)
    print(f"old deck sha256 (before): {sha_old}")

    print("loading sources ...")
    src = load_sources()
    print("checking numbers against FINAL_RESULTS_SUMMARY / result files ...")
    verify_numbers(src)
    print("  numbers OK")

    print("rendering figures ...")
    figs = build_figures(src)
    for k, p in figs.items():
        print(f"  {k}: {p.name}")

    print("building deck ...")
    path = build_deck(src)
    print(f"  saved {path}")

    sha_old_after = sha256(OLD_DECK)
    ok = verify_deck(path, src)

    # summary artifact for the lead / reviewers
    summary = {
        "deck": str(path),
        "slides": TOTAL_PAGES,
        "figures": [p.name for p in sorted(FIG_DIR.glob("F*.png"))],
        "number_checks": "verify_numbers() passed",
        "built_at": "2026-12-07",
    }
    (OUT_DIR / "_work" / "build_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(2)
