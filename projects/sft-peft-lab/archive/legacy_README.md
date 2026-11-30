# 项目 1：Qwen3-0.6B-Base 上的 PEFT SFT 消融

> **一句话**：在单卡 RTX 5070 12G 上，用 GSM8K 系统对比 **LoRA（rank 16/64）/ DoRA / AdaLoRA / QLoRA / 全参** 与 **适配位置（all-linear / attention / MLP / q,v）**，回答"后训练 SFT 该选哪种 PEFT、加在哪、rank 多大、代价是什么"。
>
> **最终结果**：基座 39.88% → 最佳 LoRA r16 **53.68%**（A1 两 seed 均值 53.11；格式错误率 92.4% → 1.9%）；**LoRA r16 与全参未观察到显著差异（n=2，SE≈1.4 点）**；只适配 MLP 与 A1 均值差 −0.34（1σ 内，参数仅 55%）；**AdaLoRA 修正剪枝后仍低 4.28 点且训练 2.6 倍（有效负结果）**。
>
> 📄 报告：`reports/report_v2.md` ｜ 主表：`results/main_table.md` ｜ 评测方法：`docs/评测指标与评测任务构建.md`

---

## 目录

1. [目录结构](#1-目录结构)
2. [环境与快速开始](#2-环境与快速开始)
3. [最终结果与结论](#3-最终结果与结论)
4. [代码逐块详解（debug 学习版）](#4-代码逐块详解debug-学习版)
5. [常见错误与调试手册](#5-常见错误与调试手册)
6. [复现命令清单](#6-复现命令清单)
7. [本次清理说明](#7-本次清理说明)
8. [与项目 2 的衔接](#8-与项目-2-的衔接)

---

## 1. 目录结构

```
sft-peft-lab/
├── README.md                        ← 本文件
├── requirements.txt
├── .gitignore
├── configs/                         ← 每组实验一个 yaml（模型路径、超参、输出目录）
│   ├── sft_base.yaml                （公共字段参考，不直接运行）
│   ├── a1_lora_r16_all.yaml         A1 主基线
│   ├── a2_lora_r64_all.yaml         A2 rank 上探
│   ├── a3_dora_r16_all.yaml         A3 DoRA
│   ├── a4_adalora.yaml              A4 AdaLoRA
│   ├── a5_qlora.yaml                A5 QLoRA
│   └── a6_full_12g.yaml             A6 全参（12G 版：batch2 × accum16）
├── data/
│   ├── prepare_gsm8k.py             GSM8K → data/processed/{train,dev,test}.jsonl
│   ├── check_contamination.py       13-gram 泄漏检查
│   ├── make_general_holdout.py      从课程语料切 held-out 通用语料（ppl 用）
│   ├── processed/                   train 7273 / dev 200 / test 1319（生成物，gitignore）
│   └── general_holdout.jsonl        2000 段中文通用语料（生成物，约 1.4MB）
├── docs/
│   └── 评测指标与评测任务构建.md    指标口径、评测任务构建 SOP、统计显著性、讲解要点
├── src/
│   ├── utils.py                     prompt 模板 / 答案抽取 / 显存统计 / jsonl 工具
│   ├── train_sft.py                 配置化 SFT（full/lora/dora/adalora/qlora）
│   ├── eval_gsm8k.py                GSM8K 评测（准确率/格式错误率/长度/耗时）
│   ├── eval_ppl.py                  通用语料 ppl（遗忘指标）
│   ├── verify_model.py              核对底座配置（28 层/16Q:8KV/tie/596M）
│   └── summarize_results.py         扫描 results/ 生成 markdown 汇总
├── scripts/
│   ├── download_model.ps1/.sh       下载 Qwen3-0.6B-Base（hf-mirror）
│   ├── fetch_model_hf_mirror.py     并行 Range 下载器（hf CLI 卡死时的备选）
│   ├── run_smoke.ps1/.sh            冒烟：50 条 × 20 步 + 评测
│   ├── run_experiment.ps1           单组：训练 + 评测 + 汇总
│   ├── run_queue_main_table.ps1     队列 A1–A3 + B1–B3（历史脚本）
│   ├── run_queue_b_groups.ps1       队列 B1–B3（历史脚本）
│   └── run_queue_remaining.ps1      队列 A4/A6/A5 + merge + ppl + seed（历史脚本）
├── outputs/
│   └── a1_lora_r16_all/             ← 唯一保留的模型产物（项目 2 的冷启动模型）
├── results/
│   ├── metrics.jsonl                每条训练记录（loss/显存/时长/参数量）
│   ├── eval_*.json + .preds.jsonl   每次评测的汇总与逐条预测
│   ├── ppl_*.json                   每个配置的通用 ppl
│   ├── main_table.md                人工维护的主结果表 + 结论
│   └── summary.md                   自动汇总（训练/评测/ppl）
└── reports/
    ├── report_v2.md                 终版报告（含总结 bullet 定稿数字）
    └── report_template.md           报告模板（项目 2 可复用）
```

> 说明：`outputs/` 里除 `a1_lora_r16_all` 外的 10 个中间模型已清理（约 1.6GB），全部可用配置文件一键重训（每个 15–30 分钟）。

---

## 2. 环境与快速开始

### 2.1 环境

本机为 **RTX 5070 12G（sm_120, Blackwell）+ Windows**，对应环境：

```bash
conda activate qwen
# Python 3.11.18 / torch 2.11.0+cu128 / transformers 4.51.3 / peft 0.12.0
pip install -r requirements.txt
# QLoRA 需要（本项目已在 Windows 装通 0.50.2；装不上就跳过 A5）
pip install bitsandbytes -i https://pypi.tuna.tsinghua.edu.cn/simple
set HF_ENDPOINT=https://hf-mirror.com
```

### 2.2 下载并核对底座

```powershell
powershell -ExecutionPolicy Bypass -File scripts/download_model.ps1
# 如果 hf download 卡在 0 KB/s（xet 问题），用并行下载器：
python scripts/fetch_model_hf_mirror.py --repo Qwen/Qwen3-0.6B-Base --dest D:/models/Qwen3-0.6B-Base --workers 6
# 核对配置（应输出 layers=28 / heads=16 / kv_heads=8 / tie=True / params≈596M）
python src/verify_model.py --model D:/models/Qwen3-0.6B-Base
```

### 2.3 数据准备

```powershell
python data/prepare_gsm8k.py          # train 7273 / dev 200 / test 1319
python data/check_contamination.py    # 13-gram：题干 0.23%、题干+答案 0.76%（可接受）
# 通用语料（ppl 用；src 用课程预训练语料，可换成任何中文通用文本）
python data/make_general_holdout.py --src "<课程语料.jsonl>" --n 2000
```

### 2.4 训练 / 评测 / 汇总

```powershell
# 单组实验（训练 + 评测 + 汇总一条龙）
powershell -ExecutionPolicy Bypass -File scripts/run_experiment.ps1 -Config configs/a1_lora_r16_all.yaml

# 或者分开跑：
python src/train_sft.py --config configs/a1_lora_r16_all.yaml
python src/eval_gsm8k.py --model D:/models/Qwen3-0.6B-Base --adapter outputs/a1_lora_r16_all --tag a1 --save-preds
python src/eval_ppl.py  --model D:/models/Qwen3-0.6B-Base --adapter outputs/a1_lora_r16_all --file data/general_holdout.jsonl --tag a1
python src/summarize_results.py
```

### 2.5 冒烟（改代码后先跑这个）

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_smoke.ps1
# 等价于：50 条数据 × 20 步 LoRA + 基座/适配器各评 20 题，约 2 分钟
```

冒烟要确认三件事：① `labels` 的 prompt 部分是 -100；② loss 在下降；③ 评测输出能按 `####` 格式作答。

### 2.6 配置文件（YAML）怎么用

#### YAML 基础语法（够用版）

```yaml
# 注释用 #
model: D:/models/Qwen3-0.6B-Base   # 字符串（路径建议用 / 或加引号）
method: lora                        # 字符串
r: 16                               # 整数
lr: 1.0e-4                          # 浮点（注意：1e-4 会被 YAML 当成字符串！）
grad_ckpt: true                     # 布尔 true/false
targets: all
```

规则：
- **缩进只能用空格**（2 个），不能用 tab；
- `key: value` 的冒号后必须有一个空格；
- 值里含 `#`、`:` 等特殊字符时用引号；
- 层级用缩进表示（本项目配置都是扁平的一层）。

#### 加载优先级：命令行 > yaml > 默认值

`train_sft.py` 的 `resolve_args()` 逻辑：

```python
cfg = yaml.safe_load(open(args.config, encoding="utf-8"))   # 读 yaml
provided = {k for k, v in vars(args).items() if v is not None}  # 命令行给了值的
for k, v in cfg.items():          # yaml 只填"命令行没给"的字段
    if k not in provided: setattr(args, k, v); provided.add(k)
for k, v in DEFAULTS.items():     # 剩下的用默认值
    if k not in provided: setattr(args, k, v)
```

例子：`--config configs/a1_lora_r16_all.yaml --lr 2e-5` → 其中 `lr` 用命令行的 2e-5，其他字段用 yaml。

#### yaml 字段 ↔ 命令行参数对照

| yaml 字段 | 对应命令行 | 含义 |
|---|---|---|
| `model` | `--model` | 底座路径（本地路径！） |
| `data_dir` | `--data-dir` | `data/processed` |
| `method` | `--method` | full / lora / dora / adalora / qlora |
| `r` / `alpha` | `--r` / `--alpha` | LoRA rank / 缩放 |
| `dropout` | `--dropout` | LoRA dropout |
| `targets` | `--targets` | all / attn / qv / mlp |
| `init_r` / `tinit` / `tfinal` | `--init-r` / `--tinit` / `--tfinal` | 仅 AdaLoRA |
| `lr` / `epochs` / `batch_size` / `grad_accum` / `max_len` | 同名 | 训练超参 |
| `max_steps` | `--max-steps` | 冒烟/限步用 |
| `warmup_ratio` / `weight_decay` / `grad_clip` / `grad_ckpt` | 同名 | 训练细节 |
| `seed` / `log_every` | 同名 | 随机种子 / 日志频率 |
| `save_dir` / `metrics` | 同名 | 输出目录 / 记录文件 |
| `run_id` | `--run-id` | 记录标识，不填自动生成 |

#### 一个完整例子（`configs/a1_lora_r16_all.yaml`）

```yaml
model: D:/models/Qwen3-0.6B-Base   # 本地底座
data_dir: data/processed           # 相对项目根目录
method: lora
r: 16
alpha: 32
dropout: 0.05
targets: all
lr: 1.0e-4                         # 必须带小数点，否则是字符串
epochs: 2
batch_size: 4
grad_accum: 8
max_len: 768
seed: 42
save_dir: outputs/a1_lora_r16_all   # adapter 保存位置
metrics: results/metrics.jsonl      # 训练记录（追加）
```

运行：`python src/train_sft.py --config configs/a1_lora_r16_all.yaml`

#### 常见坑（脚本已加校验）

1. **`lr: 1e-4` 会被解析成字符串 `"1e-4"`**（PyYAML 的 float 规则要求小数点）→ 写 `1.0e-4`。现在脚本会直接报错并提示。
2. **字段名拼错会被静默忽略**（例如 `grad_ackpt`）→ 现在脚本会报"未知字段"并列出可用字段。
3. **Windows 路径**：写 `D:/models/...` 或用单引号包 `'D:\models\...'`；反斜杠在双引号里是转义符。
4. **缩进用 tab** 会解析失败。
5. `configs/sft_base.yaml` 只是"公共字段参考"，**不直接运行**（没有 `method` 等必填字段）。
6. 相对路径（`data_dir`/`save_dir`/`metrics`）统一相对**项目根目录**，不是当前 shell 目录。

#### 调试 YAML 的三个命令

```powershell
# 1) 看 yaml 解析后的原始值（重点看类型：lr 是 float 还是 str）
python -c "import yaml; d=yaml.safe_load(open('configs/a1_lora_r16_all.yaml',encoding='utf-8')); print(d); print('lr type:', type(d['lr']))"

# 2) 看最终生效参数（yaml + 默认值 + 命令行合并后）
python -c "import sys; sys.path.insert(0,'src'); sys.argv=['t','--config','configs/a1_lora_r16_all.yaml']; import train_sft; print(vars(train_sft.resolve_args()))"

# 3) 训练后看 run_config.json（保存的是最终生效的全部字段，含默认值）
type outputs\a1_lora_r16_all\run_config.json
```

> 新建配置：复制 `a1_lora_r16_all.yaml`，改 `method/r/targets/lr/save_dir` 即可。放置消融 B1–B3 没有 yaml，用命令行模式（**必须传 `--model` 本地路径**）。

---

## 3. 最终结果与结论

### 3.1 主表（GSM8K test 1319 题，greedy，seed 42）

| 配置 | 可训练参数 | GSM8K | 格式错误率 | 长度 | 通用 ppl ↓ | 显存峰值 | 训练时长 |
|---|---|---|---|---|---|---|---|
| A0 基座 | 0 | 39.88% | 92.42% | 291.2 | 19.970 | 2.44GB（评测） | — |
| **A1 LoRA r16 all** | 10.09M (1.67%) | **53.68%** | 1.90% | 127.9 | 20.405 | 5.82GB | 15.2 min |
| A1 seed43 | 10.09M | 52.54% | 2.20% | 130.2 | — | 5.82GB | 14.0 min |
| A2 LoRA r64 all | 40.37M (6.34%) | 53.53% | 1.14% | 126.0 | 21.166 | 6.27GB | 20.1 min |
| A3 DoRA r16 | 10.44M (1.72%) | 52.62%（merge 后 53.22%） | 1.97% | 128.0 | 20.403 | 5.82GB | 25.5 min |
| A4 AdaLoRA | 20.19M (3.28%) | 48.82%（修正后有效） | 2.05% | 126.7 | 20.064 | 6.19GB | 39.9 min（454 步；剪枝 rank 32→16） |
| A5 QLoRA r16 | 10.09M | 50.34% | 3.56% | 140.0 | 20.838 | **3.58GB** | 29.6 min |
| A6 全参 | 596.05M | 52.54% | 2.27% | 127.9 | 20.252 | 6.78GB | 14.9 min |
| B1 LoRA q,v | 2.29M (0.38%) | 49.36% | 2.50% | 129.6 | 20.466 | 5.70GB | 28.5 min* |
| B2 LoRA attention | 4.59M (0.76%) | 50.95% | 1.82% | 128.4 | 20.448 | 5.73GB | 16.8 min |
| B3 LoRA MLP | 5.51M (0.92%) | 52.77% | 2.05% | 127.1 | **20.160** | 5.75GB | 13.1 min |

\* B1 训练时 GPU 被游戏抢占（tok/s 2600→644），耗时不可比。

### 3.2 结论（评审可直接讲）

1. **SFT 的第一效果是"学会格式"**：基座 92.4% 输出没有 `####`，准确率 39.88% 是兜底抽取撑起来的；A1 后格式错误率 1.9%、输出长度 291→128、准确率 +13.8 点。
2. **简单 LoRA r16 ≈ 全参**：A1 两 seed 均值 53.11（σ≈0.80），全参 52.54、r64 53.53、DoRA 52.62 与均值差 ≤0.57 点（≤0.71σ）→ **未观察到显著差异（n=2，SE≈1.4 点）**；但全参显存高 1GB、r64 参数 4 倍。
3. **AdaLoRA 是有效的负结果**：第一版 47.76% 无效（第二版修复前被终止，未评测）；两个 bug 叠加：① `tfinal` 被当成绝对停止步，peft 语义是"最后保留 N 步"，裁剪窗口为空；② 训练循环没调 `model.base_model.update_and_allocate(step)`，peft 不会自动剪枝。修复后剪枝确实发生（kept-rank 6272→3136，平均 rank 16.0），但有效结果 **48.82%**（相对 A1 均值 −4.28，约 3×SE）、训练 **39.9 min（2.6×）** → 不划算。
4. **QLoRA 换显存不换效果**：3.58GB（省 39%），但准确率 −2.8、格式错误率 3.56%、训练最慢（4bit 反量化）。
5. **MLP 适配是关键**：只加 MLP 与 A1 均值差 −0.34（1σ 内；参数 55%）；只加 attention −2.16；只加 q,v −3.75。
6. **遗忘没有"LoRA 一定更少"**：全参 +1.4%、LoRA +2.2%、rank64 +6.0%；AdaLoRA +0.5% 最少但它是"学得少也忘得少"。
7. **loss ≠ 准确率**：B1 loss 比 A1 低却准确率低约 3.8 点（对 A1 均值）→ 必须用生成式 pass@1 评测。
8. **部署要 merge**：DoRA merge 后评测 38.1→11.2 min（3.4×），准确率不变。

---

## 4. 代码逐块详解（debug 学习版）

> 阅读顺序建议：`utils.py → prepare_gsm8k.py → train_sft.py → eval_gsm8k.py → eval_ppl.py → summarize_results.py`。
> 每个文件都按"功能 → 关键代码块 → 每块作用 → 常见调试点"来讲。

### 4.1 `src/utils.py`：训练和评测共用的最小工具库

**作用**：所有脚本都 import 它，保证 prompt、答案抽取、显存统计的口径**唯一**。这是评测可信度的根基——训练和评测的模板必须同源。

#### 代码块 1：prompt 模板

```python
PROMPT_TEMPLATE = (
    "问题：{question}\n"
    "请逐步推理，并在最后一行以 #### 给出最终答案。\n"
    "答案："
)

def build_prompt(question: str) -> str:
    return PROMPT_TEMPLATE.format(question=question.strip())
```

- **作用**：定义训练与评测完全一致的输入格式。`build_prompt` 在被 `SFTDataset` 和 `eval_gsm8k` 同时调用，所以改模板 = 同时改训练和评测。
- **调试点**：如果改了模板却只重训不重评（或反之），train/eval 分布不一致，指标会莫名下降。改模板后必须重跑基线。

#### 代码块 2：答案抽取（评测器核心）

```python
_NUM = r"-?\d[\d,]*(?:\.\d+)?"

def extract_pred(text):
    m = re.findall(r"####\s*(" + _NUM + ")", text)
    if m:
        return m[-1].replace(",", "").rstrip(".")
    nums = re.findall(_NUM, text)
    return nums[-1].replace(",", "").rstrip(".") if nums else None

def extract_gold(answer):
    m = re.search(r"####\s*(" + _NUM + ")", answer)
    if not m:
        return None
    return m.group(1).replace(",", "").rstrip(".")
```

- **作用**：
  - `_NUM` 匹配负数、千分位逗号（`1,234`）、小数（`-12.5`）；
  - `extract_pred` 优先取**最后一个** `#### 数字`（模型可能在推理里引用 `####`）；没有则**兜底取最后一个数字**；
  - `extract_gold` 从 GSM8K 标准答案（`... #### 18`）抽 gold。
- **调试点**：
  - 兜底抽取会让"不守格式"的模型虚高（基座 39.88% 就是这么来的）——所以必须同时报格式错误率；
  - 模型输出 `#### 18.` 末尾句号 → `rstrip(".")` 处理；
  - 输出 `答案是 18` 没有 `####` → 兜底能救；
  - 输出多个数字（`3.25 eggs ... #### 6.5`）→ 取最后一个，正确。
  - **单元测试**（改完必须跑）：
    ```python
    assert extract_pred("#### 18") == "18"
    assert extract_pred("#### -12.5") == "-12.5"
    assert extract_pred("#### 1,234") == "1234"
    assert extract_pred("no marker 42") == "42"
    ```

#### 代码块 3：判分与格式检查

```python
def is_correct(pred, gold):
    if pred is None or gold is None:
        return False
    try:
        return abs(float(pred) - float(gold)) < 1e-4
    except (TypeError, ValueError):
        return str(pred).strip() == str(gold).strip()

def has_answer_format(text):
    return "####" in text
```

- **作用**：数值容差比较（`12` 与 `12.0` 都算对）；`has_answer_format` 只判"有没有 `####`"，用于格式错误率。
- **调试点**：gold 可能是 `-3`、`1/2`？GSM8K gold 都是数字，但有小数；`1e-4` 容差足够。若换成 MATH 数据集（answer 可能是表达式），要重写。

#### 代码块 4：显存统计与 jsonl 工具

```python
class PeakMemory:
    def __enter__(self):
        torch.cuda.reset_peak_memory_stats()
        return self
    def __exit__(self, *exc):
        self.peak_gb = torch.cuda.max_memory_allocated() / 2**30
```

- **作用**：测量一段代码的显存峰值。`reset_peak_memory_stats` 必须在测量开始前清空历史峰值，否则会拿到之前的峰值。
- **调试点**：`allocated` 是真实张量显存，`reserved` 是缓存分配器占的（更大）；nvidia-smi 还包含 CUDA context 和桌面应用 → 报告里写清是哪个口径。OOM 时看 `allocated` 与 `reserved` 差距可判断是不是碎片。
- **jsonl 工具**：`append_jsonl`（训练记录追加，支持中断续写）、`read_jsonl`、`write_jsonl`、`write_json`。

#### 代码块 5：随机种子

```python
def set_seed(seed=42):
    random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
```

- **作用**：固定 Python / torch / CUDA 随机性。注意没开 `torch.backends.cudnn.deterministic = True`（会变慢），所以**严格可复现做不到 100%**，只能把种子作为方差来源之一（我们 A1 两 seed 差 0.8 点就是例子）。

---

### 4.2 `data/prepare_gsm8k.py`：数据准备与 dev 划分

**作用**：把 GSM8K 变成 `{id, question, answer, gold}` 的统一 jsonl，并划出 dev。

#### 代码块 1：两种数据来源

```python
def load_hf(hf_endpoint):
    if hf_endpoint:
        os.environ["HF_ENDPOINT"] = hf_endpoint
    from datasets import load_dataset
    ds = load_dataset("openai/gsm8k", "main")
    train = [{"question": r["question"], "answer": r["answer"]} for r in ds["train"]]
    test  = [{"question": r["question"], "answer": r["answer"]} for r in ds["test"]]
    return train, test
```

- **作用**：通过 `datasets` 加载（国内自动走 hf-mirror）。`load_local` 是离线路径（读 data/raw/*.jsonl）。
- **调试点**：HF 官方站连不上会 timeout → 设置 `HF_ENDPOINT`；datasets 缓存默认在 `C:\Users\<user>\.cache\huggingface`。

#### 代码块 2：行清洗与 gold 抽取

```python
def to_rows(items, start_id=0):
    rows = []
    for item in items:
        gold = extract_gold(item["answer"])
        if gold is None:
            continue
        rows.append({"id": start_id + len(rows), "question": item["question"],
                     "answer": item["answer"], "gold": gold})
    return rows
```

- **作用**：抽 gold、丢掉解析失败样本、编 id。
- **调试点**：如果 gold 缺失比例异常高（>0），说明抽取正则或数据版本有问题，先打印 10 条看。

#### 代码块 3：dev 划分（评测纪律）

```python
rng = random.Random(args.seed)
idx = list(range(len(train_rows)))
rng.shuffle(idx)
dev_idx = set(idx[: args.dev_size])
dev_rows = [train_rows[i] for i in range(len(train_rows)) if i in dev_idx]
train_only = [train_rows[i] for i in range(len(train_rows)) if i not in dev_idx]
```

- **作用**：从 train 里固定随机划走 200 条作 dev。
- **调试点**：**改了 dev_size 或 seed，所有实验的 dev 就不一样了，指标不可比**。dev 只用于选超参，test 只评一次。

---

### 4.3 `data/check_contamination.py`：13-gram 泄漏检查

**作用**：确认 test 没有漏进 train/dev。

#### 代码块 1：归一化 + n-gram

```python
def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())

def ngrams(text, n):
    toks = tokens(text)
    if len(toks) < n:
        return set()
    return {" ".join(toks[i:i+n]) for i in range(len(toks)-n+1)}
```

- **作用**：小写 + 只保留字母数字，切 n-gram 集合。中英文混排里英文/数字会被保留，中文会被丢掉——GSM8K 是英文题，足够用。
- **调试点**：如果换成中文数据集，这个 tokenizer 会把中文全丢掉，需要改成正则匹配中文（如 `[\u4e00-\u9fa5]`）。

#### 代码块 2：重叠率

```python
def overlap_ratio(ref_texts, test_texts, n):
    ref_grams = set()
    for t in ref_texts:
        ref_grams |= ngrams(t, n)
    hit = sum(1 for t in test_texts if ngrams(t, n) & ref_grams)
    return hit / max(1, len(test_texts)), hit
```

- **作用**：统计"test 里有多少条题与 train/dev 共享至少一个 13-gram"。
- **实测**：题干 0.23%（3/1319）、题干+答案 0.76%（10/1319），属于 GSM8K 常见句式/解题模板重合，可接受；阈值 >2% 要逐条查。
- **调试点**：这是"集合层面"的粗粒度检查；更严格可做 embedding 相似度 + 人工看。

---

### 4.4 `data/make_general_holdout.py`：遗忘指标语料

**作用**：从课程预训练语料（约 335MB）流式抽样 2000 段中文通用文本，作为 ppl 的 held-out 语料。

#### 代码块 1：流式 + 长度过滤 + 采样

```python
with open(args.src, encoding="utf-8") as f:
    for line in f:
        text = json.loads(line)["text"]
        if not (args.min_chars <= len(text) <= args.max_chars):
            continue
        # 蓄水池风格随机替换
        if len(picked) < args.n:
            picked.append(text)
        else:
            j = rng.randrange(args.n)
            if rng.random() < 0.3:
                picked[j] = text
```

- **作用**：不把 335MB 读进内存；长度过滤避免超长/超短；随机替换实现近似均匀抽样。
- **调试点**：
  - 语料**不能是 SFT 训练数据**（本项目 SFT 只用 GSM8K，所以无泄漏）；
  - 长度范围决定 ppl 的统计口径（我们 200–2000 字，约 95 万 token）；
  - 想更严谨可以用"与训练集 13-gram 无重叠"的文本。

---

### 4.5 `src/train_sft.py`：配置化训练（核心，约 300 行）

**作用**：一套代码支持 5 种训练方法（full/lora/dora/adalora/qlora），所有超参可配置，自动记录 metrics。

#### 代码块 1：参数解析与配置优先级

```python
def resolve_args():
    args = build_parser().parse_args()
    cfg = yaml.safe_load(open(args.config)) if args.config else {}
    provided = {k for k, v in vars(args).items() if v is not None}
    for k, v in cfg.items():           # 1) yaml 填充未提供的参数
        if k not in provided:
            setattr(args, k, v); provided.add(k)
    for k, v in DEFAULTS.items():      # 2) 剩余用默认值
        if k not in provided:
            setattr(args, k, v)
    # 3) 相对路径转绝对（相对项目根目录）
    for k in ("data_dir", "save_dir", "metrics"):
        ...
```

- **作用**：优先级 **命令行 > yaml > 默认**；配置文件只写与默认不同的字段即可；路径统一相对项目根。
- **调试点**：
  - **命令行模式（不用 --config）必须传 `--model D:\models\Qwen3-0.6B-Base`**，否则默认值是 HF id `Qwen/Qwen3-0.6B-Base`，会去连 huggingface.co（我们踩过，B 组三连失败）；
  - `--save-dir` 不传会落到默认 `outputs/run`，多组实验会互相覆盖——队列脚本里每组都显式传。

#### 代码块 2：response-only loss mask（SFT 最关键的一步）

```python
class SFTDataset(Dataset):
    def __init__(self, rows, tokenizer, max_len):
        self.samples = []
        for r in rows:
            prompt = build_prompt(r["question"])
            resp = r["answer"].strip() + tokenizer.eos_token
            p_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
            r_ids = tokenizer(resp, add_special_tokens=False)["input_ids"]
            if len(r_ids) < 2:
                continue
            ids = (p_ids + r_ids)[:max_len]
            labels = ([-100] * len(p_ids) + r_ids)[:max_len]
            self.samples.append({"input_ids": ids, "labels": labels})
```

- **作用**：
  - `prompt` 与 `response` 分别 tokenize（避免边界处 token 合并）；
  - `labels = [-100]*len(prompt) + response`：只有 response 算 loss，prompt 不算；
  - `resp` 末尾加 `eos_token`：让模型学会在答案后停止；
  - 截断到 `max_len`。
- **调试点（必查）**：
  - 打印一条样本：`labels` 前 `len(p_ids)` 个必须全是 -100；
  - 把 response 部分 decode 出来看是否完整（含 `#### 答案` 和 eos）；
  - 如果 prompt 也参与 loss，模型会学会"复述题目"而不是"答题"，loss 会降但准确率不升；
  - GSM8K 解一般 < 600 token，768 够用；截断时 response 被截掉会学坏，日志里可统计"被截断样本数"。

#### 代码块 3：batch 拼接（collate）

```python
def make_collate(pad_id):
    def collate(batch):
        max_len = max(len(x["input_ids"]) for x in batch)
        input_ids, labels, attn = [], [], []
        for x in batch:
            pad = max_len - len(x["input_ids"])
            input_ids.append(x["input_ids"] + [pad_id] * pad)
            labels.append(x["labels"] + [-100] * pad)
            attn.append([1] * len(x["input_ids"]) + [0] * pad)
        return {"input_ids": torch.tensor(input_ids), "labels": torch.tensor(labels, dtype=torch.long),
                "attention_mask": torch.tensor(attn)}
    return collate
```

- **作用**：右 padding；pad 位置的 label 设 -100、attention_mask 设 0。
- **调试点**：decoder-only 的**训练**用右 padding；**生成**要用左 padding（见 eval_gsm8k）；两者搞混会生成错位。

#### 代码块 4：模型构建（5 种方法分支）

```python
if args.method == "qlora":
    from transformers import BitsAndBytesConfig
    bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                             bnb_4bit_use_double_quant=True,
                             bnb_4bit_compute_dtype=torch.bfloat16)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, quantization_config=bnb, device_map={"": 0}, trust_remote_code=True)
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=args.grad_ckpt)
else:
    model = AutoModelForCausalLM.from_pretrained(
        args.model, torch_dtype=dtype,
        attn_implementation=args.attn_implementation).to("cuda")
    if args.grad_ckpt:
        model.gradient_checkpointing_enable()

if args.method != "full":
    if args.method in ("lora", "dora", "qlora"):
        lcfg = LoraConfig(r=args.r, lora_alpha=args.alpha, lora_dropout=args.dropout,
                          bias="none", target_modules=TARGET_PRESETS[args.targets],
                          task_type="CAUSAL_LM", use_dora=(args.method == "dora"))
    else:  # adalora
        # peft 语义：tfinal = 最后保留 N 步固定为 target_r（不是绝对停止步！）
        # 裁剪窗口 = [tinit, total_step - tfinal]，deltaT 步剪一次
        tinit = int(args.tinit)
        tfinal = int(args.tfinal) if args.tfinal and args.tfinal > 0 else 50
        if tinit >= total_steps - tfinal:
            raise SystemExit("AdaLoRA 需要 tinit < total_step - tfinal")
        lcfg = AdaLoraConfig(init_r=args.init_r, target_r=args.r,
                             tinit=tinit, tfinal=tfinal, deltaT=10,
                             lora_alpha=args.alpha, lora_dropout=args.dropout,
                             bias="none", target_modules=TARGET_PRESETS[args.targets],
                             task_type="CAUSAL_LM", total_step=total_steps,
                             orth_reg_weight=0.5)
    model = get_peft_model(model, lcfg)
    if args.grad_ckpt and hasattr(model, "enable_input_require_grads"):
        model.enable_input_require_grads()
```

- **作用**：
  - `full`：全参，bf16 + 梯度检查点；
  - `lora/dora`：`LoraConfig`（`use_dora=True` 即 DoRA）；
  - `qlora`：4bit NF4 + 双量化 → `prepare_model_for_kbit_training` → 再套 LoRA；
  - `adalora`：`AdaLoraConfig`，`init_r=32 → target_r=16`；`tinit=100` 表示前 100 步不剪枝，`tfinal=50` 表示**最后 50 步固定为 target_r**（A4 实际优化步数 454，裁剪窗口 = [100, 454-50=404]，每 `deltaT=10` 步剪一次）；`total_step` 必须等于实际优化步数；**训练循环还必须每步手动调 `update_and_allocate`**（peft 不会自动剪枝）；
  - `enable_input_require_grads()`：梯度检查点 + 冻结基座时必需（否则反传拿不到梯度）。
- **调试点**：
  - **`tfinal` 语义理解错**（我们踩过）：把 `tfinal` 当"绝对停止步"写成 406，会让 `total_step-tfinal=50 < tinit=100`，裁剪窗口为空、AdaLoRA 退化成 rank=init_r 的 LoRA，结果无效。正确写法是 `tfinal=50`（最后 50 步）——现在代码会直接报错拦截非法配置；
  - **AdaLoRA 没剪枝**：两个常见原因——① 训练循环没调 `model.base_model.update_and_allocate(step)`（peft 不会自动剪枝，我们踩过）；② `tfinal` 语义理解错导致裁剪窗口为空。日志 `kept-rank sum` 不下降就是没剪；
  - **AdaLoRA `total_step` 不对** → 训练中途报错/rank 不收敛；
  - **QLoRA 报 bitsandbytes 错误** → 确认 bnb 装了、版本支持 sm_120；
  - **DoRA/AdaLoRA merge 报错** → 用 adapter 推理（不 merge）即可；DoRA merge 后要 `.to(bfloat16)`；
  - 显存不够：降 `batch_size`、开 `grad_ckpt`、降 `max_len`。12G 上 LoRA 峰值约 5.8GB、全参 batch2 约 6.8GB。

#### 代码块 5：总步数与学习率调度

```python
steps_per_epoch = math.ceil(len(loader) / args.grad_accum)
if args.max_steps:
    total_steps = args.max_steps
    epochs_run = math.ceil(args.max_steps / steps_per_epoch)
else:
    # ⚠️ 实际优化步数 = floor(micro-batch 总数 / grad_accum)
    # micro 计数跨 epoch 连续，余数会累积，所以不能用 ceil(batches/accum) * epochs
    total_steps = max(1, (len(loader) * args.epochs) // args.grad_accum)
    epochs_run = args.epochs
...
warmup = max(1, int(total_steps * args.warmup_ratio))
def lr_lambda(step):
    if step < warmup:
        return step / max(1, warmup)
    prog = (step - warmup) / max(1, total_steps - warmup)
    return 0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * prog))
```

- **作用**：算出"实际优化步数"，供 warmup/cosine 与 AdaLoRA 的 `total_step` 使用；最终 lr 衰减到 10%。本项目 7273 条 / batch4 / accum8 / 2 epoch：`ceil(1819/8)*2=456` 是名义值，实际 `floor(1819*2/8)=454`（本项目早期版本用了 ceil，A4 修正时改为 floor；其余组历史 metrics 仍记 456，实际执行同为 454）。
- **调试点**：
  - `steps_per_epoch` 用的是"batch 数 / grad_accum"，如果 dataloader 最后不满一个 accum 会被丢弃（drop_last=False 但不满就丢弃最后几个 micro-batch），跨 epoch 余数会累积；
  - 打印 lr 出现 0 或突变 → 检查 total_steps/warmup 是否被 `max_steps` 覆盖。

#### 代码块 6：训练循环

```python
for epoch in range(epochs_run):
    for batch in loader:
        batch = {k: v.to("cuda", non_blocking=True) for k, v in batch.items()}
        with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
            out = model(**batch, use_cache=False)     # use_cache=False：梯度检查点必需
            loss = out.loss / args.grad_accum          # 梯度累积：loss 先除
        loss.backward()
        ...
        if micro % args.grad_accum == 0:
            torch.nn.utils.clip_grad_norm_(params, args.grad_clip)
            opt.step(); sched.step()
            # ⚠️ AdaLoRA 不会自动剪枝：必须手动调度（backward 后、zero_grad 前，grad 还在）
            if args.method == "adalora":
                model.base_model.update_and_allocate(step)
            opt.zero_grad(set_to_none=True)
            step += 1
            ... 打印 loss/lr/tok/s/peak、max_steps 提前退出
```

- **作用**：标准梯度累积训练；`clip_grad_norm_` 防梯度爆炸；每 `grad_accum` 个 micro-batch 做一次参数更新。
- **AdaLoRA 专用**：`opt.step()` 之后、`zero_grad()` 之前调 `model.base_model.update_and_allocate(step)`——peft 只定义了方法，训练循环不调用就**永远不会剪枝**（我们踩过：等价于 rank=init_r 的 LoRA）。日志里打印的 `kept-rank sum` 应逐步下降（本项目 6272→3136，平均 rank 32→16），可用它验证剪枝是否真的发生。
- **调试点**：
  - loss 不降：先查 labels mask、lr、数据是否 tokenize 错；
  - loss 变 NaN：降 lr、检查 bf16、clip 是否生效；
  - OOM：降 batch/max_len，确认 grad_ckpt 已开；
  - `use_cache=False` 在 grad ckpt 时必须，否则报错或显存暴涨。

#### 代码块 7：保存与 metrics

```python
model.save_pretrained(save_dir)          # PEFT：只存 adapter；full：存完整模型 + tokenizer
write_json(save_dir / "run_config.json", run_cfg)
append_jsonl(args.metrics, record)       # 一行一条：loss/显存/时长/参数量/....
```

- **作用**：PEFT 只保存 adapter（几十 MB），`run_config.json` 记录全部参数保证可复现，`metrics.jsonl` 供汇总。
- **调试点**：
  - 重新加载 adapter 时 base 必须同一个（`adapter_config.json` 里记了 base 路径）；
  - QLoRA adapter 加载到 bf16 基座上推理没问题，但"可训练参数比例"不能拿 4bit 的 total_params 算（口径坑）。

---

### 4.6 `src/eval_gsm8k.py`：评测

**作用**：加载基座 + 可选 adapter → 批量 greedy 生成 → 解析答案 → 输出准确率/格式错误率/长度/耗时。

#### 代码块 1：左 padding 与模型加载

```python
tok.padding_side = "left"     # 生成必须左 padding
model = AutoModelForCausalLM.from_pretrained(
    args.model, torch_dtype=torch.bfloat16,
    attn_implementation="sdpa", trust_remote_code=True).to("cuda")
if args.adapter:
    from peft import PeftModel
    model = PeftModel.from_pretrained(model, args.adapter)
    if args.merge:
        model = model.merge_and_unload()
        model = model.to(torch.bfloat16)   # DoRA merge 后可能是 float32，必须转回
```

- **作用**：加载基座/适配器；`--merge` 把 adapter 合进基座（部署形态）。
- **调试点**：
  - 生成必须 `padding_side="left"`，否则 `out[:, prompt_len:]` 取错位；
  - DoRA merge 后 dtype 不匹配 → `.to(bfloat16)`（我们踩过：`expected mat1 and mat2 to have the same dtype`）；
  - AdaLoRA 用 adapter 推理没问题；ppl 脚本另外修了带 labels 的 bug。

#### 代码块 2：批量生成与解码

```python
enc = tok(prompts, return_tensors="pt", padding=True, truncation=True,
          max_length=args.max_prompt_len).to("cuda")
with torch.no_grad():
    out = model.generate(**enc, max_new_tokens=args.max_new_tokens,
                         do_sample=False,                       # greedy
                         pad_token_id=tok.pad_token_id,
                         eos_token_id=tok.eos_token_id)
gen = out[:, enc["input_ids"].shape[1]:]   # 只取新生成部分
texts = tok.batch_decode(gen, skip_special_tokens=True)
```

- **作用**：批量 greedy 生成，切片去掉 prompt。
- **调试点**：
  - 没设 `pad_token_id` 会警告/报错（Qwen3 base pad=eos）；
  - `max_new_tokens=512` 若经常截断 → 检查 `gen` 长度是否等于 512，统计截断率；
  - batch 内 prompt 长度不同 → 左 padding + 切片才能对齐。

#### 代码块 3：指标统计

```python
pred = extract_pred(text)
gold = extract_gold(r["answer"])
ok = is_correct(pred, gold)
fmt_ok = has_answer_format(text)
n_correct += int(ok); n_fmt_err += int(not fmt_ok)
lens.append(int((gen[j] != tok.pad_token_id).sum().item()))
```

- **作用**：逐条判分，统计准确率、格式错误率、平均生成长度；结果写 `eval_<tag>.json`，逐条预测写 `.preds.jsonl`。
- **调试点**：`--save-preds` 后一定要人工看 10 条（pred vs gold vs output），确认抽取器没在"猜对"。

---

### 4.7 `src/eval_ppl.py`：遗忘指标

**作用**：在 held-out 中文通用语料上算 token-level ppl。

#### 代码块 1：切块

```python
for doc in docs:
    ids = tok(doc, add_special_tokens=False)["input_ids"]
    for i in range(0, len(ids), args.max_len):
        chunk = ids[i:i + args.max_len]
        if len(chunk) >= 16:
            chunks.append(chunk)
```

- **作用**：长文切成 1024 token 的块，短于 16 token 的丢弃（统计意义太小）。
- **调试点**：chunk 边界会切断句子，ppl 略偏高但一致；比较不同配置时口径相同即可。

#### 代码块 2：手动算 NLL（关键修复）

```python
ids = torch.tensor([...]).to("cuda"); mask = torch.tensor([...]).to("cuda")
with torch.no_grad():
    logits = model(input_ids=ids, attention_mask=mask).logits
shift_logits = logits[:, :-1, :].float().reshape(-1, logits.size(-1))
shift_ids    = ids[:, 1:].reshape(-1)
shift_mask   = mask[:, 1:].reshape(-1).bool()
loss = torch.nn.functional.cross_entropy(shift_logits, shift_ids, reduction="none")
total_nll += float(loss[shift_mask].sum()); total_tokens += int(shift_mask.sum())
ppl = math.exp(total_nll / total_tokens)
```

- **作用**：teacher forcing 下每个 token 的交叉熵，只在非 pad token 上平均。
- **调试点**：
  - 为什么不直接 `model(..., labels=...)`：peft 的 AdaLoRA 在带 labels 的 forward 里会访问 `trainable_adapter_name` 报 AttributeError（我们踩过），手动算 CE 最稳；
  - float32 logits 显存：4×1023×151936×4B ≈ 2.5GB，12G 够但要开 batch 4；
  - token 计数口径：`mask[:, 1:]` 比 `mask.sum()` 少每块 1 个 token（我们 A4 的 951770 vs 其他 953871 就是这个差，0.2%，不影响排序）。

---

### 4.8 `src/verify_model.py`：底座核对

**作用**：加载 config/tokenizer/model，打印 `layers/heads/kv_heads/tie/params/eos/chat_template`，确认拿到的是官方 Qwen3-0.6B-Base（28 层 / 16Q:8KV / tie / 596M），而不是课程里手写的 18 层模型或后训练版。

**调试点**：`Qwen3-0.6B` 是官方后训练版，`Qwen3-0.6B-Base` 才是基座；PEFT 消融必须用 `-Base`，用错会压缩 SFT 提升空间。

---

### 4.9 `src/summarize_results.py`：结果汇总

**作用**：扫描 `results/metrics.jsonl` + `results/*metrics*.jsonl` 与所有 json（按 `accuracy`/`ppl` 字段分类），生成 `results/summary.md`。

#### 代码块：去重与分类

```python
seen = {}
for m in metrics:
    key = m.get("save_dir") or m.get("run_id")     # 用 save_dir 去重！
    seen[key] = m
...
for path in sorted(rdir.rglob("*.json")):
    d = load_json(path)
    if "accuracy" in d: evals.append(d)
    elif "ppl" in d:    ppls.append(d)
```

- **作用**：合并训练/评测/ppl 三类结果，自动出 markdown 表。
- **调试点**：早期用 `run_id` 去重时，smoke 与全量 run 的 `run_id` 相同（都是 lora_r16_all_lr1e-4_seed42），导致全量记录被 smoke 覆盖——改成用 `save_dir` 去重。这就是"结果文件命名"要包含区分信息的原因。

---

### 4.10 `scripts/` 目录

| 脚本 | 作用 | 关键点 |
|---|---|---|
| `download_model.ps1/.sh` | 下载底座 | `HF_ENDPOINT=hf-mirror` |
| `fetch_model_hf_mirror.py` | hf CLI 卡死时的备选 | 用 HTTP Range 多连接并行下载大文件、断点续传；**hf-mirror 的 HEAD/小文件 Range content-length 不可靠，用 `Content-Range` 取大小** |
| `run_smoke.ps1/.sh` | 冒烟 | 50 条 × 20 步 + 20 题评测，2 分钟 |
| `run_experiment.ps1` | 单组实验 | 训练 → 评测 →（缺则）基座评测 → 汇总 |
| `run_queue_*.ps1` | 串行队列（历史） | 单组失败不阻塞；记录失败项；日志 UTF-8 |
| `verify_model.py` | 核对配置 | 见 4.8 |

**PowerShell 5.1 的三个坑（我们都踩过）**：
1. **无 BOM 的 UTF-8 脚本被按 GBK 读** → 中文注释/字符串破坏引号，脚本解析失败。解决：保存为 **UTF-8 with BOM**；
2. `$ErrorActionPreference = "Stop"` 下，**Python 往 stderr 写警告**（如 `triton not found`）会被 PowerShell 当成终止错误 → 正常命令误判失败。解决：改 `Continue`，失败判定只看 `$LASTEXITCODE`；
3. `2>&1 | Tee-Object` 在 5.1 下会把 stderr 变成 ErrorRecord，日志里出现 `python.exe : W...` —— 正常，不影响退出码。

---

## 5. 常见错误与调试手册

### 5.1 环境/下载类

| 现象 | 原因 | 解决/验证 |
|---|---|---|
| `hf download` 卡在 0 KB/s | xet 协议问题 | 用 `fetch_model_hf_mirror.py`，或 curl `-C -` 续传；先 `curl -I` 测试速度 |
| `config.json 大小不对: 727 != 20` | hf-mirror 的 HEAD `content-length` 不可靠 | 改用 Range 请求的 `Content-Range` 取总大小（脚本已修） |
| `Connection to huggingface.co timed out` | 命令行走默认 HF id 而非本地路径 | 显式 `--model D:\models\Qwen3-0.6B-Base`（**队列脚本踩过**） |
| `bitsandbytes` 导入失败 | 未装/版本不匹配 sm_120 | 清华源装 0.50.2；先测 4bit 前向（显存 0.7GB 即正常） |
| 脚本中文乱码/解析错 | PS 5.1 按 GBK 读无 BOM 文件 | 存 UTF-8 with BOM；`chcp 65001` + `PYTHONIOENCODING=utf-8` |

### 5.2 训练类

| 现象 | 原因 | 解决 |
|---|---|---|
| `CUDA out of memory` | batch/seq 太大、没开 grad ckpt | 降 batch、`--grad-ckpt true`、降 max_len；全参用 batch2×accum16（峰值 6.8GB） |
| loss 不降 | labels mask 错 / lr 太小 / 数据错 | 打印一条样本检查 labels；lr：LoRA 1e-4，全参 2e-5 |
| loss 降但 eval 不涨 | prompt 也算了 loss / 数据泄漏 / 抽取器问题 | 检查 mask；看 preds |
| AdaLoRA 报 `total_step` 相关错 | 配置步数与训练步数不一致 | `--max-steps` 会覆盖 total_steps，改配置时同步 |
| 训练时长异常 | 其他进程抢 GPU（游戏/浏览器） | 看 tok/s 是否骤降；报告里剔除或标注 |
| 全参 12G OOM | 用 LoRA 的 batch 跑全参 | 用 `configs/a6_full_12g.yaml`（batch2 × accum16） |

### 5.3 评测类

| 现象 | 原因 | 解决 |
|---|---|---|
| 生成结果错位 | 训练右 padding、评测也右 padding | 评测必须 `tok.padding_side="left"` |
| DoRA merge 后 dtype 错 | merge 后权重 float32 | `model.to(torch.bfloat16)` |
| AdaLoRA 带 labels forward 报 `trainable_adapter_name` | peft bug | 手动算 CE（`eval_ppl.py` 已改） |
| 基座准确率"虚高" | 兜底抽取 | 同时看格式错误率，报告写清口径 |
| 长度/准确率异常 | max_new_tokens 截断 | 统计 gen 长度==上限的比例 |
| 推理速度不公平 | merge 与未 merge 混比 | 注明 merge 状态；A3 未 merge 38min vs merge 11min |

### 5.4 结果文件类

| 现象 | 原因 | 解决 |
|---|---|---|
| `summary.md` 少记录 | run_id 冲突被去重 | 用 save_dir 做 key（已修） |
| 重跑覆盖历史 | save_dir 相同 | 每组实验独立 save_dir，metrics append 不覆盖 |

### 5.5 调试三件套（建议养成习惯）

```powershell
# 1) 单条样本检查：模板、mask、decode
python -c "
import sys; sys.path.insert(0,'src')
from transformers import AutoTokenizer
from train_sft import SFTDataset
from utils import read_jsonl
tok=AutoTokenizer.from_pretrained('D:/models/Qwen3-0.6B-Base')
ds=SFTDataset(read_jsonl('data/processed/train.jsonl')[:1], tok, 768)
s=ds[0]; import collections
print('seq_len', len(s['input_ids']), 'masked', sum(1 for x in s['labels'] if x==-100))
print('resp:', tok.decode([x for x in s['labels'] if x!=-100])[:200])
"

# 2) 最小冒烟：50 条 × 20 步
python src/train_sft.py --model D:/models/Qwen3-0.6B-Base --method lora --limit 50 --batch-size 2 --grad-accum 2 --epochs 20 --max-steps 20 --save-dir outputs/_smoke

# 3) 单组评测前先小样本
python src/eval_gsm8k.py --model D:/models/Qwen3-0.6B-Base --adapter outputs/_smoke --limit 10 --tag debug --save-preds
```

---

## 6. 复现命令清单

```powershell
conda activate qwen
$env:HF_ENDPOINT="https://hf-mirror.com"

# 0) 底座
python scripts/fetch_model_hf_mirror.py --repo Qwen/Qwen3-0.6B-Base --dest D:/models/Qwen3-0.6B-Base --workers 6
python src/verify_model.py --model D:/models/Qwen3-0.6B-Base

# 1) 数据
python data/prepare_gsm8k.py
python data/check_contamination.py
python data/make_general_holdout.py --src "<课程语料.jsonl>" --n 2000

# 2) 主实验（A1–A6）
python src/train_sft.py --config configs/a1_lora_r16_all.yaml
python src/train_sft.py --config configs/a2_lora_r64_all.yaml
python src/train_sft.py --config configs/a3_dora_r16_all.yaml
python src/train_sft.py --config configs/a4_adalora.yaml
python src/train_sft.py --config configs/a5_qlora.yaml
python src/train_sft.py --config configs/a6_full_12g.yaml

# 3) 放置消融（B1–B3，命令行模式，必须传 --model）
python src/train_sft.py --model D:/models/Qwen3-0.6B-Base --method lora --r 16 --targets qv   --save-dir outputs/b1_qv
python src/train_sft.py --model D:/models/Qwen3-0.6B-Base --method lora --r 16 --targets attn --save-dir outputs/b2_attn
python src/train_sft.py --model D:/models/Qwen3-0.6B-Base --method lora --r 16 --targets mlp  --save-dir outputs/b3_mlp

# 4) 评测（每组一次；全参直接 --model outputs/a6_full）
python src/eval_gsm8k.py --model D:/models/Qwen3-0.6B-Base --adapter outputs/a1_lora_r16_all --tag a1 --save-preds
python src/eval_gsm8k.py --model D:/models/Qwen3-0.6B-Base --tag base --save-preds

# 5) 遗忘 ppl
python src/eval_ppl.py --model D:/models/Qwen3-0.6B-Base --adapter outputs/a1_lora_r16_all --file data/general_holdout.jsonl --tag a1
python src/eval_ppl.py --model D:/models/Qwen3-0.6B-Base --file data/general_holdout.jsonl --tag base

# 6) 汇总
python src/summarize_results.py
```

> 说明：全参和 QLoRA 现在都能在本机 12G 跑（A6 峰值 6.8GB，A5 峰值 3.58GB），不需要租卡。B1 训练被其它进程干扰过，报告里已标注。

---

## 7. 本次清理说明

为了仓库干净，删除了以下**可重新生成的中间产物**（结果数据与报告全部保留）：

| 删除项 | 原因 |
|---|---|
| `results/smoke_*.json/.jsonl`（4 个） | 冒烟结果，README/报告里有数字 |
| `results/queue_*.log`、`results/a1_full_run.log` | 队列运行日志（含时间戳），调试信息已写入报告"失败与异常" |
| `reports/report_v1.md` | 被 `report_v2.md` 取代 |
| `outputs/` 下除 `a1_lora_r16_all` 外的 10 个模型/适配器（约 1.6GB） | 中间产物，可用 `configs/` 一键重训（15–30 min） |
| `data/raw/`（空目录） | 未使用（数据从 hf-mirror 加载） |

保留项：`results/eval_*.json + .preds.jsonl`（复现与错误分析）、`ppl_*.json`、`metrics.jsonl`、`main_table.md`、`summary.md`、`reports/report_v2.md`、`outputs/a1_lora_r16_all`（项目 2 冷启动模型）。

---

## 8. 与项目 2 的衔接

- **冷启动模型**：`outputs/a1_lora_r16_all`（LoRA r16，GSM8K 53.68%）。项目 2（DPO）用它做初始策略。
- **可复用的评测**：`src/eval_gsm8k.py`（每 N 步在 dev 200 题上评）、`utils.py` 的答案抽取、`summarize_results.py` 的汇总。
- **需要新增的评测（DPO）**：dev pair accuracy（tie=0.5，prompt 级 cluster bootstrap）、隐式 reward margin、chosen/rejected Δlogp、长度匹配子集；pass@k / reward 曲线 / zero-variance 等 GRPO 指标仅作可选/历史参考（见 `docs/评测指标与评测任务构建.md` 第 8 节，已标注 superseded）。
- **参考文档**：`reports/report_v2.md`（结果与失败案例）、`docs/评测指标与评测任务构建.md`（指标口径与讲解要点）。
