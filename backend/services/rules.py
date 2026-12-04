# -*- coding: utf-8 -*-
"""咖啡烘焙曲线台 · 行业规则册（功能题切口预留）。"""
from __future__ import annotations
from typing import Any

CHAIN = '生豆入仓 → 烘焙批 → 温升曲线 → 一爆标记 → 出豆冷却 → 色泽杯测 → 含水复测 → 出厂封袋'
FORBID = '渥堆/F0/扣留匣/放行证/轧染/切向/波美'
PRODUCT = 'cc-coffroast-lab'

def rule_beans_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """生豆入仓入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '草稿')
    return {
        "step": 1,
        "slug": 'beans',
        "title": '生豆入仓',
        "table": 'green_bean',
        "status": status,
        "default_status": '草稿',
        "hint": f"{title}当前态={{status}}；主链={{CHAIN}}",
    }

def rule_beans_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """生豆入仓阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_beans_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("生豆入仓仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("生豆入仓失败档禁止签发类写口")
    return out

def rule_batches_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """烘焙批入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '试焙')
    return {
        "step": 2,
        "slug": 'batches',
        "title": '烘焙批',
        "table": 'roast_batch',
        "status": status,
        "default_status": '试焙',
        "hint": f"{title}当前态={{status}}；主链={{CHAIN}}",
    }

def rule_batches_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """烘焙批阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_batches_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("烘焙批仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("烘焙批失败档禁止签发类写口")
    return out

def rule_curves_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """温升曲线入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '待开')
    return {
        "step": 3,
        "slug": 'curves',
        "title": '温升曲线',
        "table": 'roast_curve',
        "status": status,
        "default_status": '待开',
        "hint": f"{title}当前态={{status}}；主链={{CHAIN}}",
    }

def rule_curves_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """温升曲线阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_curves_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("温升曲线仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("温升曲线失败档禁止签发类写口")
    return out

def rule_cracks_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """一爆标记入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '未记')
    return {
        "step": 4,
        "slug": 'cracks',
        "title": '一爆标记',
        "table": 'first_crack',
        "status": status,
        "default_status": '未记',
        "hint": f"{title}当前态={{status}}；主链={{CHAIN}}",
    }

def rule_cracks_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """一爆标记阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_cracks_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("一爆标记仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("一爆标记失败档禁止签发类写口")
    return out

def rule_cools_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """出豆冷却入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '降温中')
    return {
        "step": 5,
        "slug": 'cools',
        "title": '出豆冷却',
        "table": 'bean_cool',
        "status": status,
        "default_status": '降温中',
        "hint": f"{title}当前态={{status}}；主链={{CHAIN}}",
    }

def rule_cools_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """出豆冷却阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_cools_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("出豆冷却仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("出豆冷却失败档禁止签发类写口")
    return out

def rule_cups_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """色泽杯测入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '待测')
    return {
        "step": 6,
        "slug": 'cups',
        "title": '色泽杯测',
        "table": 'cup_color',
        "status": status,
        "default_status": '待测',
        "hint": f"{title}当前态={{status}}；主链={{CHAIN}}",
    }

def rule_cups_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """色泽杯测阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_cups_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("色泽杯测仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("色泽杯测失败档禁止签发类写口")
    return out

def rule_moistures_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """含水复测入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '未测')
    return {
        "step": 7,
        "slug": 'moistures',
        "title": '含水复测',
        "table": 'moisture_recheck',
        "status": status,
        "default_status": '未测',
        "hint": f"{title}当前态={{status}}；主链={{CHAIN}}",
    }

def rule_moistures_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """含水复测阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_moistures_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("含水复测仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("含水复测失败档禁止签发类写口")
    return out

def rule_packs_entry(row: dict[str, Any] | None = None) -> dict[str, Any]:
    """出厂封袋入口规则：状态与邻工序对照。"""
    row = row or {}
    status = str(row.get("status") or '草稿')
    return {
        "step": 8,
        "slug": 'packs',
        "title": '出厂封袋',
        "table": 'pack_seal',
        "status": status,
        "default_status": '草稿',
        "hint": f"{title}当前态={{status}}；主链={{CHAIN}}",
    }

def rule_packs_blockers(row: dict[str, Any] | None = None) -> list[str]:
    """出厂封袋阻断文案（基线占位，出题时钉死真门闩）。"""
    info = rule_packs_entry(row)
    out = []
    if info["status"] in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配"}:
        out.append("出厂封袋仍为试/草稿档，下游正式写口应拒")
    if info["status"] in {"失败"}:
        out.append("出厂封袋失败档禁止签发类写口")
    return out

def all_rule_entries() -> list[dict[str, Any]]:
    return [
        rule_beans_entry(),
        rule_batches_entry(),
        rule_curves_entry(),
        rule_cracks_entry(),
        rule_cools_entry(),
        rule_cups_entry(),
        rule_moistures_entry(),
        rule_packs_entry(),
    ]

def rules_bundle() -> dict[str, Any]:
    return {
        "product": PRODUCT,
        "chain": CHAIN,
        "forbid": FORBID,
        "entries": all_rule_entries(),
    }

