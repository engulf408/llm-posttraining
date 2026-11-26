# 项目 1 实验手册：PEFT 家族 SFT 消融（Qwen3-0.6B-Base / 单卡 12G）

> 状态：可执行版。按"冒烟测试 → 小规模调参 → 主实验 → 补充实验"的顺序做，不要一上来跑全量。
> 对应简历项目名建议：**《Qwen3-0.6B-Base 上 PEFT 家族 SFT 消融：LoRA/DoRA/AdaLoRA/QLoRA vs 全参》**
> 前置：项目 1 是项目 2（GRPO × LoRA）的基线，最优配置会直接当项目 2 的冷启动模型。

---

## 0. 项目卡片

| 项 | 内容 |
|---|---|
| 要回答的问题 | 固定算力预算下，SFT 阶段该选哪种 PEFT？加在哪些层？rank 多大？代价是什么？ |
| 周期 | 7–9 天（按每天 2–3 小时） |
| 算力 | 本机 5070 12G 跑 LoRA/DoRA/AdaLoRA；全参和 QLoRA 可租 4090（约 ¥1.2–1.9/时，几小时） |
| 产物 | 可复现仓库 + 一张结论表 + 一页报告 + 简历 bullet + 3 分钟讲稿 |
| 一句话卖点 | "我不是知道 LoRA，我是实测过它和 DoRA/QLoRA/全参在 0.6B 上的代价结构。" |

---

## 1. 研究问题与假设

**把"了解一下 PEFT"变成 5 个可验证的问题：**

| 编号 | 研究问题 | 假设（先写下来，实验后对照） | 判定方式 |
|---|---|---|---|
| RQ1 | PEFT 相对全参的效果差距多大？ | H1：全参最好，LoRA rank 足够时接近全参，差距在数学任务上更明显 | GSM8K 差值 + 参数量占比 |
| RQ2 | rank 的边际收益和饱和点在哪？ | H2：r 从 8→16 提升明显，16→64 收益递减；再大可能变慢但不涨 | rank sweep 曲线 |
| RQ3 | 适配位置：attention 还是 MLP？ | H3：MLP（gate/up/down）对推理任务更关键，只加 q,v 明显差 | 放置消融 |
| RQ4 | 变体（DoRA/AdaLoRA/QLoRA）性价比如何？ | H4：DoRA 同 rank 略好但更慢；QLoRA 显存省最多但小模型折损更明显 | 效果-显存-时间三维对比 |
| RQ5 | 遗忘与部署开销？ | H5：LoRA 遗忘最少，全参遗忘最多；merge 后推理无额外开销 | 通用能力指标 + merge 前后 tokens/s |

> 写假设很重要：面试时你可以说"我预期 X，实测是 Y，因为 Z"。没有假设的实验叫"跑了一下"。

---

## 2. 环境与底座

```bash
# 你已有的 qwen 环境（torch 2.11+cu128，已确认可用）
conda activate qwen
pip install -U peft accelerate datasets bitsandbytes transformers
# 国内下载模型
set HF_ENDPOINT=https://hf-mirror.com
```

### 2.1 底座选型决策（已定 2026-11-24）

| 角色 | 模型 | 用途 | 说明 |
|---|---|---|---|
| 主底座 | `Qwen/Qwen3-0.6B-Base` | 项目 1 全部实验 + 项目 2 的 SFT 冷启动 | 28 层 / 16Q:8KV / 32K 上下文 / Apache-2.0；bf16 约 1.2GB；base 版本才能看出 SFT/PEFT 差异 |
| 备选 | `Qwen/Qwen2.5-1.5B-Instruct` | 项目 2 门槛未通过时切换 | 已有较强数学能力，RLVR 信号充足；24G 上 LoRA 可跑 |
| 上界参考 | `Qwen/Qwen3-0.6B`（官方 post-trained） | 只评测，不训练 | 报告里做"官方后训练 vs 我们 SFT+RL"的差距分析 |
| 可选消融 | `Qwen/Qwen2.5-1.5B`（base） | 项目 1 结论跨规模验证 | 若时间允许，1–2 组即可 |

> 命名坑：`Qwen3-0.6B` 是官方**后训练**模型，`Qwen3-0.6B-Base` 才是**基座**。项目 1 必须用 `-Base`；如果误用后训练版本，SFT 提升空间被压缩、PEFT 差异不明显。

下载（国内）：

```bash
# 方式一：hf-mirror
set HF_ENDPOINT=https://hf-mirror.com
huggingface-cli download Qwen/Qwen3-0.6B-Base --local-dir D:\models\Qwen3-0.6B-Base
# 方式二：ModelScope（国内推荐）
pip install modelscope
modelscope download --model Qwen/Qwen3-0.6B-Base --local_dir D:\models\Qwen3-0.6B-Base
```

