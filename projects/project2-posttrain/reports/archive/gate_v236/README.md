# v2.3.6 gate PASS（已作废）

该目录为旧 DPO pairs=2655（B 全量）口径的 v2.3.6 gate PASS 工件；v2.3.7 gate/full 改用 band pairs 503，**本目录不得作为 full 放行依据**。

- 保留原因：历史证据（S 级，不删除）；验收/审计可追溯。
- 当前 canonical：`../../gate/`（已清空，等待 **v2.3.8** gate PASS 回传；v2.3.7 FAIL 证据在 `reviews/gate_v237_fail_20261203/`）。
- full 放行门禁：`../../../scripts/check_gate_contract.py` 会拒绝本目录旧口径。
