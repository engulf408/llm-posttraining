# P0 数据报告（2026-11-28）

## 1. 已完成
- `scripts/download_data.py`：HF mirror 下载/标准化，失败重试 + 显式记录；
- 本地已缓存并标准化：GSM8K train 7473 / test 1319、MATH-500 test 500；
- `scripts/build_splits.py`：A–H 题级切分、hash 交集断言、A6 token 统计；
- `data/DATA_CARD.md`：来源/license/revision/hash/行数/blocker；
- `data/processed/split_report.json`：行数、hash 交集（全 0）、fallback 标记。

## 2. 未完成 / blocker
1. OT3/DeepMath/GSM-Symbolic/LiveMathBench/PPL 未下载：HF 直连超时；镜像 429 限流 + 一次 c10.dll 初始化错误；
2. 因此 A/B/G/H 用 **GSM8K functional fallback**，只能验证管线，不能进 P1；
3. A6′（OT3 同 token 子采样）未生成；F 为空；
4. revision/license 需成功下载后 pin；13-gram 污染检查待正式数据。

## 3. 下一步（网络恢复后）
```bash
set HF_ENDPOINT=https://hf-mirror.com
python scripts/download_data.py --only all
python scripts/build_splits.py
python scripts/check_contamination.py   # P0 后段补
```
验收：A–H 行数符合设计、A6/A6′ token 差 ≤1%、hash 交集=0、DATA_CARD 无 blocker。

## 4. P0 审计点
- DATA_CARD 字段（D6 并集）；
- A–H hash 两两=0；
- G/H 不进训练/N1/评测；
- A6/A6′ token ±1%；
- fallback 标记不得进入正式实验。
