"""Gate contract check: ensure full only starts from the current gate/config."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--decision", required=True)
    ap.add_argument("--versions", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--pairs-sha-prefix", required=True)
    ap.add_argument("--bband-sha-prefix", required=True)
    args = ap.parse_args()
    d = json.loads(Path(args.decision).read_text(encoding="utf-8"))
    v = json.loads(Path(args.versions).read_text(encoding="utf-8"))
    errors = []
    if d.get("gate_decision") != "PASS":
        errors.append(f"decision={d.get('gate_decision')}")
    if str(v.get("git_tag", "")) != args.tag:
        errors.append(f"git_tag={v.get('git_tag')} != {args.tag}")
    if str(v.get("git_commit", "")) != args.commit:
        errors.append(f"git_commit={v.get('git_commit')} != {args.commit}")
    pairs = str(v.get("pairs", ""))
    if "dpo_pairs_06b_band.jsonl" not in pairs:
        errors.append(f"pairs={pairs}")
    psha = str(v.get("pairs_sha256", ""))
    if not psha.startswith(args.pairs_sha_prefix):
        errors.append(f"pairs_sha256={psha} != {args.pairs_sha_prefix}...")
    dirty = v.get("git_dirty")
    if dirty not in (0, False, "0", "false", None):
        errors.append(f"git_dirty={dirty}")
    bsha = str((v.get("data_sha256") or {}).get("B_band", ""))
    if not bsha.startswith(args.bband_sha_prefix):
        errors.append(f"B_band sha={bsha} != {args.bband_sha_prefix}...")
    if errors:
        print("GATE_CONTRACT_FAIL: " + "; ".join(errors), file=sys.stderr)
        return 1
    print("GATE_CONTRACT_PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
