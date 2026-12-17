"""已停用：对已封存证据做派生重新分析（fix-03 批次一收口）。

    python3 -m tools.reclassify_evidence        # 只打印停用说明，退出码 2

为什么停用
----------
本工具原先按“整例是否出现过错误（had_error）”给 ``expect=conflict`` 的用例派生
结论：只要用例里任何一步报错就算与预期一致。fix-03 任务 02 已确认这是判定器缺陷
（其他步骤报错、目标步骤被跳过、同错误号错阶段都会得到 as_expected），继续保留
这段逻辑会给出**错误且看起来合理**的结论，因此不再以任何形式运行它。

为什么不能直接改成“调用当前判定语义”
--------------------------------------
* 当前判定语义（``lab/mysql8022/run.py::classify_case`` + ``conflict_target``）依赖
  计划里的目标步骤声明；用**当前**计划去重判**旧封存运行**会把计划漂移当成结论
  （``plans/8022`` 与封存运行自带的 ``plan.json`` 已不一致时尤其危险）。
* 任务 02 明确要求：旧档案缺少独立判据时**不得升级为已验证**，派生重判无法证明
  “目标动作确实执行过”，只能重新制造歧义。

替代做法
--------
* 判定器与独立重算：``python3 -m checks.semantic``（D14 conflict_target 定位目标步骤，
  D16 evidence_use 核对证据用途分桶）。
* 结构性校验：``python3 -m tools.factor_validate.validate``。
* 需要重新判定时，按共用约束重新展开并在两个全新实例完整重跑
  （``lab.mysql8022.run`` + ``tools.compare_runs``），不要对封存证据做派生重判。

本模块不读、不写任何封存证据，也不会再输出 reviews/reclassify-8022/ 下的文件。
"""
from __future__ import annotations

import json
import sys

REASON = "整例 had_error 派生的 conflict 判定已确认为缺陷（fix-03 任务 02），本工具停用"
REPLACEMENT = [
    "python3 -m checks.semantic            # D14 conflict_target / D16 evidence_use",
    "python3 -m tools.factor_validate.validate",
    "需要重新判定：重新展开计划并在两个全新实例完整重跑（lab.mysql8022.run + tools.compare_runs）",
]
EXIT_CODE = 2


def main(argv=None):
    payload = {
        "tool": "tools.reclassify_evidence",
        "status": "disabled",
        "reason": REASON,
        "writes": [],
        "replacement": REPLACEMENT,
        "exit_code": EXIT_CODE,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2), file=sys.stdout)
    print("tools.reclassify_evidence 已停用：不得对封存证据做整例 had_error 的派生重判。",
          file=sys.stderr)
    return EXIT_CODE


if __name__ == "__main__":
    raise SystemExit(main())
