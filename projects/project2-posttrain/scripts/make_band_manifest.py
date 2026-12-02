"""Gate 重建 B_band 后写 server manifest（rows/sha/limit/seed/model/adapter/commit）。"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--band", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stats", default=None)
    ap.add_argument("--model", default="")
    ap.add_argument("--adapter", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--n1", type=int, default=8)
    ap.add_argument("--lo", type=float, default=0.2)
    ap.add_argument("--hi", type=float, default=0.8)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    rows = [json.loads(x) for x in Path(args.band).read_text(encoding="utf-8").splitlines() if x.strip()]
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "unknown"
    manifest = {
        "git_commit": commit,
        "files": {
            "B_band": {
                "path": args.band,
                "rows": len(rows),
                "sha256": hashlib.sha256(Path(args.band).read_bytes()).hexdigest(),
                "generator": "run_rl_gate.sh -> build_grpo_band.py",
                "limit": args.limit,
                "n1": args.n1,
                "band": [args.lo, args.hi],
                "seed": args.seed,
                "model": args.model,
                "adapter": args.adapter,
            }
        },
    }
    if args.stats and Path(args.stats).exists():
        manifest["band_stats_sha256"] = hashlib.sha256(Path(args.stats).read_bytes()).hexdigest()
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