加载后先跑一次"身份核对"，结果写进报告（顺手确认 tokenizer/EOS）：

```python
from transformers import AutoConfig, AutoTokenizer, AutoModelForCausalLM
import torch

mid = r"D:\models\Qwen3-0.6B-Base"
cfg = AutoConfig.from_pretrained(mid)
tok = AutoTokenizer.from_pretrained(mid)
model = AutoModelForCausalLM.from_pretrained(mid, torch_dtype=torch.bfloat16)
print("model_type:", cfg.model_type)
print("layers:", cfg.num_hidden_layers, "hidden:", cfg.hidden_size,
      "heads:", cfg.num_attention_heads, "kv_heads:", cfg.num_key_value_heads,
      "tie:", cfg.tie_word_embeddings, "vocab:", cfg.vocab_size)
print("params(M):", sum(p.numel() for p in model.parameters()) / 1e6)
print("eos:", tok.eos_token, "| chat_template:", bool(tok.chat_template))
# 预期：layers=28, heads=16, kv_heads=8, tie=True（Qwen3-0.6B 官方配置）
```

> 注意：`tokenizer.eos_token` 通常是 `<|endoftext|>`，SFT 时把 EOS 加在 response 末尾。base 模型不要用 chat template，用 §3 的纯文本模板。
- 本地 12G：LoRA/DoRA/AdaLoRA 用 bf16；全参和 QLoRA 建议租 4090 跑（几小时）。
- 训练框架：直接用 HF `Trainer` 或你课程里手写的 PyTorch 循环都行；**建议手写**，这样你能在面试里讲清每一步（`loss = model(**batch).loss`，labels 里 prompt 部分是 -100）。

---

## 3. 数据

**数据集**：GSM8K（train 7.5k / test 1.3k），用 `datasets` 加载 `openai/gsm8k`（`main` 配置）。
**格式**：纯文本模板（Qwen3 base 没有 chat template，不要硬套）：

```
问题：{question}
请逐步推理，并在最后一行以 #### 给出最终答案。
答案：{solution}          ← solution 本身已以 "#### N" 结尾
<|endoftext|>
```

**response-only loss mask**（你课程 SFT 脚本里已经有类似逻辑，直接迁移）：

```python
def encode(tok, question, solution, max_len=768):
    prompt = ("问题：" + question.strip() +
              "\n请逐步推理，并在最后一行以 #### 给出最终答案。\n答案：")
    resp = solution.strip() + tok.eos_token
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    r = tok(resp, add_special_tokens=False)["input_ids"]
    ids = (p + r)[:max_len]
    labels = ([-100] * len(p) + r)[:max_len]   # prompt 不算 loss
    return ids, labels
```

- 超长样本：GSM8K 解大多 < 600 token，`max_len=768` 够；截断时保证 response 不被截掉（先截 prompt 或直接丢弃）。
- 污染检查（必做，写进报告）：GSM8K test 与 train 的 13-gram 重叠率应为 0，证明你的评测干净。

```python
def ngrams(text, n=13):
    toks = text.split()
    return {" ".join(toks[i:i + n]) for i in range(len(toks) - n + 1)}

train_ng = set().union(*(ngrams(s) for s in train_solutions))
leak = sum(1 for t in test_solutions if ngrams(t) & train_ng)
print("13-gram 泄漏率:", leak / len(test_solutions))
```

---

## 4. 统一训练协议（公平性协议）

**不控制变量，结论就是错的。** 所有组固定：

| 超参 | 值 | 说明 |
|---|---|---|
| max_len | 768 | 固定 |
| 有效 batch | 32（per_device 4 × 累积 8） | 5070 显存紧张时 per_device 2 × 累积 16 |
| epochs | 2 | 先看 loss 曲线决定是否 3 |
| 学习率策略 | cosine + 3% warmup | 各方法单独小 sweep 选最优（见下） |
| dtype | bf16 | 5070 支持 |
| seed | 42（主配置再跑 1 个 seed 报方差） | 全参/QLoRA 只跑 1 个 seed |
| 评测 | greedy decoding | 与 RL 的 pass@k 区分开，先报 pass@1 |

