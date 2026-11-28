"""把偏好对 chosen 转成 BC SFT 数据（只保留 chosen，不用 rejected/ref）。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    n = 0
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.pairs, encoding="utf-8") as f, open(args.out, "w", encoding="utf-8") as g:
        seen = set()
        for line in f:
            r = json.loads(line)
            key = (r["prompt"], r["chosen"])
            if key in seen:
                continue
            seen.add(key)
            g.write(json.dumps({"id": f"bc-{n:05d}", "prompt": r["prompt"],
                                "response": r["chosen"], "answer": r.get("gold"),
                                "source": "dpo_chosen"}, ensure_ascii=False) + "\n")
            n += 1
    print(json.dumps({"pairs": args.pairs, "out": args.out, "rows": n}, ensure_ascii=False))


if __name__ == "__main__":
    main()
