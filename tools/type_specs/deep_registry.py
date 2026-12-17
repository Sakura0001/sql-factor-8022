"""深度样板注册表：包名 -> 提供 deep_cases / deep_factors / deep_claims 的模块。

审计 P1 要求：必需模块缺失、签名错误、重复注册都必须显式失败，
不能靠捕获 ImportError / TypeError 静默降级。
"""
from __future__ import annotations

import importlib
import inspect
import os

_MODULE_NAMES = ("tinyint_deep", "binary_deep", "bit_deep")
# 非破坏性回退开关：KB8022_DISABLE_DEEP=binary_deep[,tinyint_deep]
# 只用于回退演练与应急关闭，文件保留在仓库内；未知模块名会直接报错。
_DISABLED = {name.strip() for name in os.environ.get("KB8022_DISABLE_DEEP", "").split(",") if name.strip()}
_UNKNOWN = _DISABLED - set(_MODULE_NAMES)
if _UNKNOWN:
    raise RuntimeError(f"KB8022_DISABLE_DEEP 含未知深度模块：{sorted(_UNKNOWN)}")

_MODULES = {}
for _name in _MODULE_NAMES:
    if _name in _DISABLED:
        continue
    # 不捕获 ImportError：注册表是生成链路的必需依赖，缺失必须立刻失败。
    _mod = importlib.import_module(f"tools.type_specs.{_name}")
    _packages = getattr(_mod, "DEEP_PACKAGES", None) or [getattr(_mod, "DEEP_PACKAGE", None)]
    for _pkg in _packages:
        if not _pkg:
            continue
        if _pkg in _MODULES:
            raise RuntimeError(f"深度模块重复注册包 {_pkg}："
                               f"{_MODULES[_pkg].__name__} 与 {_mod.__name__}")
        _MODULES[_pkg] = _mod
    for _fn in ("deep_cases", "deep_factors", "deep_claims"):
        if not callable(getattr(_mod, _fn, None)):
            raise RuntimeError(f"深度模块 {_mod.__name__} 缺少必需函数 {_fn}")


def module_for(package):
    return _MODULES.get(package)


def registered_packages():
    return sorted(_MODULES)


def deep_cases(package, catalog, kit):
    mod = module_for(package)
    return mod.deep_cases(catalog, kit) if mod else []


def deep_factors(package):
    mod = module_for(package)
    return mod.deep_factors(package) if mod else []


def deep_claims(package):
    mod = module_for(package)
    if not mod:
        return []
    signature = inspect.signature(mod.deep_claims)
    if len(signature.parameters) >= 1:
        return list(mod.deep_claims(package))
    return list(mod.deep_claims())