**学习率公平性**：LoRA/DoRA/AdaLoRA 常用 1e-4~2e-4，全参常用 2e-5~5e-5，直接对比会不公平。协议：
1. 每种方法在 500 条训练样本上跑 `lr ∈ {5e-5, 1e-4, 2e-4}`（全参 {1e-5, 2e-5, 5e-5}），各 1 epoch（约 1–2 分钟/次）；
2. 用 GSM8K dev（从 train 划 200 条做 dev，不碰 test）选最优 lr；
3. 用最优 lr 跑全量，报告时注明"已按方法调 lr"。

---

## 5. 实验矩阵

### 主表（A 组）

| 组 | 方法 | 关键配置 | 显存预期 |
|---|---|---|---|
| A0 | 底座 | 不训练，只评测 | — |
| A1 | LoRA | r=16, α=32, all-linear | 低（12G 可跑） |
| A2 | LoRA | r=64, α=128, all-linear | 低 |
| A3 | DoRA | r=16, α=32, all-linear | 中 |
| A4 | AdaLoRA | init_r=32→target_r=16, all-linear | 中 |
| A5 | QLoRA | 4bit NF4 + r=16 | 最低（租 4090 更稳） |
| A6 | 全参 | — | 高（租 4090） |

### 放置消融（B 组，固定 r=16）

| 组 | target_modules |
|---|---|
| B1 | `["q_proj", "v_proj"]` |
| B2 | `["q_proj","k_proj","v_proj","o_proj"]` |
| B3 | `["gate_proj","up_proj","down_proj"]`（仅 MLP） |

### 推荐执行量

- 必做：A0/A1/A2/A3/A6 + B2。**6 组即可支撑一个完整的简历项目。**
- 加分：B1/B3（放置结论）、A4/A5（变体）、第二个 seed。

### 各方法配置代码

```python
from peft import LoraConfig, AdaLoraConfig, get_peft_model, prepare_model_for_kbit_training

ALL_LINEAR = ["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"]
ATTN = ["q_proj","k_proj","v_proj","o_proj"]
MLP  = ["gate_proj","up_proj","down_proj"]

def lora_cfg(r=16, dora=False, targets=ALL_LINEAR):
    return LoraConfig(r=r, lora_alpha=2*r, lora_dropout=0.05, bias="none",
                      target_modules=targets, task_type="CAUSAL_LM",
                      use_dora=dora)

def adalora_cfg(total_steps, targets=ALL_LINEAR):
    return AdaLoraConfig(init_r=32, target_r=16, tinit=100, tfinal=total_steps - 50,
                         deltaT=10, lora_alpha=32, lora_dropout=0.05, bias="none",
                         target_modules=targets, task_type="CAUSAL_LM",
                         total_step=total_steps, orth_reg_weight=0.5)

# QLoRA
bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                         bnb_4bit_use_double_quant=True,
                         bnb_4bit_compute_dtype=torch.bfloat16)
model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3-0.6B-Base",
        quantization_config=bnb, device_map={"": 0})
model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
model = get_peft_model(model, lora_cfg(16))
```

> peft 版本差异会导致 API 细节不同（尤其 AdaLoRA 的 `total_step`、DoRA 的 merge 支持）。**每组先跑 20 步冒烟测试**，别等到全量才报错。

---

## 6. 评测协议

**必做指标（6 个）**

1. **GSM8K test pass@1**（greedy）：答案抽取 + 数值比较。
2. **格式错误率**：没有输出 `####`、或答案抽取失败的样本占比。
3. **平均输出长度**：观察格式/啰嗦程度。
4. **通用能力**：held-out 中文通用语料 ppl（必做）；C-Eval 200 题 0-shot（选做）。
5. **显存峰值**：`torch.cuda.max_memory_allocated()`。
6. **训练耗时** 与 **tokens/s**。

**加分指标**

7. merge 前后推理 tokens/s（LoRA/DoRA）；
8. 可训练参数量与占比；
9. 第二个 seed 的 GSM8K 方差。

**答案抽取**

```python
import re
def extract_pred(text):
    m = re.findall(r"####\s*(-?[\d,]+(?:\.\d+)?)", text)
    if m:
        return m[-1].replace(",", "").rstrip(".")
    nums = re.findall(r"-?\d[\d,]*(?:\.\d+)?", text)   # 兜底：最后一个数
    return nums[-1].replace(",", "") if nums else None

def is_correct(pred, gold):
    if pred is None: return False
    try: return abs(float(pred) - float(gold)) < 1e-4
    except ValueError: return False
```

**推理设置**：`do_sample=False, max_new_tokens=512, pad_token_id=tok.pad_token_id`。test 全量 1319 题，5070 上批量 8–16 约 5–10 分钟，够用。

**通用能力**：选 1–2MB 中文通用文本（如维基片段，held-out），算 ppl；C-Eval 用 4 个科目 × 50 题，0-shot 对每个选项算 logprob 取最大。

