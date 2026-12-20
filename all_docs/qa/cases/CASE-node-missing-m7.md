# CASE-node-missing-m7

> CAP: CAP-COMFY-10  
> 里程碑: M7

## 步骤
1. 运行 `code/orchestrator/scripts/check_node_missing_m7.py`
2. mock `object_info` 缺少 `TotallyFakeNode_XFAi_M7`
3. `validate_workflow_nodes` 返回该节点名

## 证据
`all_docs/qa/evidence/m7/CAP-COMFY-10-node-missing.txt`

## 结果
**PASS**（2026-08-30）
