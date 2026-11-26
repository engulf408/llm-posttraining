# 结果汇总（自动生成）

## 训练

| run_id | method | r | targets | lr | 可训练参数 | 显存(GB) | 时长(min) | 最终 loss |
|---|---|---|---|---|---|---|---|---|
| lora_r16_all_lr0.0001_seed42 | lora | 16 | all | 0.0001 | 10.09M | 3.09 | 0.4 | 0.4013882644474506 |
| lora_r16_all_lr0.0001_seed42 | lora | 16 | all | 0.0001 | 10.09M | 5.82 | 15.2 | 0.37355736549943686 |
| lora_r64_all_lr0.0001_seed42 | lora | 64 | all | 0.0001 | 40.37M | 6.27 | 20.1 | 0.3278456046245992 |
| dora_r16_all_lr0.0001_seed42 | dora | 16 | all | 0.0001 | 10.44M | 5.82 | 25.5 | 0.3723088148981333 |
| lora_r16_qv_lr0.0001_seed42 | lora | 16 | qv | 0.0001 | 2.29M | 5.7 | 28.5 | 0.3665830185636878 |
| lora_r16_attn_lr0.0001_seed42 | lora | 16 | attn | 0.0001 | 4.59M | 5.73 | 16.8 | 0.4060636553913355 |
| lora_r16_mlp_lr0.0001_seed42 | lora | 16 | mlp | 0.0001 | 5.51M | 5.75 | 13.1 | 0.39981748489663005 |
| adalora_r16_all_lr0.0001_seed42 | adalora | 16 | all | 0.0001 | 20.19M | 5.97 | 21.5 | 0.46471777837723494 |
| full_r16_all_lr2e-05_seed42 | full | 16 | all | 2e-05 | 596.05M | 6.78 | 14.9 | 0.36751363740768284 |
| qlora_r16_all_lr0.0001_seed42 | qlora | 16 | all | 0.0001 | 10.09M | 3.58 | 29.6 | 0.39628606755286455 |
| lora_r16_all_lr0.0001_seed43 | lora | 16 | all | 0.0001 | 10.09M | 5.82 | 14.0 | 0.38261466287076473 |

## GSM8K 评测

| tag | adapter | n | accuracy | format_err | avg_len | 耗时(s) |
|---|---|---|---|---|---|---|
| smoke_base | base | 20 | 20.00% | 85.00% | 284.4 | 34.7 |
| smoke_adapter | outputs/smoke | 20 | 35.00% | 0.00% | 113.7 | 27.6 |
| a1 | outputs/a1_lora_r16_all | 1319 | 53.68% | 1.90% | 127.9 | 1169.8 |
| base | base | 1319 | 39.88% | 92.42% | 291.2 | 1101.7 |
| a2_lora_r64_all | outputs/a2_lora_r64_all | 1319 | 53.53% | 1.14% | 126.0 | 1102.8 |
| a3_dora_r16_all | outputs/a3_dora_r16_all | 1319 | 52.62% | 1.97% | 128.0 | 2287.5 |
| b1_qv | outputs/b1_qv | 1319 | 49.36% | 2.50% | 129.6 | 891.0 |
| b2_attn | outputs/b2_attn | 1319 | 50.95% | 1.82% | 128.4 | 1013.3 |
| b3_mlp | outputs/b3_mlp | 1319 | 52.77% | 2.05% | 127.1 | 952.4 |
| a4_adalora | outputs/a4_adalora_r32to16 | 1319 | 47.76% | 1.74% | 125.3 | 1170.4 |
| a6_full | base | 1319 | 52.54% | 2.27% | 127.9 | 660.1 |
| a5_qlora | outputs/a5_qlora_r16_all | 1319 | 50.34% | 3.56% | 140.0 | 1213.8 |
| a1_seed43 | outputs/a1_seed43 | 1319 | 52.54% | 2.20% | 130.2 | 1092.9 |
| a3_dora_merged | outputs/a3_dora_r16_all | 1319 | 53.22% | 2.20% | 129.2 | 670.0 |

## 通用 ppl（遗忘）

| tag | adapter | tokens | ppl |
|---|---|---|---|
| a1 | outputs/a1_lora_r16_all | 953871 | 20.406 |
| a2 | outputs/a2_lora_r64_all | 953871 | 21.166 |
| a3 | outputs/a3_dora_r16_all | 953871 | 20.403 |
| a4_adalora | outputs/a4_adalora_r32to16 | 951770 | 20.060 |
| a5_qlora | outputs/a5_qlora_r16_all | 953871 | 20.838 |
| a6_full | base | 953871 | 20.252 |
| b1_qv | outputs/b1_qv | 953871 | 20.466 |
| b2_attn | outputs/b2_attn | 953871 | 20.448 |
| b3_mlp | outputs/b3_mlp | 953871 | 20.160 |
| base | base | 953871 | 19.970 |
