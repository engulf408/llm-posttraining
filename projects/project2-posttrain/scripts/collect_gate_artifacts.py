"""Collect gate artifacts into reports/evidence/gate/ and append runs index (no GPU)."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import time
from pathlib import Path

FILES = ("versions.json", "gate_summary.json", "gate_decision.json", "band_stats.json")


def _git_short() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return "nogit"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True, help="server RL_GATE_OUT")
    ap.add_argument("--reports", default="reports/evidence/gate")
    ap.add_argument("--index", default="results/runs/runs_index.json")
    ap.add_argument("--band-manifest", default=None)
    ap.add_argument("--kind", default="gate")
    ap.add_argument("--stage", default="gate")
    ap.add_argument("--seed", default="42")
    args = ap.parse_args()
    src, dst = Path(args.runs), Path(args.reports)
    dst.mkdir(parents=True, exist_ok=True)
    copied = []
    for name in FILES:
        p = src / name
        if p.exists():
            shutil.copy2(p, dst / name)
            copied.append(name)
    if args.band_manifest and Path(args.band_manifest).exists():
        shutil.copy2(args.band_manifest, dst / "B_band_manifest.json")
        copied.append("B_band_manifest.json")
    decision = None
    dpath = dst / "gate_decision.json"
    if dpath.exists():
        decision = json.loads(dpath.read_text(encoding="utf-8")).get("gate_decision")
    idx_p = Path(args.index)
    idx_p.parent.mkdir(parents=True, exist_ok=True)
    idx = json.loads(idx_p.read_text(encoding="utf-8")) if idx_p.exists() else {"runs": []}
    idx["runs"].append({
        "run_id": "%s_%s_s%s_%s_%s" % (
            args.kind, args.stage, args.seed, _git_short(), time.strftime("%Y%m%d-%H%M%S")
        ),
        "kind": args.kind,
        "source": str(src),
        "copied": copied,
        "gate_decision": decision,
    })
    idx_p.write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"copied": copied, "gate_decision": decision, "index": str(idx_p)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
