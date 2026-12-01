"""RL 阶段共享工具。

边界：本文件只服务 DPO/GRPO/PPO；**不修改也不依赖 SFT 训练逻辑**。
SFT 的 `train_sft.py` / `SFTDataset` 已定稿，RL 侧只复用其 tokenizer 和 adapter。

关键修复：
- 截断 response 时保留尾部（含 `#### answer` 和 EOS），避免 EOS 被右截断；
- 统一 response-only logprob 的 mask 起点：`len(prompt_ids) - 1`；
- 提供 eval 模式下的 generation / logprob 工具，避免 dropout 让 old/new logprob 不一致。
"""

from __future__ import annotations

import torch


def tokenize_prompt_response(
    tokenizer,
    prompt: str,
    response: str,
    max_len: int,
    *,
    add_eos: bool = True,
) -> dict | None:
    """编码 prompt + response，超长时保留 response 尾部以保住 EOS。

    返回：
        {
          "input_ids": [...],
          "labels":    [-100]*prompt_len + response_ids,
          "prompt_len": int,
          "response_ids": [...],
          "truncated": bool,
        }

    规则：
    - prompt 本身放不下 -> None（不截 prompt，避免问题被截断）；
    - response 超预算 -> 取尾部，最后必须是 EOS；
    - 不做“右截断后硬补 EOS”，避免把模型教成中途停止。
    """
    p_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    suffix = tokenizer.eos_token if add_eos else ""
    r_ids = tokenizer((response or "").strip() + suffix, add_special_tokens=False)["input_ids"]
    if len(r_ids) < 2:
        return None

    budget = max_len - len(p_ids)
    if budget < 2:
        return None

    truncated = len(r_ids) > budget
    if truncated:
        # 保留尾部：答案和 EOS 通常在末尾
        r_ids = r_ids[-budget:]

    # 理论上 r_ids 已带 EOS；若 tokenizer 配置异常，显式补一次
    if add_eos and r_ids[-1] != tokenizer.eos_token_id:
        if len(r_ids) >= budget:
            r_ids = r_ids[:-1] + [tokenizer.eos_token_id]
        else:
            r_ids = r_ids + [tokenizer.eos_token_id]

    ids = p_ids + r_ids
    labels = [-100] * len(p_ids) + r_ids
    return {
        "input_ids": ids,
        "labels": labels,
        "prompt_len": len(p_ids),
        "response_ids": r_ids,
        "truncated": truncated,
    }


def response_mask(prompt_len: int, target_len: int, device: str | torch.device = "cuda") -> torch.Tensor:
    """[target_len] 的 float mask；从最后一个 prompt token 的预测开始算 response。

    causal LM 的 target 是 `ids[1:]`，所以第一个 response token 由
    `logits[prompt_len-1]` 预测；mask 也从 `prompt_len-1` 开始。
    """
    mask = torch.zeros(target_len, dtype=torch.float32, device=device)
    start = max(0, prompt_len - 1)
    mask[start:] = 1.0
    return mask


def trim_generated_ids(ids: list[int], eos_id: int) -> tuple[list[int], bool]:
    """截断生成序列到第一个 EOS（含 EOS）；没有 EOS 则原样返回。"""
    for i, token in enumerate(ids):
        if token == eos_id:
            return list(ids[: i + 1]), True
    return list(ids), False


def sequence_logps_from_ids(
    model,
    prompt_ids: list[int],
    response_ids: list[int],
    *,
    requires_grad: bool = False,
) -> tuple[torch.Tensor | None, torch.Tensor | None]:
    """用实际采样 token 计算 response logprob；**不重新 tokenize 文本**。

    这是 GRPO/PPO 的 P0 修复：old/ref/new 必须针对同一组 sampled token。
    response_ids 只应包含真实生成 token（含真实 EOS），不能人工补 EOS。
    """
    if not response_ids:
        return None, None
    ids = list(prompt_ids) + list(response_ids)
    x = torch.tensor([ids], device="cuda")
    ctx = torch.enable_grad() if requires_grad else torch.no_grad()
    with ctx:
        out = model(input_ids=x, attention_mask=torch.ones_like(x))
        logits = out.logits[0, :-1]
        target = torch.tensor(ids[1:], device="cuda", dtype=torch.long)
        logp = torch.log_softmax(logits, dim=-1).gather(1, target[:, None]).squeeze(1)
        mask = response_mask(len(prompt_ids), target.numel(), device=logp.device)
    return logp, mask


def sequence_logps(
    model,
    tokenizer,
    prompt: str,
    response: str,
    max_len: int,
    *,
    requires_grad: bool = False,
) -> tuple[torch.Tensor | None, torch.Tensor | None, dict | None]:
    """单序列 response token logprob。

    返回 (token_logps, mask, item)：
    - token_logps: [T-1]，每个位置预测下一个 token 的 logprob；
    - mask: [T-1]，response 区域为 1；
    - item: tokenize 结果，便于记录长度/截断。
    """
    item = tokenize_prompt_response(tokenizer, prompt, response, max_len)
    if item is None:
        return None, None, None
    ids = item["input_ids"]
    x = torch.tensor([ids], device="cuda")
    ctx = torch.enable_grad() if requires_grad else torch.no_grad()
    with ctx:
        out = model(input_ids=x, attention_mask=torch.ones_like(x))
        logits = out.logits[0, :-1]
        target = torch.tensor(ids[1:], device="cuda", dtype=torch.long)
        logp = torch.log_softmax(logits, dim=-1).gather(1, target[:, None]).squeeze(1)
        mask = response_mask(item["prompt_len"], target.numel(), device=logp.device)
    return logp, mask, item


def eos_hit(token_ids: torch.Tensor, eos_id: int) -> bool:
    """一个生成序列是否包含 EOS（用于 gate 日志）。"""
    return bool((token_ids == eos_id).any().item())


@torch.no_grad()
def evaluate_pass1(
    model,
    tokenizer,
    rows: list[dict],
    *,
    batch_size: int = 4,
    max_new_tokens: int = 512,
    max_prompt_len: int = 1024,
) -> dict:
    """轻量 dev pass@1 评测（只给 RL 早停/gate 用，不替代 P5 eval_bench）。"""
    from eval_verifier import verify

    model.eval()
    tokenizer.padding_side = "left"
    correct, total, lengths, eos_count = 0, 0, [], 0
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        prompts = [r.get("prompt") or "" for r in batch]
        enc = tokenizer(
            prompts,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=max_prompt_len,
        ).to("cuda")
        out = model.generate(
            **enc,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=tokenizer.pad_token_id,
        )
        new = out[:, enc["input_ids"].shape[1] :]
        texts = tokenizer.batch_decode(new, skip_special_tokens=True)
        lengths.extend(int((row != tokenizer.pad_token_id).sum()) for row in new)
        eos_count += int((new == tokenizer.eos_token_id).any(dim=1).sum())
        for r, text in zip(batch, texts):
            ok, _ = verify(text, r.get("answer") or r.get("gold") or "")
            correct += int(bool(ok))
            total += 1
    model.train()
    return {
        "pass@1": correct / max(1, total),
        "n": total,
        "avg_len": sum(lengths) / max(1, len(lengths)),
        "eos_rate": eos_count / max(1, total),
    }
