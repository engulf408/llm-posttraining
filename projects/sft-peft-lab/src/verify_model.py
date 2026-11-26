"""核对下载到本地的是不是正确的 Qwen3-0.6B-Base（28 层 / 16Q:8KV / tie embedding）。

用法：
  python src/verify_model.py --model D:\\models\\Qwen3-0.6B-Base
预期输出（Qwen3-0.6B 官方配置）：
  model_type=qwen3  layers=28  hidden=1024  heads=16  kv_heads=8  tie=True  params≈0.6B
"""

import argparse

import torch
from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="D:/models/Qwen3-0.6B-Base")
    args = p.parse_args()

    cfg = AutoConfig.from_pretrained(args.model, trust_remote_code=True)
    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.bfloat16, trust_remote_code=True)

    print("model_type:", cfg.model_type)
    print(
        "layers:", cfg.num_hidden_layers,
        "| hidden:", cfg.hidden_size,
        "| heads:", cfg.num_attention_heads,
        "| kv_heads:", getattr(cfg, "num_key_value_heads", None),
        "| tie:", getattr(cfg, "tie_word_embeddings", None),
        "| vocab:", cfg.vocab_size,
    )
    print(f"params(M): {sum(p.numel() for p in model.parameters()) / 1e6:.1f}")
    print("eos:", tok.eos_token, "| bos:", tok.bos_token, "| pad:", tok.pad_token)
    print("chat_template:", "有" if tok.chat_template else "无（base 模型正常）")
    print("\n核对要点：layers=28, heads=16, kv_heads=8, tie=True, params≈600M；"
          "如果 layers=18 之类，说明你拿到的是课程里手写的模型，不是官方基座。")


if __name__ == "__main__":
    main()
