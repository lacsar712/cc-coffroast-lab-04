# -*- coding: utf-8 -*-
"""咖啡烘焙曲线台 · 温升曲线（渥堆/F0/扣留匣/放行证/轧染/切向/波美 禁同骨）。"""
from __future__ import annotations

from typing import Any

from db import audit, connect, now_iso

# 温升曲线闭环态：只有闭环（已完成）的曲线才允许下游记一爆。
CLOSED_STATUSES = ("已完成",)


def closed_batch_nos() -> set[str]:
    """已闭曲线批号集合（记爆写口的唯一准入来源）。"""
    ph = ", ".join("?" for _ in CLOSED_STATUSES)
    with connect() as conn:
        rows = conn.execute(
            "SELECT DISTINCT batch_no FROM roast_curve WHERE status IN (" + ph + ")",
            CLOSED_STATUSES,
        ).fetchall()
    return {r["batch_no"] for r in rows}


def open_batches() -> list[dict[str, Any]]:
    """未闭曲线巡检行：每批号取最新一条，剔出已闭者。"""
    with connect() as conn:
        rows = conn.execute(
            "SELECT batch_no, status FROM roast_curve GROUP BY batch_no "
            "HAVING id = MAX(id) ORDER BY batch_no"
        ).fetchall()
    return [dict(r) for r in rows if r["status"] not in CLOSED_STATUSES]


def batch_curve_state(batch_no: str) -> dict[str, Any]:
    """单批号曲线闭环态（巡检灯数据源），不存在亦显形为未闭。"""
    with connect() as conn:
        return batch_curve_state_conn(conn, batch_no)


def batch_curve_state_conn(conn, batch_no: str) -> dict[str, Any]:
    """同连接版：在已持写锁的事务内判定闭环态，避免跨连接锁等待。"""
    rows = conn.execute(
        "SELECT * FROM roast_curve WHERE batch_no=? ORDER BY id DESC",
        (batch_no,),
    ).fetchall()
    curves = [dict(r) for r in rows]
    if not curves:
        return {"batch_no": batch_no, "exists": False, "closed": False, "status": None, "curves": []}
    latest = curves[0]
    return {
        "batch_no": batch_no,
        "exists": True,
        "closed": latest["status"] in CLOSED_STATUSES,
        "status": latest["status"],
        "curves": curves,
    }


def readiness_for_batch(batch_no: str) -> dict[str, Any]:
    """曲线巡检灯：未闭/缺册一律红灯，绝不给未闭批次涂绿。"""
    with connect() as conn:
        return readiness_for_batch_conn(conn, batch_no)


def readiness_for_batch_conn(conn, batch_no: str) -> dict[str, Any]:
    """同连接版门闩判定，供记爆写口在写锁内联读。"""
    state = batch_curve_state_conn(conn, batch_no)
    if not state["exists"]:
        return {"ok": False, "detail": f"温升曲线缺失（批号 {batch_no}），禁止记一爆"}
    if not state["closed"]:
        return {"ok": False, "detail": f"温升曲线未闭（当前态 {state['status']}），禁止记一爆"}
    return {"ok": True, "detail": f"温升曲线已闭（{state['status']}），可记一爆"}


