"""Fill gate versions.json with provenance from reports/evidence/VERSIONS_MANIFEST.json."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--versions", required=True)
    ap.add_argument("--manifest", default="reports/evidence/VERSIONS_MANIFEST.json")
    args = ap.parse_args()
    vp, mp = Path(args.versions), Path(args.manifest)
    if not vp.exists():
        raise SystemExit(f"missing {vp}")
    v = json.loads(vp.read_text(encoding="utf-8"))
    m = json.loads(mp.read_text(encoding="utf-8"))
    v["provenance"] = {
        "base_model": m.get("base_model"),
        "tokenizer": m.get("tokenizer"),
        "sft_adapter": m.get("sft_adapter"),
        "dpo_pairs": m.get("dpo_pairs"),
        "git": m.get("git"),
    }
    vp.write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"filled {vp}")


if __name__ == "__main__":
    main()