---

## 7. 执行顺序（关键：先小后大）

1. **Day 1 冒烟**：50 条数据 + 20 步，把 A1 跑通；确认 loss 下降、labels mask 正确（打印一条样本的 labels，prompt 部分应全是 -100）。
2. **Day 2 评测脚本**：在 A0（底座）上跑通 eval，得到 base pass@1；确认答案抽取正确率（抽样 20 条人工看）。
3. **Day 3 lr 小 sweep**：A1/A3/A6 各 3 个 lr × 500 条，选最优。
4. **Day 4–5 主表**：A1/A2/A3/A6 全量（本地+租卡），每组记录 6 个指标。
5. **Day 6 放置消融**：B1/B2/B3（r=16）。
6. **Day 7 补充**：A4/A5 + 第二 seed + merge 测速。
7. **Day 8 报告**：主表 + Pareto 图 + 3 条结论 + 失败案例；README 整理。
8. **Day 9 复用**：把最优配置导出，作为项目 2 的 SFT 冷启动模型。

---

## 8. 仓库结构

```
sft-peft-lab/
├── README.md                 # 动机/方法/结果表/复现命令/显存耗时
├── requirements.txt
├── data/
│   ├── prepare_gsm8k.py      # 构造 train/dev/test jsonl
│   └── check_contamination.py
├── src/
│   ├── train_sft.py          # --method lora|dora|adalora|qlora|full --targets ... --r ...
│   ├── eval_gsm8k.py
│   ├── eval_ppl.py
│   └── utils.py              # encode / extract_pred / 显存统计
├── configs/
│   ├── a1_lora_r16_all.yaml
│   └── ...
├── scripts/
│   ├── run_smoke.sh
│   └── run_all.sh
├── results/
│   ├── metrics.jsonl         # 每次运行 append 一条
│   └── main_table.md
└── reports/
    └── report.md
```

**记录规范**：每次运行输出一条 json：

```json
{"run_id":"a1_lora_r16_lr1e-4_s42","method":"lora","r":16,"targets":"all",
 "lr":0.0001,"seed":42,"trainable_params":1234567,
 "gsm8k_acc":0.0,"format_err_rate":0.0,"avg_len":0.0,"gen_ppl":0.0,
 "peak_mem_gb":0.0,"train_min":0.0,"tokens_per_sec":0.0}
```

---

## 9. 结果表模板（跑完填）

| 配置 | 可训练参数 | GSM8K ↑ | 格式错误率 ↓ | 平均长度 | 通用 ppl ↓ | 显存峰值 | 训练时长 | tokens/s |
|---|---|---|---|---|---|---|---|---|
| A0 底座 | — | | | | | — | — | — |
| A1 LoRA r16 all | | | | | | | | |
| A2 LoRA r64 all | | | | | | | | |
| A3 DoRA r16 | | | | | | | | |
| A4 AdaLoRA | | | | | | | | |
| A5 QLoRA r16 | | | | | | | | |
| A6 全参 | | | | | | | | |
| B1 q,v | | | | | | | | |
| B2 attn | | | | | | | | |
| B3 MLP only | | | | | | | | |

**分析框架**
1. **Pareto 图**：横轴显存峰值（或训练时长），纵轴 GSM8K —— 直接看出"性价比前沿"。
2. **rank 曲线**：r vs GSM8K，找饱和点。
3. **放置对比**：B1/B2/B3 谁掉点最多 → 联系 SwiGLU/MLP 的结构解释。
4. **结论三条**（示例格式）：
   - 12G 单卡首选 LoRA r=16 all-linear：显存 `X`G、耗时 `Y`min，GSM8K 达到全参的 `Z%`；
   - rank 从 8→16 收益 `a` 点，16→64 仅 `b` 点，**rank 不是越大越好**；
   - 只适配 attention 掉 `c` 点，适配 MLP 基本追平 all-linear，**数学推理更依赖 MLP 层**。
5. **失败案例**：AdaLoRA 掉点/QLoRA 训崩/DoRA merge 报错，写清楚现象和修复。

---

## 10. 简历 bullet 与 3 分钟讲稿

**简历（2–3 条）**
- 在 Qwen3-0.6B-Base 上系统对比 LoRA（r=8/16/64）、DoRA、AdaLoRA、QLoRA 与全参 SFT 共 `N` 组配置，给出单卡 12G 最优后训练配置，GSM8K 达到全参的 `__%`、显存降低 `__%`。
- 通过目标模块消融定位 MLP 适配（gate/up/down）对数学推理的关键作用：仅适配 attention 掉 `__` 点，适配 MLP 基本追平 all-linear。
- 建立统一评测与记录协议（答案抽取/格式错误率/通用 ppl/显存/吞吐），完成 `__` 次可复现实验，仓库一键复现。

