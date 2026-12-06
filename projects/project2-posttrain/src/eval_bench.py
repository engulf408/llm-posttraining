"""P1 benchmark/dev 评测（HF generate；vLLM 是后续/可选后端）。

流程：
1. 读 JSONL（prompt + gold answer）；
2. 加载 base + 可选 PEFT adapter；
3. 按 batch 做 greedy 生成（do_sample=False）；
4. 用 `eval_verifier.verify` 判分（支持数值/分数/符号/文本）；
5. 输出 pass@1、format_rate、逐条 preds。

注意：
- 这是 **pass@1** 的 greedy 评测；pass@8 需要另外采样；
- `verify` 返回 `(bool, normalized_gold)`，不要只写 `bool(verify(...))`；
- 评测 prompt 长度上限固定 1024，和训练配置一致。

用法：
  python src/eval_bench.py --model /workspace/models/Qwen3-0.6B-Base-ms \
      --adapter /workspace/outputs/a1_lora_r16 --data data/processed/C.jsonl \
      --out results/eval_a1_C.json --batch-size 8 --max-new-tokens 512
"""

from __future__ import annotations

import argparse
import json
import signal
import subprocess
import sys
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from eval_verifier import backend_info, verify  # noqa: E402


class _VerifyTimeout(Exception):
    pass


def _verify_with_timeout(pred, gold, timeout_s: int):
    """Linux 下用 SIGALRM 防止 verifier 因病理输出无限循环；Windows 直接 verify。"""
    if timeout_s <= 0 or not hasattr(signal, "SIGALRM"):
        ok, norm = verify(pred, gold)
        return ok, norm, False

    def _handler(signum, frame):
        raise _VerifyTimeout()

    old = signal.signal(signal.SIGALRM, _handler)
    signal.setitimer(signal.ITIMER_REAL, float(timeout_s))
    try:
        ok, norm = verify(pred, gold)
        return ok, norm, False
    except _VerifyTimeout:
        return False, "", True
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0.0)
        signal.signal(signal.SIGALRM, old)


def _verify_subprocess(pred, gold, timeout_s: int):
    """Hard-timeout verifier in a separate process; safe against sympy/re hangs."""
    payload = json.dumps({"pred": pred, "gold": gold}, ensure_ascii=False)
    worker = Path(__file__).resolve().parent / "verify_one.py"
    try:
        cp = subprocess.run(
            [sys.executable, str(worker)],
            input=payload,
            text=True,
            capture_output=True,
            timeout=timeout_s if timeout_s > 0 else None,
        )
    except subprocess.TimeoutExpired:
        return False, "", True
    if cp.returncode != 0:
        return False, "", True
    try:
        data = json.loads(cp.stdout.strip().splitlines()[-1])
        return bool(data.get("ok")), data.get("norm", ""), False
    except Exception:
        return False, "", True


def read_jsonl(path):
    """读取 JSONL；空行跳过。"""
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="base 模型路径")
    ap.add_argument("--adapter", default=None, help="PEFT adapter 目录；不填=评测 base")
    ap.add_argument("--data", required=True, help="评测 JSONL（含 prompt/answer）")
    ap.add_argument("--out", required=True, help="结果 JSON 路径")
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--max-new-tokens", type=int, default=512)
    ap.add_argument("--limit", type=int, default=0, help="只评测前 N 条，调试用")
    ap.add_argument("--verify-timeout", type=int, default=10,
                    help="单条 verifier 超时秒数；0=禁用（Linux 用 SIGALRM）")
    ap.add_argument("--verify-subprocess", action="store_true",
                    help="用独立进程跑 verifier，硬超时；用于病理输出")
    args = ap.parse_args()
    from transformers import AutoModelForCausalLM, AutoTokenizer

    # 1) 数据
    rows = read_jsonl(args.data)
    if args.limit:
        rows = rows[: args.limit]

    # 2) tokenizer / 模型
    # left padding 是 HF generate 批量生成的常见要求：新增 token 从右侧续写
    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=False)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.bfloat16,
                                                 device_map={"": 0}, trust_remote_code=False)
    if args.adapter:
        # adapter 只改变部分权重；base 保持冻结
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    # 3) 逐 batch greedy 生成
    preds = []
    verify_timeouts = 0
    t0 = time.time()
    for i in range(0, len(rows), args.batch_size):
        batch = rows[i : i + args.batch_size]
        prompts = [r.get("prompt") or r.get("question") for r in batch]
        enc = tok(prompts, return_tensors="pt", padding=True, truncation=True, max_length=1024).to("cuda")
        with torch.inference_mode():
            out = model.generate(**enc, max_new_tokens=args.max_new_tokens, do_sample=False,
                                 pad_token_id=tok.pad_token_id)
        # 只保留新生成 token，避免把 prompt 也解码进去
        new = out[:, enc["input_ids"].shape[1]:]
        texts = tok.batch_decode(new, skip_special_tokens=True)
        for r, text in zip(batch, texts):
            # 注意：verify 返回 (bool, normalized_gold)，必须解包后再判 truthiness
            ok, norm_gold, timed_out = (
                _verify_subprocess(text, r.get("answer") or r.get("gold") or "", args.verify_timeout)
                if args.verify_subprocess
                else _verify_with_timeout(text, r.get("answer") or r.get("gold") or "", args.verify_timeout)
            )
            verify_timeouts += int(timed_out)
            preds.append({"id": r.get("id"), "ok": bool(ok), "gold_norm": norm_gold,
                          "verify_timeout": timed_out,
                          "pred": text[:2000], "prompt": prompts[batch.index(r)][:200]})
        print(f"eval {len(preds)}/{len(rows)} elapsed={time.time()-t0:.1f}s", flush=True)

    # 4) 汇总指标
    correct = sum(p["ok"] for p in preds)
    out = {"model": args.model, "adapter": args.adapter, "data": args.data,
           "n": len(preds), "pass@1": correct / max(1, len(preds)),
           "verify_timeouts": verify_timeouts,
           "format_rate": sum(1 for p in preds if "####" in p["pred"] or "\\boxed" in p["pred"]) / max(1, len(preds)),
           "seconds": round(time.time() - t0, 1), "backend": backend_info(), "preds": preds}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    # 逐条 preds 单独落盘，便于审计/重算（报告主表只读聚合 JSON）
    (Path(args.out).with_suffix(".preds.jsonl")).write_text(
        "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in preds), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "preds"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
