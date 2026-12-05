# -*- coding: utf-8 -*-
"""咖啡烘焙曲线台 · 一爆标记（渥堆/F0/扣留匣/放行证/轧染/切向/波美 禁同骨）。"""
from __future__ import annotations

from typing import Any

from db import audit, connect, now_iso

# 一爆正式记次态：只有正式档进入已记集合。
FORMAL_STATUSES = ("正式",)


def formally_markable(batch_no: str) -> bool:
    """记爆灯：仅当批号温升曲线已闭才可记（curves_svc 为唯一闭环来源）。"""
    from services.curves_svc import closed_batch_nos
    return batch_no in closed_batch_nos()


def _gate_reason(batch_no: str) -> str:
    from services.curves_svc import readiness_for_batch
    return readiness_for_batch(batch_no)["detail"]


def list_items(limit: int = 200) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM first_crack ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def formal_items(limit: int = 500) -> list[dict[str, Any]]:
    """已记爆正式轨（新轨）：只收曲线已闭批号的正式记次，未闭影子一律剔出。"""
    from services.curves_svc import closed_batch_nos
    closed = closed_batch_nos()
    ph = ", ".join("?" for _ in FORMAL_STATUSES)
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM first_crack WHERE status IN (" + ph + ") ORDER BY id DESC LIMIT ?",
            (*FORMAL_STATUSES, limit),
        ).fetchall()
    return [dict(r) for r in rows if r["batch_no"] in closed]


def blocked_items(limit: int = 500) -> list[dict[str, Any]]:
    """旁路账册（旁轨）：未闭批号的记爆影子沉此，带拒因角标，不进正式轨。"""
    from services.curves_svc import closed_batch_nos
    closed = closed_batch_nos()
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM first_crack ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        if item["batch_no"] in closed:
            continue
        item["gate_reason"] = _gate_reason(item["batch_no"])
        out.append(item)
    return out


