# -*- coding: utf-8 -*-
"""红档丙 · CR-危地-09：两名标记员同刻给同一批记一爆，禁止双成。

争用失败测：双会话（两个 dispatcher 令牌）同刻对同一已闭曲线批次发起
一爆正式写口，必须恰好一成一拒，正式记次不增第二条；服务层直调同测。
"""
from __future__ import annotations

import threading
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

BATCH_CLOSED = "BATC-CR09-CONC"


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
        {"curve_no": "CURV-CR09-CONC", "batch_no": BATCH_CLOSED, "ramp_c": 198.0, "status": "已完成"},
        "seeder",
    )
    return {"curves_svc": curves_svc, "cracks_svc": cracks_svc}


def _formal_rows(cracks_svc, batch_no: str) -> list[dict]:
    return [r for r in cracks_svc.formal_items() if r.get("batch_no") == batch_no]


def test_service_level_concurrent_double_mark(lab):
    """服务层双线程同刻记一爆：恰好一成一拒，正式列只剩一条。"""
    cracks_svc = lab["cracks_svc"]
    barrier = threading.Barrier(2)
    outcomes: list[dict] = []
    out_lock = threading.Lock()

    def worker(marker: str, crack_no: str) -> None:
        barrier.wait()
        try:
            item = cracks_svc.create_item(
                {"crack_no": crack_no, "batch_no": BATCH_CLOSED, "crack_c": 202.0, "status": "正式"},
                marker,
            )
            with out_lock:
                outcomes.append({"marker": marker, "ok": True, "id": item["id"]})
        except ValueError as e:
            with out_lock:
                outcomes.append({"marker": marker, "ok": False, "reason": str(e)})

    t1 = threading.Thread(target=worker, args=("marker-a", "CRAC-CONC-1"))
    t2 = threading.Thread(target=worker, args=("marker-b", "CRAC-CONC-2"))
    t1.start(); t2.start()
    t1.join(timeout=10); t2.join(timeout=10)

    oks = [o for o in outcomes if o["ok"]]
    fails = [o for o in outcomes if not o["ok"]]
    assert len(outcomes) == 2
    assert len(oks) == 1, f"双成事故：{outcomes}"
    assert len(fails) == 1
    assert len(_formal_rows(cracks_svc, BATCH_CLOSED)) == 1


def test_http_dual_session_concurrent_double_mark(tmp_path, monkeypatch):
    """双会话 HTTP 同刻抢记：一个 200 一个 400，正式记次不增。"""
    monkeypatch.setenv("COFFROAST_DATA", str(tmp_path))
    monkeypatch.setenv("LAB_FRONTEND", str(Path(__file__).resolve().parents[1] / "frontend"))
    import db
    db.DB_PATH = tmp_path / "coffroast.sqlite3"
    from seed import seed_data
    seed_data()
    from services import curves_svc, cracks_svc
    curves_svc.create_item(
        {"curve_no": "CURV-CR09-CONC", "batch_no": BATCH_CLOSED, "ramp_c": 198.0, "status": "已完成"},
        "seeder",
    )

    from main import create_app
    app = create_app()
    client = app.test_client()
    token_a = client.post("/api/login", json={"username": "dispatcher", "password": "coffroast"}).get_json()["token"]
    token_b = client.post("/api/login", json={"username": "dispatcher", "password": "coffroast"}).get_json()["token"]
    barrier = threading.Barrier(2)
    results: list[dict] = []
    res_lock = threading.Lock()

    def worker(token: str, crack_no: str) -> None:
        barrier.wait()
        local = app.test_client()
        resp = local.post(
            "/api/cracks",
            json={"crack_no": crack_no, "batch_no": BATCH_CLOSED, "crack_c": 202.0, "status": "正式"},
            headers={"X-Coffroast-Token": token},
        )
        with res_lock:
            results.append({"status": resp.status_code, "body": resp.get_json()})

    t1 = threading.Thread(target=worker, args=(token_a, "CRAC-CONC-H1"))
    t2 = threading.Thread(target=worker, args=(token_b, "CRAC-CONC-H2"))
    t1.start(); t2.start()
    t1.join(timeout=15); t2.join(timeout=15)

    statuses = sorted(r["status"] for r in results)
    assert statuses == [200, 400], f"双会话抢记双成：{results}"
    assert len(_formal_rows(cracks_svc, BATCH_CLOSED)) == 1
