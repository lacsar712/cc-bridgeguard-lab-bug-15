"""争用失败测验：桥政双抢同一写闸（修链lock_acquire_race争用 · bridgeguard-bugfix-15）。

口径：并发双请求只许一路正式占；败者不得落意图，整笔拒写并回滚；争用痕可稽。
"""
from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("PYTHONPATH", str(ROOT / "backend"))

import db as dbmod

dbmod.DB_PATH = ROOT / "data" / "test_bug_lock_acquire_race_race.db"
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


def test_duel_bug_lock_acquire_race(client):
    """并发双请求挂同一资源：恰一路 200 正式占，恰一路 409 争用被拒。"""
    hop = login(client, "operator", "mint123")
    hadm = login(client, "admin", "bridge123")
    for rnd in range(3):
        key = _key(f"duel{rnd}")
        with ThreadPoolExecutor(max_workers=2) as ex:
            futs = [
                ex.submit(
                    client.post,
                    "/api/locks/acquire",
                    headers=h,
                    json={"resource_key": key, "reason": "桥政双抢"},
                )
                for h in (hop, hadm)
            ]
            codes = sorted(f.result().status_code for f in futs)
        assert codes == [200, 409], f"第{rnd}轮双抢未互斥：{codes}"
        # 正式占唯一
        active = client.get("/api/locks/active", headers=hop).json()
        holders = [a["holder"] for a in active if a["resource_key"] == key]
        assert len(holders) == 1, f"第{rnd}轮正式占漂移：{holders}"
        winner = holders[0]
        loser = "admin" if winner == "operator" else "operator"
        # 成功审计唯一且属胜者
        audits = client.get("/api/audit", headers=hop, params={"action": "lock.acquire", "limit": 500}).json()
        wins = [a for a in audits if a["action"] == "lock.acquire" and a["target"] == key]
        assert len(wins) == 1 and wins[0]["actor"] == winner, f"第{rnd}轮双成假成功审计：{wins}"
        # 败者争用痕可稽
        r = client.get("/api/audit/contentions", headers=hop)
        assert r.status_code == 200, "争用痕查询缺失"
        marks = [c for c in r.json() if c["target"] == key and c["actor"] == loser]
        assert marks, f"第{rnd}轮败者 {loser} 无争用痕"


def test_loser_cannot_land_intent(client):
    """停桥修包败者不得落意图：非持有者锁意图须整笔拒写并回滚。"""
    hop = login(client, "operator", "mint123")
    hadm = login(client, "admin", "bridge123")
    code = f"INT-RACE-{int(time.time() * 1000)}-{os.urandom(2).hex()}"
    r = client.post(
        "/api/xchain/lock-intents",
        headers=hop,
        json={
            "intent_code": code,
            "bridge_id": 1,
            "src_chain_id": 1,
            "asset_symbol": "WETH",
            "amount_wei": "1000",
            "depositor": "0xrace",
        },
    )
    assert r.status_code == 200, r.text
    intent_id = r.json()["id"]
    # 甲路正式占该意图写闸
    r = client.post(
        "/api/locks/acquire",
        headers=hop,
        json={"resource_key": f"intent:{intent_id}", "reason": "锁意图写闸"},
    )
    assert r.status_code == 200, r.text
    # 乙路（非持有者）抢锁同一意图 → 须整笔拒写
    r = client.post(f"/api/xchain/lock-intents/{intent_id}/lock", headers=hadm)
    assert r.status_code == 409, f"败者仍落意图：HTTP {r.status_code}"
    # 回滚验证：意图仍是草案，账实不漂
    g = client.get(f"/api/xchain/lock-intents/{intent_id}", headers=hop)
    assert g.json()["status"] == "draft", f"拒写未回滚：{g.json()['status']}"
    # 败者无 intent.lock 成功审计
    audits = client.get("/api/audit", headers=hadm, params={"action": "intent.lock", "limit": 500}).json()
    bad = [a for a in audits if a["actor"] == "admin" and a["target"] == code]
    assert not bad, f"败者落成功审计：{bad}"
    # 持有者本人可正式占锁，写闸不误伤
    r = client.post(f"/api/xchain/lock-intents/{intent_id}/lock", headers=hop)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "locked"
