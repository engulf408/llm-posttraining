# P1–P5 自动汇总

## 训练
| run | steps | first loss | last loss | peak GB | minutes |
|---|---:|---:|---:|---:|---:|
| /workspace/outputs/a1_lora_r16 | 681 | 1.9552993774414062 | 0.3526933789253235 | 5.45 | 62.7 |
| /workspace/outputs/a2_lora_r64 | 681 | 0.4496512711048126 | 0.3629823923110962 | 5.9 | 61.0 |
| /workspace/outputs/a3_dora_r16 | 681 | 1.9538264274597168 | 0.3524591326713562 | 5.46 | 101.5 |
| /workspace/outputs/a4_qlora_r16 | 681 | 2.085346221923828 | 0.3650146722793579 | 5.82 | 74.3 |
| /workspace/outputs/a6_gsm8k_lora_r16 | 467 | 0.732016921043396 | 0.1621854603290558 | 3.54 | 41.7 |
| /workspace/outputs/a6p_ot3_lora_r16 | 100 | 0.712997555732727 | 0.4621947109699249 | 5.45 | 8.9 |
| /workspace/outputs/d1_qwen17b_lora_r16 | 681 | 1.1489101648330688 | 0.25167885422706604 | 7.77 | 61.8 |
| /workspace/outputs/p3_bc_06b | 166 | 0.5239798426628113 | 0.36043426394462585 | 5.05 | 14.8 |
| /workspace/outputs/p3_dpo_06b | 331 | 0.66796875 | 0.072265625 | 3.95 | 34.8 |
| /workspace/outputs/p3_grpo_06b | 250 | 3.790330524111596e-06 | 0.00015716883081040578 | 4.61 | 157.8 |
| /workspace/outputs/p3_ppo_06b | 131 | None | 0.23833805322647095 | 3.03 | 55.4 |
| /workspace/outputs/p4_dpo_17b | 373 | 0.64453125 | 0.08740234375 | 7.82 | 39.1 |
| /workspace/outputs/smoke_a1 | 5 | 1.951555848121643 | 0.6825295090675354 | 9.45 | 0.3 |
| /workspace/outputs/smoke_bc_06b | 1 | 0.40499064326286316 | 0.40499064326286316 | 2.2 | 0.0 |
| /workspace/outputs/smoke_d1_17b | 1 | 0.20104995369911194 | 0.20104995369911194 | 4.35 | 0.0 |
| /workspace/outputs/smoke_dpo_06b | 1 | 0.62109375 | 0.62109375 | 3.05 | 0.0 |
| /workspace/outputs/smoke_dpo_06b | 0 | 0.69140625 | 0.64453125 | 3.22 | 0.0 |
| /workspace/outputs/smoke_dpo_17b | 1 | 0.69140625 | 0.69140625 | 7.35 | 0.0 |
| /workspace/outputs/smoke_grpo_06b | 1 | 1.7591380725434647e-06 | 1.7591380725434647e-06 | 2.87 | 0.6 |
| /workspace/outputs/smoke_ppo_06b | 1 | None | 1.4988453388214111 | 2.05 | 0.5 |

