# reviews/final

只放最终有效审计 / 持续角色基线报告。

当前：

- DAPO 四机制实现审计（v2.3.6）
- DPO/PPO/GRPO 设计审计
- Full Preflight 工件审计（v2.3.6 技术侧；历史时点）
- auditor3 交叉确认（v2.3.6/v2.3.7 不放行 full；历史时点）
- **v2.3.7 持续角色基线（2026-12-03 20:49–21:05）**：
  - `architecture_baseline_v237_20261203-2049.md`（architect）
  - `audit_20261203-2050_v237_baseline.md`（auditor）
  - `audit_20261203-2105_v237_contract_p0.md`（auditor）
  - `final_crosscheck_20261203-2052_v237_baseline_auditor3.md`（auditor3；**工作区 20:50 更新版为准，304773c 提交旧版仅历史快照**）
- 面试官评分
- 文档维护记录（`doc_maintenance_20261203.md`，非审计；随版本更新）

规则：

- 新最终审计/基线报告放这里；
- 过程轮次放 `../archive/`；
- gate FAIL 原始证据放 `../gate_fail_20261203/`；旧 v2.3.6 gate PASS 归档在 `../../projects/project2-posttrain/reports/archive/gate_v236/`；
- 不复制/改写历史正文。
