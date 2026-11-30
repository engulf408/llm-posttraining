# 实验图表（reports/figures/）

由 `scripts/make_figures.py` 根据最终有效结果生成；数字以
`reports/FINAL_RESULTS_20261130.md` / `results/aggregated/FINAL_ALL_RESULTS.json` 为准。

| 图 | 文件 | 内容 |
|---|---|---|
| 1 | `fig1_p1_peft_cdev.png` | Phase A：SFT/PEFT 各臂 C dev pass@1，高亮选中的 A2 |
| 2 | `fig2_p5_06b_methods.png` | P5：0.6B SFT/DPO/GRPO/BC/PPO 在 4 个 benchmark 的 pass@1 |
| 3 | `fig3_p5_17b_compare.png` | 1.7B：D1 SFT vs 1.7B DPO vs 1.7B GRPO（GSM8K/MATH-500） |
| 4 | `fig4_pass1_pass8.png` | 0.6B：pass@1 vs pass@8（GSM8K/MATH-500） |
| 5 | `fig5_ppl.png` | P5：F 组 PPL，SFT/DPO/GRPO 接近，PPO 明显变差 |

## 图表要表达的结论

- SFT/PEFT 各臂差距很小，A2 是按预注册规则选出的代表，不是显著最优；
- DPO 在 0.6B/1.7B 都明显低于 SFT；
- GRPO 在 0.6B 接近 SFT，pass@8 略高；1.7B 上 GSM8K 略低、MATH-500 较高，是混合结果；
- PPO 实现未按设计验证，所有指标为 0；不能归因于 PPO 方法；
- PPL 对 SFT/DPO/GRPO 区分度很低。

## 重新生成

```powershell
cd C:\Users\33709\Desktop\大模型后训练实习\projects\project2-posttrain
E:\anaconda\envs\qwen\python.exe scripts\make_figures.py
```
