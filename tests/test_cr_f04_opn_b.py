# -*- coding: utf-8 -*-
"""红档乙 · CR-危地-09：一爆齐套灯不得把未闭曲线涂成可记绿。

假绿分属三处，本档同时钉：
  - curves_svc 巡检灯（batch_curve_state / readiness_for_batch）；
  - roast_gate 联读旁证（snapshot 的 readiness.checks 对 curves/cracks）；
  - cracks_svc 记爆册的可记判定（formally_markable）。
未闭曲线批次：curves 灯必须阻断、cracks 灯必须阻断，绝不可报“可继续/可记”。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

BATCH_OPEN = "BATC-CR09-OPEN"
BATCH_CLOSED = "BATC-CR09-CLOSED"


@pytest.fixture()
def lab(tmp_path, monkeypatch):
    monkeypatch.setenv("COFFROAST_DATA", str(tmp_path))
    monkeypatch.setenv("LAB_FRONTEND", str(Path(__file__).resolve().parents[1] / "frontend"))
    import db
    db.DB_PATH = tmp_path / "coffroast.sqlite3"
    from seed import seed_data
    seed_data()
    from services import curves_svc, cracks_svc, roast_gate
    curves_svc.create_item(
        {"curve_no": "CURV-CR09-OPEN", "batch_no": BATCH_OPEN, "ramp_c": 196.0, "status": "待开"},
        "seeder",
    )
    curves_svc.create_item(
        {"curve_no": "CURV-CR09-CLOSED", "batch_no": BATCH_CLOSED, "ramp_c": 198.0, "status": "已完成"},
        "seeder",
    )
    return {"curves_svc": curves_svc, "cracks_svc": cracks_svc, "roast_gate": roast_gate}


def test_curves_svc_light_red_for_unclosed(lab):
    """curves_svc 巡检灯：未闭批次必须显形为未闭，不得报可记绿。"""
    curves_svc = lab["curves_svc"]
    state_open = curves_svc.batch_curve_state(BATCH_OPEN)
    assert state_open["exists"] is True
    assert state_open["closed"] is False
    assert state_open["status"] == "待开"

    ready_open = curves_svc.readiness_for_batch(BATCH_OPEN)
    assert ready_open["ok"] is False
    assert "未闭" in ready_open["detail"]

    state_closed = curves_svc.batch_curve_state(BATCH_CLOSED)
    assert state_closed["closed"] is True
    ready_closed = curves_svc.readiness_for_batch(BATCH_CLOSED)
    assert ready_closed["ok"] is True


def test_cracks_svc_markable_follows_curve_closure(lab):
    """cracks_svc 记爆册：未闭曲线不可记，已闭曲线才可记。"""
    cracks_svc = lab["cracks_svc"]
    assert cracks_svc.formally_markable(BATCH_OPEN) is False
    assert cracks_svc.formally_markable(BATCH_CLOSED) is True


def test_gate_snapshot_no_false_green(lab):
    """roast_gate 联读旁证：未闭批次的 curves/cracks 灯都不得为绿。"""
    roast_gate = lab["roast_gate"]
    snap = roast_gate.snapshot(BATCH_OPEN)
    checks = {c["title"]: c for c in snap["readiness"]["checks"]}

    assert checks["curves"]["ok"] is False
    assert "未闭" in checks["curves"]["detail"]
    assert checks["cracks"]["ok"] is False
    assert checks["cracks"]["detail"]

    # 已闭对照批次：曲线灯转绿；尚未记一爆时一爆灯仍红，但拒因不再是曲线未闭
    snap_ok = roast_gate.snapshot(BATCH_CLOSED)
    checks_ok = {c["title"]: c for c in snap_ok["readiness"]["checks"]}
    assert checks_ok["curves"]["ok"] is True
    assert checks_ok["cracks"]["ok"] is False


def test_gate_snapshot_green_only_after_curve_closed_and_crack_marked(lab):
    """已闭且已正式记一爆后，cracks 齐套灯才允许转绿。"""
    cracks_svc, roast_gate = lab["cracks_svc"], lab["roast_gate"]
    cracks_svc.create_item(
        {"crack_no": "CRAC-CR09-OK", "batch_no": BATCH_CLOSED, "crack_c": 202.0, "status": "正式"},
        "marker-a",
    )
    snap = roast_gate.snapshot(BATCH_CLOSED)
    checks = {c["title"]: c for c in snap["readiness"]["checks"]}
    assert checks["curves"]["ok"] is True
    assert checks["cracks"]["ok"] is True


def test_triage_lists_unclosed_curve_blocker(lab):
    """阻断队列：未闭曲线必须进入 triage，值守页能看到红档。"""
    roast_gate = lab["roast_gate"]
    tri = roast_gate.triage()
    refs = {i["ref"] for i in tri["items"]}
    assert BATCH_OPEN in refs
