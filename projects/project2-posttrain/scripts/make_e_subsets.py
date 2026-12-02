"""从 E.jsonl 派生 E_math500 / E_gsmsymbolic / E_livemathbench，并写 manifest。"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/processed/E.jsonl")
    ap.add_argument("--out-dir", default="data/processed")
    ap.add_argument("--manifest", default="data/manifests/E_subsets_manifest.json")
    args = ap.parse_args()
    rows = [json.loads(x) for x in Path(args.data).read_text(encoding="utf-8").splitlines() if x.strip()]
    out = Path(args.out_dir)
    mapping = {"math500": "E_math500.jsonl", "gsmsymbolic": "E_gsmsymbolic.jsonl", "livemathbench": "E_livemathbench.jsonl"}
    manifest = {"source": args.data, "source_sha256": hashlib.sha256(Path(args.data).read_bytes()).hexdigest(), "subsets": {}}
    for source, name in mapping.items():
        sub = [r for r in rows if r.get("source") == source]
        p = out / name
        with open(p, "w", encoding="utf-8") as f:
            for r in sub:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        manifest["subsets"][name] = {
            "source_filter": source,
            "rows": len(sub),
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        }
        print(name, len(sub))
    Path(args.manifest).parent.mkdir(parents=True, exist_ok=True)
    Path(args.manifest).write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
