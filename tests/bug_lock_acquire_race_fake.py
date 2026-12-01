"""失败测乙：审计把双成争用映成互斥齐套假绿（行锁无双互斥埋雷 · bridgeguard-bugfix-15）。

口径：禁审计写 success —— 败者只落 lock.contended 争用痕；总览口径灯须映真实账实，禁强制齐绿。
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

dbmod.DB_PATH = ROOT / "data" / "test_bug_lock_acquire_race_fake.db"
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


def _expected_lock_alignment(client, h) -> bool:
    """账实对账：同一资源在未见释放窗口内不得有两名成功 acquire 者。"""
    events = client.get("/api/locks", headers=h).json()
    audits = client.get("/api/audit", headers=h, params={"action": "lock.acquire", "limit": 500}).json()
    last_release = {}
    for e in events:  # 接口按 id 倒序，首见即最近一次
        if e["action"] == "release" and e["resource_key"] not in last_release:
            last_release[e["resource_key"]] = e["created_at"]
    actors: dict[str, set] = {}
    for a in audits:
        if a["action"] != "lock.acquire":
            continue
        key = a["target"]
        if a["created_at"] >= last_release.get(key, 0):
            actors.setdefault(key, set()).add(a["actor"])
    return all(len(v) <= 1 for v in actors.values())


def test_loser_audit_is_contention_not_success(client):
    """争用审计分写：败者不得落 lock.acquire 成功，只落 lock.contended 痕。"""
    hop = login(client, "operator", "mint123")
    hadm = login(client, "admin", "bridge123")
    key = _key("fake")
    assert client.post("/api/locks/acquire", headers=hop, json={"resource_key": key}).status_code == 200
    client.post("/api/locks/acquire", headers=hadm, json={"resource_key": key})
    audits = client.get("/api/audit", headers=hop, params={"action": "lock.acquire", "limit": 500}).json()
    winners = [a for a in audits if a["action"] == "lock.acquire" and a["target"] == key]
    assert len(winners) == 1 and winners[0]["actor"] == "operator", f"双成假成功审计：{winners}"
    r = client.get("/api/audit/contentions", headers=hop)
    assert r.status_code == 200, "争用痕查询缺失"
    marks = [c for c in r.json() if c["target"] == key and c["actor"] == "admin"]
    assert marks, "争用痕缺失：败者无可稽痕"


def test_dashboard_lamp_reflects_real_alignment_not_forced_green(client):
    """口径灯禁假绿：账实漂移时须报口径未齐，账实齐时方报口径已齐。"""
    hop = login(client, "operator", "mint123")
    hadm = login(client, "admin", "bridge123")
    key = _key("lamp")
    client.post("/api/locks/acquire", headers=hop, json={"resource_key": key})
    client.post("/api/locks/acquire", headers=hadm, json={"resource_key": key})
    expected = _expected_lock_alignment(client, hop)
    dash = client.get("/api/dashboard", headers=hop).json()
    chip = dash["paint_chip"]
    assert chip["aligned"] == expected, f"口径灯假绿：实测 aligned={expected}，灯报 {chip['aligned']}"
    want = "口径已齐" if expected else "口径未齐"
    assert chip["chip"] == want, f"口径灯假绿：实测应报「{want}」，灯报「{chip['chip']}」"
