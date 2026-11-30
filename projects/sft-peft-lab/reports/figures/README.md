# 项目 1 图表（sft-peft-lab/reports/figures/）

由 `scripts/make_figures.py` 生成；数字来自 `results/main_table.md`（最终修正后结果）。

| 图 | 文件 | 内容 |
|---|---|---|
| 1 | `fig1_gsm8k_accuracy.png` | 各配置 GSM8K 准确率，标注 A1 均值 baseline |
| 2 | `fig2_ppl.png` | 通用 PPL（越低越好），base 参考线 |
| 3 | `fig3_format_length.png` | 格式错误率 + 平均输出长度（双轴合并图，均标注数值） |
| 4 | `fig4_efficiency.png` | 训练时长 + 峰值显存（双轴合并图，均标注数值） |

## 重新生成

```powershell
cd projects\sft-peft-lab
E:\anaconda\envs\qwen\python.exe scripts\make_figures.py
```