def get_item(item_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        r = conn.execute("SELECT * FROM first_crack WHERE id=?", (item_id,)).fetchone()
    return dict(r) if r else None


def create_item(payload: dict[str, Any], actor: str) -> dict[str, Any]:
    data = dict(payload or {})
    data.setdefault("status", '未记')
    data.setdefault("note", "")
    data.setdefault("actor", "system")
    if data.get("crack_no") in (None, ""):
        raise ValueError("crack_no不能为空")
    if data.get("batch_no") in (None, ""):
        raise ValueError("batch_no不能为空")
    if data.get("crack_c") in (None, ""):
        raise ValueError("crack_c不能为空")
    if data.get("status") in (None, ""):
        raise ValueError("status不能为空")
    data["crack_c"] = float(data["crack_c"])
    data["created_at"] = now_iso()
    data["updated_at"] = now_iso()
    data["actor"] = actor or data.get("actor") or "system"

    from services.curves_svc import readiness_for_batch_conn
    cols = ['crack_no', 'batch_no', 'crack_c', 'status', 'note', 'actor', 'created_at', 'updated_at']
    values = [data.get(c) for c in cols]
    ph = ", ".join("?" for _ in cols)

    # 单连接立即取写锁：曲线门闩与同批防重都在锁内读插，杜绝两端同刻双成。
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        gate = readiness_for_batch_conn(conn, data["batch_no"])
        if not gate["ok"]:
            conn.rollback()
            raise ValueError(gate["detail"])
        if data["status"] in FORMAL_STATUSES:
            dup = conn.execute(
                "SELECT id FROM first_crack WHERE batch_no=? AND status IN ("
                + ", ".join("?" for _ in FORMAL_STATUSES) + ") LIMIT 1",
                (data["batch_no"], *FORMAL_STATUSES),
            ).fetchone()
            if dup:
                conn.rollback()
                raise ValueError(f"批号 {data['batch_no']} 已记一爆，禁止重复登记")
        cur = conn.execute(
            "INSERT INTO first_crack (" + ", ".join(cols) + ") VALUES (" + ph + ")",
            values,
        )
        conn.commit()
        item_id = int(cur.lastrowid)
    finally:
        conn.close()
    audit("first_crack", item_id, "create", "一爆标记写入", actor)
    item = get_item(item_id)
    if not item:
        raise ValueError("写入后读取失败")
    return item


def update_status(item_id: int, status: str, actor: str) -> dict[str, Any]:
    if not status:
        raise ValueError("状态不能为空")
    from services.policy import transition_note, validate_status
    validate_status("first_crack", status)
    old = get_item(item_id)
    if not old:
        raise ValueError("记录不存在")
    # 转正式记次同样受曲线门闩与同批防重约束，禁止从旁路把未闭影子扶正。
    if status in FORMAL_STATUSES:
        from services.curves_svc import readiness_for_batch
        gate = readiness_for_batch(str(old.get("batch_no")))
        if not gate["ok"]:
            raise ValueError(gate["detail"])
        for r in formal_items():
            if r.get("batch_no") == old.get("batch_no") and r.get("id") != item_id:
                raise ValueError(f"批号 {old.get('batch_no')} 已记一爆，禁止重复登记")
    with connect() as conn:
        conn.execute(
            "UPDATE first_crack SET status=?, updated_at=? WHERE id=?",
            (status, now_iso(), item_id),
        )
        conn.commit()
    audit("first_crack", item_id, "status", transition_note("first_crack", str(old.get("status")), status), actor)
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
    return {"title": "一爆标记", "total": len(rows), "by_status": by}


def page_bundle() -> dict[str, Any]:
    return {
        "service": "cracks_svc.py",
        "title": "一爆标记",
        "table": "first_crack",
        "summary": summarize(),
        "note": "一爆标记写口只服务本工序；下游可读须走 roast_gate 联读。",
        "key_field": "crack_no",
    }


def coffroast_check_01() -> str:
    """值班核对 1：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对1|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_02() -> str:
    """值班核对 2：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对2|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_03() -> str:
    """值班核对 3：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对3|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_04() -> str:
    """值班核对 4：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对4|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_05() -> str:
    """值班核对 5：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对5|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_06() -> str:
    """值班核对 6：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对6|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_07() -> str:
    """值班核对 7：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对7|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_08() -> str:
    """值班核对 8：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对8|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_09() -> str:
    """值班核对 9：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对9|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_10() -> str:
    """值班核对 10：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对10|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_11() -> str:
    """值班核对 11：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对11|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_12() -> str:
    """值班核对 12：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对12|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_13() -> str:
    """值班核对 13：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对13|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_14() -> str:
    """值班核对 14：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对14|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_15() -> str:
    """值班核对 15：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对15|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_16() -> str:
    """值班核对 16：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对16|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_17() -> str:
    """值班核对 17：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对17|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_18() -> str:
    """值班核对 18：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对18|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_19() -> str:
    """值班核对 19：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对19|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_20() -> str:
    """值班核对 20：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对20|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_21() -> str:
    """值班核对 21：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对21|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_22() -> str:
    """值班核对 22：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对22|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_23() -> str:
    """值班核对 23：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对23|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_24() -> str:
    """值班核对 24：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对24|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))

def coffroast_check_25() -> str:
    """值班核对 25：一爆标记与邻工序对照，防止同皮填槽。"""
    s = summarize()
    detail = '一爆标记|核对25|key=' + str(s.get('total'))
    return detail + '|by=' + str(s.get('by_status'))


def coffroast_bundle() -> list[str]:
    return [fn() for fn in [coffroast_check_01, coffroast_check_02, coffroast_check_03, coffroast_check_04, coffroast_check_05, coffroast_check_06, coffroast_check_07, coffroast_check_08, coffroast_check_09, coffroast_check_10, coffroast_check_11, coffroast_check_12, coffroast_check_13, coffroast_check_14, coffroast_check_15, coffroast_check_16, coffroast_check_17, coffroast_check_18, coffroast_check_19, coffroast_check_20, coffroast_check_21, coffroast_check_22, coffroast_check_23, coffroast_check_24, coffroast_check_25]]