**3 分钟讲稿（背熟）**
> "我做的项目是回答一个工程问题：单卡做后训练 SFT，PEFT 该怎么选。我先固定了训练协议，然后对每种方法单独调学习率保证公平，比较了 6 种配置。结论有三点：第一，12G 卡上 LoRA r=16 all-linear 是最优解，达到全参的 96%（举例）；第二，rank 有饱和点，16→64 只涨 0.4 点；第三，只适配 attention 会掉 3 个点，说明数学推理更依赖 MLP 层。我还发现 …… 失败案例。这个项目的代码和全部实验记录都在 GitHub。"

---

## 11. 面试追问（准备到能说 30 秒/条）

1. LoRA 的 A/B 初始化？为什么 B 初始化为 0？α/r 缩放的作用？
2. rank 怎么选？为什么 rank 不是越大越好？（显存、过拟合、梯度）
3. target modules 怎么选？全加 vs 只加 q,v？
4. DoRA 权重分解公式？和 LoRA 的参数量/速度差异？
5. AdaLoRA 怎么算重要性、怎么分配 rank？为什么最后固定 target_r？
6. QLoRA 的 NF4、双量化、分页优化器分别解决什么？小模型上折损为什么更明显？
7. LoRA 会"学得少、忘得少"吗？你的通用 ppl 实验支持吗？
8. merge_and_unload 做了什么？merge 后精度有变化吗？
9. 你的评测怎么防泄漏？（13-gram、train/dev/test 划分）
10. 为什么 loss 只在 response 上算？如果 prompt 也算会怎样？

---

## 12. 常见坑（按踩坑概率排序）

1. **labels mask 错**：prompt 部分没设 -100，loss 下降但模型学不会生成 → 打印一条样本的 labels 检查。
2. **padding 方向**：生成式模型用 `tokenizer.padding_side="right"` 训练、生成时注意与 `pad_token_id` 一致。
3. **学习率不公**：LoRA 用 1e-4、全参也用 1e-4 → 全参直接崩，结论作废。
4. **显存测量错误**：要 `reset_peak_memory_stats()` 后再测；区分 allocated 与 reserved。
5. **AdaLoRA 的 total_step 对不上**：它需要训练总步数，边训边改 batch 会报错。
6. **DoRA 版本**：老版本 peft 不支持 `use_dora` 或 merge，先 `pip show peft` 确认版本，冒烟测试。
7. **QLoRA 的假显存**：4bit 权重省显存，但激活和 KV 还是 bf16；batch 别开太大。
8. **merge 后没重测**：merge 前后都评一次，确认掉点/不掉点且推理提速。
9. **生成不看输出**：eval 只看 accuracy 不看样本，格式错误率会被忽略；一定抽 20 条人工看。
10. **只跑一个 seed 下结论**：主配置至少 2 个 seed，差异小于方差时要诚实写"无显著差异"。
11. **数据泄漏**：GSM8K test 混进训练是硬伤，务必跑 13-gram 检查并写进报告。
12. **Windows + 4bit**：bitsandbytes 在 Windows/5070 上可能装不上，别硬折腾，租 Linux 4090 跑 QLoRA。

---

## 13. 时间与算力估算

| 任务 | 时间 | 算力 |
|---|---|---|
| 冒烟 + 评测脚本 | 1 天 | 本地 5070 |
| lr 小 sweep（18 次 × 500 条） | 0.5 天 | 本地 |
| A1/A2/A3 全量（各 10–15 min × 2 seed） | 1 天 | 本地 |
| A6 全参 + A5 QLoRA | 2–3 小时 | 租 4090（约 ¥10–20） |
| 放置消融 B1/B2/B3 | 1 天 | 本地 |
| 报告 + README | 1 天 | — |

总计约 **7–9 天、¥20–50 租卡成本**。这是整个计划里最便宜、最快能产出的项目。

---

## 14. 与项目 2 的衔接

- 项目 1 产出的最优 SFT 配置（方法 + rank + 放置）直接当**项目 2 的 GRPO 冷启动模型**。
- 项目 1 的评测脚本（`eval_gsm8k.py`）在项目 2 里复用为"每 50 step 评测"。
- 项目 1 的"显存-效果 Pareto"方法，在项目 2 变成"rank-效果-稳定性"分析，两个项目共用一套实验方法论，讲起来是一条线。
```
