"""One-shot verifier worker: read one JSON payload from stdin, verify, print JSON.

Used by eval_bench.py --verify-subprocess to isolate pathological predictions that
can hang sympy/math_verify. This worker deliberately does not import torch/cuda.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from eval_verifier import verify  # noqa: E402


def main() -> int:
    payload = json.load(sys.stdin)
    ok, norm = verify(payload.get("pred", ""), payload.get("gold", ""))
    print(json.dumps({"ok": bool(ok), "norm": norm}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