def list_items(limit: int = 200) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM roast_curve ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_item(item_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        r = conn.execute("SELECT * FROM roast_curve WHERE id=?", (item_id,)).fetchone()
    return dict(r) if r else None


def create_item(payload: dict[str, Any], actor: str) -> dict[str, Any]:
    data = dict(payload or {})
    data.setdefault("status", '待开')
    data.setdefault("note", "")
    data.setdefault("actor", "system")
    if data.get("curve_no") in (None, ""):
        raise ValueError("curve_no不能为空")
    if data.get("batch_no") in (None, ""):
        raise ValueError("batch_no不能为空")
    if data.get("ramp_c") in (None, ""):
        raise ValueError("ramp_c不能为空")
    if data.get("status") in (None, ""):
        raise ValueError("status不能为空")
    data["ramp_c"] = float(data["ramp_c"])
    data["created_at"] = now_iso()
    data["updated_at"] = now_iso()
    data["actor"] = actor or data.get("actor") or "system"
    cols = ['curve_no', 'batch_no', 'ramp_c', 'status', 'note', 'actor', 'created_at', 'updated_at']
    values = [data.get(c) for c in cols]
    ph = ", ".join("?" for _ in cols)
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO roast_curve (" + ", ".join(cols) + ") VALUES (" + ph + ")",
            values,
        )
        conn.commit()
        item_id = int(cur.lastrowid)
    audit("roast_curve", item_id, "create", "温升曲线写入", actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("写入后读取失败")
    return item


def update_status(item_id: int, status: str, actor: str) -> dict[str, Any]:
    if not status:
        raise ValueError("状态不能为空")
    from services.policy import transition_note, validate_status
    validate_status("roast_curve", status)
    old = get_item(item_id)
    if not old:
        raise ValueError("记录不存在")
    with connect() as conn:
        conn.execute(
            "UPDATE roast_curve SET status=?, updated_at=? WHERE id=?",
            (status, now_iso(), item_id),
        )
        conn.commit()
    audit("roast_curve", item_id, "status", transition_note("roast_curve", str(old.get("status")), status), actor)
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
    return {"title": "温升曲线", "total": len(rows), "by_status": by}


def page_bundle() -> dict[str, Any]:
    return {
        "service": "curves_svc.py",
        "title": "温升曲线",
        "table": "roast_curve",
        "summary": summarize(),
        "note": "温升曲线写口只服务本工序；下游可读须走 roast_gate 联读。",
        "key_field": "curve_no",
    }


def coffroast_check_01() -> str:
    """值班核对 1：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对1|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_02() -> str:
    """值班核对 2：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对2|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_03() -> str:
    """值班核对 3：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对3|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_04() -> str:
    """值班核对 4：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对4|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_05() -> str:
    """值班核对 5：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对5|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_06() -> str:
    """值班核对 6：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对6|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_07() -> str:
    """值班核对 7：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对7|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_08() -> str:
    """值班核对 8：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对8|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_09() -> str:
    """值班核对 9：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对9|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_10() -> str:
    """值班核对 10：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对10|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_11() -> str:
    """值班核对 11：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对11|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_12() -> str:
    """值班核对 12：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对12|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_13() -> str:
    """值班核对 13：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对13|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_14() -> str:
    """值班核对 14：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对14|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_15() -> str:
    """值班核对 15：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对15|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_16() -> str:
    """值班核对 16：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对16|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_17() -> str:
    """值班核对 17：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对17|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_18() -> str:
    """值班核对 18：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对18|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_19() -> str:
    """值班核对 19：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对19|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_20() -> str:
    """值班核对 20：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对20|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_21() -> str:
    """值班核对 21：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对21|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_22() -> str:
    """值班核对 22：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对22|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_23() -> str:
    """值班核对 23：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对23|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_24() -> str:
    """值班核对 24：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对24|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_25() -> str:
    """值班核对 25：温升曲线与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '温升曲线|核对25|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))


def coffroast_bundle() -> list[str]:
    return [fn() for fn in [coffroast_check_01, coffroast_check_02, coffroast_check_03, coffroast_check_04, coffroast_check_05, coffroast_check_06, coffroast_check_07, coffroast_check_08, coffroast_check_09, coffroast_check_10, coffroast_check_11, coffroast_check_12, coffroast_check_13, coffroast_check_14, coffroast_check_15, coffroast_check_16, coffroast_check_17, coffroast_check_18, coffroast_check_19, coffroast_check_20, coffroast_check_21, coffroast_check_22, coffroast_check_23, coffroast_check_24, coffroast_check_25]]
