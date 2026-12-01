"""失败测甲：行锁 acquire 未互斥 — 双路仍写正式占锁（行锁无双互斥埋雷 · bridgeguard-bugfix-15）。

口径：acquire 必互斥，禁双成；第二路整笔拒写，正式占只许一路。
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("PYTHONPATH", str(ROOT / "backend"))

import db as dbmod

dbmod.DB_PATH = ROOT / "data" / "test_bug_lock_acquire_race_red.db"
if dbmod.DB_PATH.exists():
    dbmod.DB_PATH.unlink()

from app import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    dbmod.init_db()
    with TestClient(app) as c:
        yield c


def login(client, user, password):
    r = client.post("/api/auth/login", json={"username": user, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _key(tag: str) -> str:
    return f"relayer:race-{tag}-{int(time.time() * 1000)}-{os.urandom(2).hex()}"


def test_second_path_acquire_rejected_no_double_formal_occupancy(client):
    """甲路正式占后，乙路 acquire 须 409 整笔拒写，不得双成。"""
    hop = login(client, "operator", "mint123")
    hadm = login(client, "admin", "bridge123")
    key = _key("red")
    r1 = client.post("/api/locks/acquire", headers=hop, json={"resource_key": key, "reason": "甲路正式占"})
    assert r1.status_code == 200, r1.text
    r2 = client.post("/api/locks/acquire", headers=hadm, json={"resource_key": key, "reason": "乙路抢占"})
    assert r2.status_code == 409, f"第二路 acquire 未互斥双成：HTTP {r2.status_code}"
    # 正式占只许一路：当前持有者唯一且为甲路
    active = client.get("/api/locks/active", headers=hop).json()
    holders = [a["holder"] for a in active if a["resource_key"] == key]
    assert holders == ["operator"], f"正式占漂移：{holders}"
    # 事件账：有效 acquire 仅甲路一笔，乙路不得落正式占事件
    events = client.get("/api/locks", headers=hop).json()
    acquires = [e for e in events if e["resource_key"] == key and e["action"] == "acquire"]
    assert len(acquires) == 1 and acquires[0]["holder"] == "operator", f"双成落账：{acquires}"


def test_same_holder_reentry_ok_other_path_still_rejected(client):
    """同一持有者可重入；换持有者仍须互斥拒写。"""
    hop = login(client, "operator", "mint123")
    key = _key("reentry")
    assert client.post("/api/locks/acquire", headers=hop, json={"resource_key": key}).status_code == 200
    assert client.post("/api/locks/acquire", headers=hop, json={"resource_key": key}).status_code == 200
    hadm = login(client, "admin", "bridge123")
    r = client.post("/api/locks/acquire", headers=hadm, json={"resource_key": key})
    assert r.status_code == 409, f"换持有者未互斥：HTTP {r.status_code}"


def test_release_then_loser_may_formally_occupy(client):
    """持有者释放后乙路方可正式占；未释放前一律 409。"""
    hop = login(client, "operator", "mint123")
    hadm = login(client, "admin", "bridge123")
    key = _key("release")
    assert client.post("/api/locks/acquire", headers=hop, json={"resource_key": key}).status_code == 200
    r = client.post("/api/locks/acquire", headers=hadm, json={"resource_key": key})
    assert r.status_code == 409, f"未释放即双成：HTTP {r.status_code}"
    assert client.post("/api/locks/release", headers=hop, json={"resource_key": key}).status_code == 200
    r = client.post("/api/locks/acquire", headers=hadm, json={"resource_key": key})
    assert r.status_code == 200, f"释放后乙路仍不得占：{r.text}"
    active = client.get("/api/locks/active", headers=hadm).json()
    holders = [a["holder"] for a in active if a["resource_key"] == key]
    assert holders == ["admin"], f"释放后正式占漂移：{holders}"
