# -*- coding: utf-8 -*-
"""联读门闩 · 咖啡烘焙曲线台。"""
from __future__ import annotations
from typing import Any
from db import connect


def snapshot(ref: str = "") -> dict[str, Any]:
    from services import curves_svc, cracks_svc
    with connect() as conn:
        packs = {
            "beans": conn.execute("SELECT * FROM green_bean ORDER BY id DESC LIMIT 8").fetchall(),
            "batches": conn.execute("SELECT * FROM roast_batch ORDER BY id DESC LIMIT 8").fetchall(),
            "curves": conn.execute("SELECT * FROM roast_curve ORDER BY id DESC LIMIT 8").fetchall(),
            "cracks": conn.execute("SELECT * FROM first_crack ORDER BY id DESC LIMIT 8").fetchall(),
            "cools": conn.execute("SELECT * FROM bean_cool ORDER BY id DESC LIMIT 8").fetchall(),
            "cups": conn.execute("SELECT * FROM cup_color ORDER BY id DESC LIMIT 8").fetchall(),
            "moistures": conn.execute("SELECT * FROM moisture_recheck ORDER BY id DESC LIMIT 8").fetchall(),
            "packs": conn.execute("SELECT * FROM pack_seal ORDER BY id DESC LIMIT 8").fetchall(),
        }
    out = {k: [dict(r) for r in rows] for k, rows in packs.items()}
    checks = []
    for k, rows in out.items():
        ok = bool(rows)
        checks.append({
            "title": k,
            "ok": ok,
            "detail": ("已有记录" if ok else "尚无记录") + (f" · 引用={ref}" if ref else ""),
        })

    # 门闩旁证：按批号把未闭曲线与已记一爆拆开，未闭绝不涂绿。
    if ref:
        curve_ready = curves_svc.readiness_for_batch(ref)
        checks = [c for c in checks if c["title"] not in ("curves", "cracks")]
        checks.append({
            "title": "curves",
            "ok": curve_ready["ok"],
            "detail": curve_ready["detail"] + f" · 引用={ref}",
        })
        formal_batches = {r.get("batch_no") for r in cracks_svc.formal_items()}
        crack_ok = ref in formal_batches
        if crack_ok:
            crack_detail = f"一爆已正式登记 · 引用={ref}"
        else:
            crack_detail = curve_ready["detail"] + f" · 引用={ref}"
        checks.append({"title": "cracks", "ok": crack_ok, "detail": crack_detail})

    from services.rules import rules_bundle
    return {
        "ref": ref,
        "pages": out,
        "rules": rules_bundle(),
        "readiness": {
            "summary_zh": "联读齐套概览（曲线未闭禁记一爆门闩已钉）",
            "checks": checks,
        },
    }


def triage() -> dict[str, Any]:
    items = []
    snap = snapshot()
    for c in snap["readiness"]["checks"]:
        if not c["ok"]:
            items.append({"kind": "缺册", "ref": c["title"], "text": c["detail"]})
    # 未闭曲线批次必须进阻断队列，值守页见红，禁止记一爆。
    from services import curves_svc
    for row in curves_svc.open_batches():
        items.append({
            "kind": "曲线未闭",
            "ref": row["batch_no"],
            "text": f"温升曲线未闭（当前态 {row['status']}），禁止记一爆",
        })
    from services.rules import all_rule_entries
    for e in all_rule_entries():
        if e.get("status") in {"草稿", "试焙", "试煮", "试凝", "试拆", "试配", "失败"}:
            items.append({"kind": "规则提示", "ref": e["slug"], "text": e["hint"]})
    return {"count": len(items), "items": items}


def board() -> dict[str, Any]:
    t = triage()
    from services.rules import rules_bundle
    return {"title": '咖啡烘焙曲线台', "triage": t, "chain": '生豆入仓 → 烘焙批 → 温升曲线 → 一爆标记 → 出豆冷却 → 色泽杯测 → 含水复测 → 出厂封袋', "rules": rules_bundle()}
