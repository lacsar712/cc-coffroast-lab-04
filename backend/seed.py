# -*- coding: utf-8 -*-
from __future__ import annotations
from db import connect, ensure_db, now_iso
from auth import ensure_users


def seed_data() -> None:
    ensure_users()
    ensure_db()
    with connect() as conn:
        # 任取第一业务表判断是否已有种子
        first = 'green_bean'
        n = conn.execute(f"SELECT COUNT(*) AS c FROM {first}").fetchone()["c"]
        if n:
            return
        conn.execute("INSERT INTO green_bean(bean_lot, origin, kg, status, note, actor, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", ['BEAN-01', 'ORIG-01', 11.0, '草稿', 'seed-beans', 'seeder', now_iso(), now_iso()])
        conn.execute("INSERT INTO roast_batch(batch_no, bean_lot, charge_kg, status, note, actor, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", ['BATC-02', 'BEAN-02', 12.0, '试焙', 'seed-batches', 'seeder', now_iso(), now_iso()])
        conn.execute("INSERT INTO roast_curve(curve_no, batch_no, ramp_c, status, note, actor, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", ['CURV-03', 'BATC-03', 13.0, '待开', 'seed-curves', 'seeder', now_iso(), now_iso()])
        conn.execute("INSERT INTO first_crack(crack_no, batch_no, crack_c, status, note, actor, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", ['CRAC-04', 'BATC-04', 14.0, '未记', 'seed-cracks', 'seeder', now_iso(), now_iso()])
        conn.execute("INSERT INTO bean_cool(cool_no, batch_no, exit_c, status, note, actor, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", ['COOL-05', 'BATC-05', 15.0, '降温中', 'seed-cools', 'seeder', now_iso(), now_iso()])
        conn.execute("INSERT INTO cup_color(cup_no, batch_no, agtron, status, note, actor, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", ['CUP_-06', 'BATC-06', 16.0, '待测', 'seed-cups', 'seeder', now_iso(), now_iso()])
        conn.execute("INSERT INTO moisture_recheck(moist_no, batch_no, pct, status, note, actor, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", ['MOIS-07', 'BATC-07', 17.0, '未测', 'seed-moistures', 'seeder', now_iso(), now_iso()])
        conn.execute("INSERT INTO pack_seal(pack_no, batch_no, bag_code, status, note, actor, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", ['PACK-08', 'BATC-08', 'BAG_-08', '草稿', 'seed-packs', 'seeder', now_iso(), now_iso()])
        conn.commit()
