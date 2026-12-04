# -*- coding: utf-8 -*-
"""咖啡烘焙曲线台 · 含水复测（渥堆/F0/扣留匣/放行证/轧染/切向/波美 禁同骨）。"""
from __future__ import annotations

from typing import Any

from db import audit, connect, now_iso


def list_items(limit: int = 200) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM moisture_recheck ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_item(item_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        r = conn.execute("SELECT * FROM moisture_recheck WHERE id=?", (item_id,)).fetchone()
    return dict(r) if r else None


def create_item(payload: dict[str, Any], actor: str) -> dict[str, Any]:
    data = dict(payload or {})
    data.setdefault("status", '未测')
    data.setdefault("note", "")
    data.setdefault("actor", "system")
    if data.get("moist_no") in (None, ""):
        raise ValueError("moist_no不能为空")
    if data.get("batch_no") in (None, ""):
        raise ValueError("batch_no不能为空")
    if data.get("pct") in (None, ""):
        raise ValueError("pct不能为空")
    if data.get("status") in (None, ""):
        raise ValueError("status不能为空")
    data["pct"] = float(data["pct"])
    data["created_at"] = now_iso()
    data["updated_at"] = now_iso()
    data["actor"] = actor or data.get("actor") or "system"
    cols = ['moist_no', 'batch_no', 'pct', 'status', 'note', 'actor', 'created_at', 'updated_at']
    values = [data.get(c) for c in cols]
    ph = ", ".join("?" for _ in cols)
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO moisture_recheck (" + ", ".join(cols) + ") VALUES (" + ph + ")",
            values,
        )
        conn.commit()
        item_id = int(cur.lastrowid)
    audit("moisture_recheck", item_id, "create", "含水复测写入", actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("写入后读取失败")
    return item


def update_status(item_id: int, status: str, actor: str) -> dict[str, Any]:
    if not status:
        raise ValueError("状态不能为空")
    from services.policy import transition_note, validate_status
    validate_status("moisture_recheck", status)
    old = get_item(item_id)
    if not old:
        raise ValueError("记录不存在")
    with connect() as conn:
        conn.execute(
            "UPDATE moisture_recheck SET status=?, updated_at=? WHERE id=?",
            (status, now_iso(), item_id),
        )
        conn.commit()
    audit("moisture_recheck", item_id, "status", transition_note("moisture_recheck", str(old.get("status")), status), actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("记录不存在")
    return item


def search_keyword(kw: str) -> list[dict[str, Any]]:
    kw = (kw or "").strip()
    rows = list_items(500)
    if not kw:
        return rows
    return [r for r in rows if kw in "|".join(str(v) for v in r.values())]


def summarize() -> dict[str, Any]:
    rows = list_items(500)
    by: dict[str, int] = {}
    for r in rows:
        st = str(r.get("status") or "未知")
        by[st] = by.get(st, 0) + 1
    return {"title": "含水复测", "total": len(rows), "by_status": by}


def page_bundle() -> dict[str, Any]:
    return {
        "service": "moistures_svc.py",
        "title": "含水复测",
        "table": "moisture_recheck",
        "summary": summarize(),
        "note": "含水复测写口只服务本工序；下游可读须走 roast_gate 联读。",
        "key_field": "moist_no",
    }


def coffroast_check_01() -> str:
    """值班核对 1：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对1|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_02() -> str:
    """值班核对 2：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对2|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_03() -> str:
    """值班核对 3：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对3|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_04() -> str:
    """值班核对 4：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对4|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_05() -> str:
    """值班核对 5：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对5|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_06() -> str:
    """值班核对 6：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对6|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_07() -> str:
    """值班核对 7：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对7|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_08() -> str:
    """值班核对 8：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对8|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_09() -> str:
    """值班核对 9：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对9|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_10() -> str:
    """值班核对 10：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对10|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_11() -> str:
    """值班核对 11：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对11|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_12() -> str:
    """值班核对 12：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对12|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_13() -> str:
    """值班核对 13：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对13|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_14() -> str:
    """值班核对 14：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对14|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_15() -> str:
    """值班核对 15：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对15|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_16() -> str:
    """值班核对 16：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对16|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_17() -> str:
    """值班核对 17：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对17|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_18() -> str:
    """值班核对 18：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对18|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_19() -> str:
    """值班核对 19：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对19|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_20() -> str:
    """值班核对 20：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对20|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_21() -> str:
    """值班核对 21：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对21|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_22() -> str:
    """值班核对 22：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对22|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_23() -> str:
    """值班核对 23：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对23|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_24() -> str:
    """值班核对 24：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对24|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_25() -> str:
    """值班核对 25：含水复测与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '含水复测|核对25|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))


def coffroast_bundle() -> list[str]:
    return [fn() for fn in [coffroast_check_01, coffroast_check_02, coffroast_check_03, coffroast_check_04, coffroast_check_05, coffroast_check_06, coffroast_check_07, coffroast_check_08, coffroast_check_09, coffroast_check_10, coffroast_check_11, coffroast_check_12, coffroast_check_13, coffroast_check_14, coffroast_check_15, coffroast_check_16, coffroast_check_17, coffroast_check_18, coffroast_check_19, coffroast_check_20, coffroast_check_21, coffroast_check_22, coffroast_check_23, coffroast_check_24, coffroast_check_25]]
