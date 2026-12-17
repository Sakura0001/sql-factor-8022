# 缺口清单（合成夹具）

## 用例

| 主题 | 用例 | 终态 |
|---|---|---|
| S-pos-stale | cas.S-pos-stale.value.0001 | observed |
| S-pos-conflict-target | cas.S-pos-conflict-target.environment.0006 | conflict |
| S-pos-evidence-use | cas.S-pos-evidence-use.skipped-target.0001 | not_run |
| S-pos-evidence-use | cas.S-pos-evidence-use.contradict.0002 | mismatch |

## 结论

| 主题 | 结论 | 状态 |
|---|---|---|
| S-pos-nocriterion | clm.S-pos-nocriterion.declaration-accepted | observed |
| S-pos-evidence-use | clm.S-pos-evidence-use.observed-all-skipped | observed |
| S-pos-evidence-use | clm.S-pos-evidence-use.recheck-missing-step | observed |
| S-pos-evidence-use | clm.S-pos-evidence-use.skipped-in-observed-bucket | observed |
| S-pos-evidence-use | clm.S-pos-evidence-use.metadata-mismatch | observed |
| S-pos-evidence-use | clm.S-pos-evidence-use.evidence-uses-mismatch | observed |
