# -*- coding: utf-8 -*-
"""红档甲 · CR-危地-09：温升曲线未闭，一爆标记写口必须拒写。

值守日志：一爆席在温升曲线章尚未闭环时就登记了爆裂时刻，导致曲线册与
一爆灯分裂。本档钉死“只收曲线已闭、未闭禁记一爆”的写口行为：
  1. 未闭曲线批次记一爆 -> ValueError 拒回，正式列不增；
  2. HTTP 写口 -> 400，拒因留在响应详情条；
  3. 曲线保持未闭态，不被记爆动作副作用改写；
  4. 已闭曲线批次（对照）允许记一爆，恰好一条。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

BATCH_OPEN = "BATC-CR09-OPEN"      # CR-危地-09：温升曲线未闭（待开）
BATCH_CLOSED = "BATC-CR09-CLOSED"  # 对照：温升曲线已闭（已完成）


@pytest.fixture()
def lab(tmp_path, monkeypatch):
    monkeypatch.setenv("COFFROAST_DATA", str(tmp_path))
    monkeypatch.setenv("LAB_FRONTEND", str(Path(__file__).resolve().parents[1] / "frontend"))
    import db
    db.DB_PATH = tmp_path / "coffroast.sqlite3"
    from seed import seed_data
    seed_data()
    from services import curves_svc, cracks_svc
    curves_svc.create_item(
        {"curve_no": "CURV-CR09-OPEN", "batch_no": BATCH_OPEN, "ramp_c": 196.0, "status": "待开"},
        "seeder",
    )
    curves_svc.create_item(
        {"curve_no": "CURV-CR09-CLOSED", "batch_no": BATCH_CLOSED, "ramp_c": 198.0, "status": "已完成"},
        "seeder",
    )
    return {"curves_svc": curves_svc, "cracks_svc": cracks_svc}


def _formal_count(cracks_svc, batch_no: str) -> int:
    return len([r for r in cracks_svc.formal_items() if r.get("batch_no") == batch_no])


def test_unclosed_curve_rejects_crack_at_service(lab):
    """未闭曲线偷记一爆：服务写口直接拒，正式列不增、曲线仍未闭。"""
    curves_svc, cracks_svc = lab["curves_svc"], lab["cracks_svc"]
    before = _formal_count(cracks_svc, BATCH_OPEN)

    with pytest.raises(ValueError) as ei:
        cracks_svc.create_item(
            {
                "crack_no": "CRAC-CR09-A1",
                "batch_no": BATCH_OPEN,
                "crack_c": 201.5,
                "status": "正式",
            },
            "marker-a",
        )
    reason = str(ei.value)
    assert "曲线" in reason and "未闭" in reason

    # 收口：一爆正式记次不增
    assert _formal_count(cracks_svc, BATCH_OPEN) == before
    # 曲线保持未闭
    open_curves = [c for c in curves_svc.list_items() if c["batch_no"] == BATCH_OPEN]
    assert open_curves and all(c["status"] != "已完成" for c in open_curves)


def test_unclosed_curve_rejects_crack_over_http(tmp_path, monkeypatch):
    """未闭曲线偷记一爆：HTTP 写口 400，拒因留在一爆详情条（error 文案）。"""
    monkeypatch.setenv("COFFROAST_DATA", str(tmp_path))
    monkeypatch.setenv("LAB_FRONTEND", str(Path(__file__).resolve().parents[1] / "frontend"))
    import db
    db.DB_PATH = tmp_path / "coffroast.sqlite3"
    from seed import seed_data
    seed_data()
    from services import curves_svc, cracks_svc
    curves_svc.create_item(
        {"curve_no": "CURV-CR09-OPEN", "batch_no": BATCH_OPEN, "ramp_c": 196.0, "status": "待开"},
        "seeder",
    )

    from main import create_app
    client = create_app().test_client()
    token = client.post("/api/login", json={"username": "dispatcher", "password": "coffroast"}).get_json()["token"]

    resp = client.post(
        "/api/cracks",
        json={"crack_no": "CRAC-CR09-A2", "batch_no": BATCH_OPEN, "crack_c": 201.5, "status": "正式"},
        headers={"X-Coffroast-Token": token},
    )
    assert resp.status_code == 400
    detail = resp.get_json()
    assert "error" in detail
    assert "曲线" in detail["error"] and "未闭" in detail["error"]
    assert _formal_count(cracks_svc, BATCH_OPEN) == 0


def test_unclosed_curve_kept_out_of_formal_list(lab):
    """未闭曲线即便混入影子记录，也必须从已记（正式）集合剔出。"""
    cracks_svc = lab["cracks_svc"]
    # 绕过门闩直接沉一条影子行，模拟历史旁路账册数据
    from db import connect, now_iso
    with connect() as conn:
        conn.execute(
            "INSERT INTO first_crack(crack_no, batch_no, crack_c, status, note, actor, created_at, updated_at)"
            " VALUES (?,?,?,?,?,?,?,?)",
            ("CRAC-CR09-SHADOW", BATCH_OPEN, 201.5, "正式", "影子旁册", "shadow", now_iso(), now_iso()),
        )
        conn.commit()

    formal = [r for r in cracks_svc.formal_items() if r.get("batch_no") == BATCH_OPEN]
    assert formal == []
    blocked = {r["batch_no"]: r for r in cracks_svc.blocked_items()}
    assert BATCH_OPEN in blocked
    assert blocked[BATCH_OPEN].get("gate_reason") and "未闭" in blocked[BATCH_OPEN]["gate_reason"]


def test_closed_curve_allows_single_crack(lab):
    """对照：已闭曲线批次允许记一爆，且只落一条正式记录。"""
    cracks_svc = lab["cracks_svc"]
    item = cracks_svc.create_item(
        {"crack_no": "CRAC-CR09-OK", "batch_no": BATCH_CLOSED, "crack_c": 202.0, "status": "正式"},
        "marker-a",
    )
    assert item["batch_no"] == BATCH_CLOSED
    assert _formal_count(cracks_svc, BATCH_CLOSED) == 1

    # 同批再记一次应拒，正式记次保持 1
    with pytest.raises(ValueError):
        cracks_svc.create_item(
            {"crack_no": "CRAC-CR09-OK2", "batch_no": BATCH_CLOSED, "crack_c": 203.0, "status": "正式"},
            "marker-b",
        )
    assert _formal_count(cracks_svc, BATCH_CLOSED) == 1
