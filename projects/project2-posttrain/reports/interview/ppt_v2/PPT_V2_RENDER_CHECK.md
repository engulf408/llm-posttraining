# PPT v2 渲染 / 校验记录

> 日期：2026-12-07
> 对象：`projects/project2-posttrain/reports/interview/ppt_v2/项目2_后训练实验_面试汇报_v2_20261207.pptx`
> 构建脚本：`projects/project2-posttrain/scripts/build_ppt_v2.py`（单脚本完成：读结果 JSON → 断言数字 → 画 9 张图 → 生成 18 页 PPT → 重新打开自检）

## 1. 结构校验（python-pptx 重新打开，脚本内自动执行）

```text
size      : 13.333 x 7.500 in (16:9)
slides    : 18 / 18
pictures  : 9   tables: 15   (>= 5 figures/tables required)
notes     : 每页 204–409 字符，全部 >= 80
numbers   : verify_numbers() 通过（E macro / 主比较 CI / held-out 204 / pass@k 250 / abstention / 1.7B / PPO 日志逐项对齐 FINAL_RESULTS_SUMMARY 与结果 JSON）
forbidden : 0 处违规（2/3/7/8/12/15/17 页为“不能写”清单页，仅引用禁止表述并显式标注）
overflow  : 0 个文本溢出告警；所有形状在页面边界内
old deck  : sha256 前后一致（2638b25c…40037d），旧 PPT 未被覆盖
RESULT    : PASS
```

逐页（pics / tables / notes 长度 / 标题）：

| 页 | pics | tables | notes | 标题 |
|---|---:|---:|---:|---|
| S01 | 0 | 0 | 219 | 后训练实验：SFT 选型、RL 方法比较与负结果归因 |
| S02 | 0 | 0 | 244 | 一页速览：三个结论、一个决策 |
| S03 | 0 | 0 | 288 | 把「能不能上线」拆成三个可证伪问题 |
| S04 | 0 | 1 | 243 | 数据切分：题级互斥 + E 只评一次 |
| S05 | 0 | 1 | 204 | 证据地图：1 个 primary + 5 个 secondary |
| S06 | 1 | 1 | 228 | SFT 起点：A2 与 A3 基本打平，选 A2 |
| S07 | 0 | 2 | 359 | RL 方法：四方法同分布同预算 |
| S08 | 2 | 0 | 311 | E 主结果：DAPO 最高，但不显著优于 GRPO |
| S09 | 0 | 1 | 304 | E primary 归因：bounded null，不是「DAPO 无效」 |
| S10 | 1 | 1 | 274 | held-out 204：分布内有描述性提升 |
| S11 | 1 | 1 | 293 | 迁移归因：提升集中在分布内 |
| S12 | 1 | 1 | 318 | pass@k：没有采样覆盖优势 |
| S13 | 1 | 1 | 317 | abstention：GRPO 覆盖最高，DAPO 风险最差 |
| S14 | 1 | 1 | 350 | 1.7B scale check：只有方向性 |
| S15 | 1 | 1 | 352 | PPO 失败归因：invalid + protocol deviation |
| S16 | 0 | 2 | 409 | 工程交付：verifier 卡死修复 |
| S17 | 0 | 1 | 269 | 归因总表：一个 bounded null + 五个解释 |
| S18 | 0 | 0 | 319 | 决策：不上线 DAPO |

## 2. 渲染校验（真实 PowerPoint 渲染，非仅文本检查）

LibreOffice 在本机不可用，因此改用 **Microsoft PowerPoint 16.0 COM 自动化**做真实渲染：

```powershell
$ppt = New-Object -ComObject PowerPoint.Application
$pres = $ppt.Presentations.Open($deck, $true, $false, $false)   # ReadOnly, 无窗口
$pres.Export($out, "PNG", 1600, 900)                            # 18 页全部导出
```

```text
导出结果：18/18 页 PNG，1600x900，位于 reports/interview/ppt_v2/_work/preview/幻灯片{1..18}.PNG
人工复核：18 页逐页目检（重点：S02/S04/S07/S08/S10/S11/S12/S13/S14/S15/S16/S17/S18）
修复过的渲染问题（均已回归验证）：
  1  图 F1 的 -0.22pp 虚线标注压住 40.84% 数值标签 -> 移除图内标注，差值只留在 F2
  2  图 F2 顶部结论句与 x 轴刻度文字重叠 -> 结论句移到图内左上角
  3  图 F4 dumbbell 单 seed 标签压住菱形、per-seed 标签压住圆点 -> 单 seed 不画点标签，标签偏移 ±0.20
  4  图 F5 “CI 跨 0”与 -0.22 数值重叠、误差棒穿过数值 -> 数值移到 CI 上沿，无 CI 臂写“（CI 跨 0）”
  5  图 F6 三臂 pass@8 末点数值互相重叠 -> 改为右侧图例（pass@1 / pass@8）
  6  图 F7 “校准目标 5%”被柱子遮挡、转人工数值对比度低 -> 图例移到面板标题行、数值改深色
  7  图 F8 参考线标签压住 y 轴标题 -> 上调 y 上限到 62、标签移到参考线下方
  8  图 F9 PPO 原始日志逐点锯齿不可读 -> 细线=原始值、粗线=10 步滑动均值；panel2 图例并入标题
  9  S04 流水线箭头未居中、边界框留白过大 -> 箭头居中，补“为什么这样切”说明
  10 S07 gate 面板左右两列文字挤在一起 -> 改为上下堆叠 + 结论行
  11 S14 边界框只有两行、底部空 -> 补“要证明容量：1.7B 250 步 × 2 seed × full E”
```

## 3. 内容红线自检（脚本内自动）

```text
必含项（全部命中）：E primary null、held-out 204、pass@k 250、abstention、1.7B、
                     PPO 失败归因、决策“不上线 DAPO”
数字一致：40.84 / 40.62 / 39.65 / -0.22pp / +1.28pp / 18.63 / 21.81 / 24.26 /
          pass@8 59.2 vs 60.0 / coverage 55.4 / wrong-accept 8.5 / 52.4 / 51.0 / 49.8
禁止表述：0 处（不写 DAPO 显著、RL 无效、容量唯一原因、held-out 等于 E）
1.7B 边界：每页/图均标 100 步 · group_size 4 · 单 seed 42 · E_math500 only
```

## 4. 人工复核遗留说明（不影响交付）

```text
1. 个别页面（S02/S04/S12/S13）卡片或面板底部有 0.3–0.6in 留白，属于版式呼吸空间
2. S09 全宽归因表为 11 行 8.7pt，投影/共享屏幕时建议主讲人放大到“适应窗口”
3. _work/ 下为中间产物（sources.json、preview、build_verify.log），不属于交付物
```
