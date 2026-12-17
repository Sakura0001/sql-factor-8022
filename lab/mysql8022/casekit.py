"""Helpers for scenario plugins. No registry: plugins are discovered by path."""
from __future__ import annotations

import re


def nullcell():
    return {"t": "null"}


def hexcell(hexstr):
    h = hexstr.upper()
    return {"t": "bytes", "hex": h, "len": len(h) // 2}


def strcell(value):
    return {"t": "str", "v": value}


def intcell(value):
    return {"t": "int", "v": int(value)}


def deccell(value):
    return {"t": "decimal", "v": str(value)}


def step(sql, expected=None, phase="sql", basis=None):
    out = {"sql": sql, "expected": expected, "phase": phase}
    if basis:
        out["basis"] = basis
    return out


def case(package, scenario_slug, seq, factors, steps, expect="success", bindings=None,
         session=None, notes="", no_criterion_reason=None, resolved=None, series=None,
         conflict_expect=None, conflict_basis=None, reset_sql=None, cleanup_sql=None):
    scenario_id = f"scn.{package}.{scenario_slug}"
    case_id = f"cas.{package}.{scenario_slug}.{seq:04d}"
    return {
        "case_id": case_id,
        "scenario_id": scenario_id,
        "package": package,
        "expect": expect,
        "factors": factors,
        "bindings": bindings or [],
        "session": session or {},
        "steps": steps,
        "notes": notes,
        "no_criterion_reason": no_criterion_reason,
        "resolved": resolved or {},
        "series": series,
        "conflict_expect": conflict_expect,
        "conflict_basis": conflict_basis,
        "reset_sql": reset_sql,
        "cleanup_sql": cleanup_sql,
    }


def binding(case_id, alias, entity_kind, entity_ref, role, steps, decl=None, primary=False, note="",
            slug=None, factors=None):
    """角色绑定。

    factors（可选）：该实体实例自身的原子因子取值 {factor_id: level_id}。
    用于表达「父键宽度 4 / 子键宽度 8」「输入值两字节尾零」这类必须落在同一实体上的条件，
    避免用整例共现拼出伪组合。
    """
    if slug is None:
        slug = alias if alias else entity_ref.split(".")[-1].lower().replace("_", "-")
    slug = "".join(ch if (ch.isalnum() or ch == "-") else "-" for ch in slug.lower()).strip("-")
    steps = [f"{case_id}.{s}" if re.fullmatch(r"s\d{2}", str(s)) else s for s in steps]
    out = {
        "binding_id": f"{case_id}.bnd.{slug}.{role}",
        "alias": alias,
        "entity_kind": entity_kind,
        "entity_ref": entity_ref,
        "decl": decl,
        "role": role,
        "primary": primary,
        "steps": steps,
        "note": note,
    }
    if factors:
        out["factors"] = dict(factors)
    return out
