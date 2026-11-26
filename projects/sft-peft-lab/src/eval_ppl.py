"""通用语料 perplexity（遗忘指标）：SFT 前后在同一份 held-out 文本上对比。

输入格式：
  - .jsonl：每行 {"text": "..."}（默认 field=text）
  - .txt：每行当作一段文本
建议用 1MB 左右的中文通用文本（例如课程语料的 held-out 切片）。

用法：
  python src/eval_ppl.py --model D:\\models\\Qwen3-0.6B-Base --file data/general_holdout.jsonl --tag base
  python src/eval_ppl.py --model ... --adapter outputs/a1_lora_r16_all --file ... --tag a1
"""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from utils import PeakMemory, write_json  # noqa: E402


def load_docs(path: Path, field: str):
    if path.suffix == ".jsonl":
        docs = []
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    docs.append(json.loads(line)[field])
        return docs
    with open(path, encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--adapter", default=None)
    p.add_argument("--file", required=True, help="held-out 通用语料 .jsonl/.txt")
    p.add_argument("--field", default="text")
    p.add_argument("--max-len", type=int, default=1024)
    p.add_argument("--limit", type=int, default=0, help="最多用多少段文本，0=全部")
    p.add_argument("--batch-size", type=int, default=4)
    p.add_argument("--tag", default="")
    p.add_argument("--out", default=None)
    args = p.parse_args()

    if not torch.cuda.is_available():
        raise SystemExit("没有检测到 CUDA。")
    path = Path(args.file) if Path(args.file).is_absolute() else ROOT / args.file
    if not path.exists():
        raise SystemExit(f"文件不存在: {path}（先准备一份 held-out 中文通用语料）")
    docs = load_docs(path, args.field)
    if args.limit:
        docs = docs[: args.limit]

    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=torch.bfloat16, attn_implementation="sdpa", trust_remote_code=True
    ).to("cuda")
    if args.adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    # 切块并批量算 NLL
    chunks = []
    for doc in docs:
        ids = tok(doc, add_special_tokens=False)["input_ids"]
        for i in range(0, len(ids), args.max_len):
            chunk = ids[i : i + args.max_len]
            if len(chunk) >= 16:
                chunks.append(chunk)

    mem = PeakMemory()
    mem.__enter__()
    t0 = time.time()
    total_nll = 0.0
    total_tokens = 0
    for i in range(0, len(chunks), args.batch_size):
        batch = chunks[i : i + args.batch_size]
        max_len = max(len(x) for x in batch)
        ids = torch.tensor([x + [tok.pad_token_id] * (max_len - len(x)) for x in batch])
        mask = torch.tensor([[1] * len(x) + [0] * (max_len - len(x)) for x in batch])
        ids = ids.to("cuda")
        mask = mask.to("cuda")
        with torch.no_grad():
            logits = model(input_ids=ids, attention_mask=mask).logits
        # 手动算 NLL（不传 labels）：绕开 peft AdaLoRA 在带 labels 的 forward 里
        # 访问 self.trainable_adapter_name 的 AttributeError
        shift_logits = logits[:, :-1, :].float().reshape(-1, logits.size(-1))
        shift_ids = ids[:, 1:].reshape(-1)
        shift_mask = mask[:, 1:].reshape(-1).bool()
        loss = torch.nn.functional.cross_entropy(shift_logits, shift_ids, reduction="none")
        total_nll += float(loss[shift_mask].sum())
        total_tokens += int(shift_mask.sum())
    elapsed = time.time() - t0
    mem.__exit__()

    ppl = math.exp(total_nll / max(1, total_tokens))
    result = {
        "tag": args.tag,
        "model": args.model,
        "adapter": args.adapter,
        "file": str(path),
        "docs": len(docs),
        "tokens": total_tokens,
        "ppl": ppl,
        "elapsed_seconds": round(elapsed, 1),
        "peak_mem_gb": round(mem.peak_gb, 2),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    out_path = args.out or f"results/ppl_{args.tag or 'base'}.json"
    out_path = Path(out_path) if Path(out_path).is_absolute() else ROOT / out_path
    write_json(out_path, result)
    print("[result]", json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