## 评测
| file | kind | n | pass@1 | pass@k | format | ppl |
|---|---|---:|---:|---|---:|---:|
| eval_a1_C.json | eval | 300 | 0.1 | None | 0.5867 |  |
| eval_a2_lora_r64_C.json | eval | 300 | 0.1133 | None | 0.5733 |  |
| eval_a3_dora_r16_C.json | eval | 300 | 0.1133 | None | 0.5833 |  |
| eval_a4_qlora_r16_C.json | eval | 300 | 0.0967 | None | 0.45 |  |
| eval_a6_gsm8k_lora_r16_C.json | eval | 300 | 0.1 | None | 0.6967 |  |
| eval_a6p_ot3_lora_r16_C.json | eval | 300 | 0.0967 | None | 0.5767 |  |
| eval_d1_qwen17b_lora_r16_C.json | eval | 300 | 0.12 | None | 0.51 |  |
| p5_a2_lora_r64_gsm8k_test.json | eval | 1319 | 0.6065 | {} | 0.981 |  |
| p5_a2_lora_r64_gsmsymbolic.json | eval | 500 | 0.554 | {} | 0.974 |  |
| p5_a2_lora_r64_livemathbench.json | eval | 200 | 0.06 | {} | 0.65 |  |
| p5_a2_lora_r64_math500.json | eval | 500 | 0.322 | {} | 0.722 |  |
| p5_a3_dora_r16_gsm8k_test.json | eval | 1319 | 0.6179 | {} | 0.9826 |  |
| p5_a3_dora_r16_gsmsymbolic.json | eval | 500 | 0.546 | {} | 0.966 |  |
| p5_a3_dora_r16_livemathbench.json | eval | 200 | 0.06 | {} | 0.66 |  |
| p5_a3_dora_r16_math500.json | eval | 500 | 0.358 | {} | 0.736 |  |
| p5_a6_gsm8k_gsm8k_test.json | eval | 1319 | 0.5118 | {} | 0.981 |  |
| p5_a6_gsm8k_gsmsymbolic.json | eval | 500 | 0.46 | {} | 0.986 |  |
| p5_a6_gsm8k_livemathbench.json | eval | 200 | 0.04 | {} | 0.61 |  |
| p5_a6_gsm8k_math500.json | eval | 500 | 0.232 | {} | 0.806 |  |
| p5_a6p_ot3_gsm8k_test.json | eval | 1319 | 0.6255 | {} | 0.9864 |  |
| p5_a6p_ot3_gsmsymbolic.json | eval | 500 | 0.576 | {} | 0.978 |  |
| p5_a6p_ot3_livemathbench.json | eval | 200 | 0.06 | {} | 0.56 |  |
| p5_a6p_ot3_math500.json | eval | 500 | 0.358 | {} | 0.71 |  |
| p5_d1_gsm8k_test.json | eval | 1319 | 0.7862 | {} | 0.9871 |  |
| p5_d1_gsmsymbolic.json | eval | 500 | 0.772 | {} | 0.988 |  |
| p5_d1_livemathbench.json | eval | 200 | 0.105 | {} | 0.595 |  |
| p5_d1_math500.json | eval | 500 | 0.484 | {} | 0.738 |  |
| p5_p3_bc_gsm8k_test.json | eval | 1319 | 0.6194 | {} | 0.9924 |  |
| p5_p3_bc_gsmsymbolic.json | eval | 500 | 0.554 | {} | 0.99 |  |
| p5_p3_bc_livemathbench.json | eval | 200 | 0.08 | {} | 0.76 |  |
| p5_p3_bc_math500.json | eval | 500 | 0.39 | {} | 0.784 |  |
| p5_p3_dpo_gsm8k_test.json | eval | 1319 | 0.2676 | {} | 0.9204 |  |
| p5_p3_dpo_gsm8k_test_pass8.json | eval | 1319 | 0.2146 | {'8': 0.5830174374526156} | 0.906 |  |
| p5_p3_dpo_gsmsymbolic.json | eval | 500 | 0.196 | {} | 0.89 |  |
| p5_p3_dpo_livemathbench.json | eval | 200 | 0.06 | {} | 0.37 |  |
| p5_p3_dpo_math500.json | eval | 500 | 0.162 | {} | 0.616 |  |
| p5_p3_dpo_math500_pass8.json | eval | 500 | 0.136 | {'8': 0.408} | 0.642 |  |
| p5_p3_grpo_gsm8k_test.json | eval | 1319 | 0.6224 | {} | 0.9932 |  |
| p5_p3_grpo_gsm8k_test_pass8.json | eval | 1319 | 0.514 | {'8': 0.8559514783927218} | 0.9879 |  |
| p5_p3_grpo_gsmsymbolic.json | eval | 500 | 0.546 | {} | 0.996 |  |
| p5_p3_grpo_livemathbench.json | eval | 200 | 0.075 | {} | 0.805 |  |
| p5_p3_grpo_math500.json | eval | 500 | 0.366 | {} | 0.854 |  |
| p5_p3_grpo_math500_pass8.json | eval | 500 | 0.348 | {'8': 0.598} | 0.882 |  |
| p5_p3_ppo_gsm8k_test.json | eval | 1319 | 0.0 | {} | 0.0 |  |
| p5_p3_ppo_gsm8k_test_pass8.json | eval | 1319 | 0.0 | {'8': 0.000758150113722517} | 0.0023 |  |
| p5_p3_ppo_gsmsymbolic.json | eval | 500 | 0.0 | {} | 0.0 |  |
| p5_p3_ppo_livemathbench.json | eval | 200 | 0.0 | {} | 0.0 |  |
| p5_p3_ppo_math500.json | eval | 500 | 0.0 | {} | 0.0 |  |
| p5_p3_ppo_math500_pass8.json | eval | 500 | 0.0 | {'8': 0.002} | 0.0 |  |
| p5_p4_dpo_17b_gsm8k_test.json | eval | 1319 | 0.4261 | {} | 0.9545 |  |
| p5_p4_dpo_17b_gsmsymbolic.json | eval | 500 | 0.386 | {} | 0.946 |  |
| p5_p4_dpo_17b_livemathbench.json | eval | 200 | 0.045 | {} | 0.55 |  |
| p5_p4_dpo_17b_math500.json | eval | 500 | 0.25 | {} | 0.61 |  |
| p5_ppl_a2_lora_r64.json | ppl |  |  |  |  | 16.475 |
| p5_ppl_a3_dora_r16.json | ppl |  |  |  |  | 16.469 |
| p5_ppl_a6_gsm8k.json | ppl |  |  |  |  | 16.175 |
| p5_ppl_a6p_ot3.json | ppl |  |  |  |  | 16.218 |
| p5_ppl_p3_bc.json | ppl |  |  |  |  | 16.815 |
| p5_ppl_p3_dpo.json | ppl |  |  |  |  | 16.478 |
| p5_ppl_p3_grpo.json | ppl |  |  |  |  | 16.451 |
| p5_ppl_p3_ppo.json | ppl |  |  |  |  | 17.301 |
| p5_ppl_selected_sft.json | ppl |  |  |  |  | 16.475 |
| p5_selected_sft_gsm8k_test.json | eval | 1319 | 0.6156 | {} | 0.9803 |  |
| p5_selected_sft_gsm8k_test_pass8.json | eval | 1319 | 0.4905 | {'8': 0.846095526914329} | 0.9515 |  |
| p5_selected_sft_gsmsymbolic.json | eval | 500 | 0.578 | {} | 0.97 |  |
| p5_selected_sft_livemathbench.json | eval | 200 | 0.08 | {} | 0.66 |  |
| p5_selected_sft_math500.json | eval | 500 | 0.348 | {} | 0.7 |  |
| p5_selected_sft_math500_pass8.json | eval | 500 | 0.258 | {'8': 0.558} | 0.698 |  |
| selected_sft.json | selection |  |  |  |  |  |
