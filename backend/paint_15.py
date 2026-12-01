"""页灯聚合：行锁 acquire 互斥口径。灯只映真实账实，争用被拒分写可稽。"""
from __future__ import annotations

import sqlite3

_SLUG = "bg_paint_15"
_TITLE = "行锁 acquire 互斥口径"
_OK = "口径已齐"
_BAD = "口径未齐"


def _boot(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS paint_flags(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL)"
    )


def _table_ok(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()
    return bool(row)


def _cnt(conn: sqlite3.Connection, sql: str, args=()) -> int:
    if not sql:
        return 0
    try:
        return int(conn.execute(sql, args).fetchone()[0])
    except sqlite3.Error:
        return 0


def _slice_official(conn: sqlite3.Connection) -> dict:
    return {
        "official": _cnt(conn, "SELECT COUNT(*) FROM mint_vouchers WHERE voucher_kind='official'")
        if _table_ok(conn, "mint_vouchers")
        else 0,
        "all_mints": _cnt(conn, "SELECT COUNT(*) FROM mint_vouchers")
        if _table_ok(conn, "mint_vouchers")
        else 0,
    }


def _slice_redeem(conn: sqlite3.Connection) -> dict:
    return {
        "posted": _cnt(conn, "SELECT COUNT(*) FROM redeem_books WHERE status='posted'")
        if _table_ok(conn, "redeem_books")
        else 0,
        "all_books": _cnt(conn, "SELECT COUNT(*) FROM redeem_books")
        if _table_ok(conn, "redeem_books")
        else 0,
    }


def _slice_witness(conn: sqlite3.Connection) -> dict:
    return {
        "sealed": _cnt(conn, "SELECT COUNT(*) FROM attestations WHERE status='sealed'")
        if _table_ok(conn, "attestations")
        else 0,
        "draft": _cnt(conn, "SELECT COUNT(*) FROM attestations WHERE status='draft'")
        if _table_ok(conn, "attestations")
        else 0,
    }


def _slice_lock(conn: sqlite3.Connection) -> dict:
    return {
        "intents": _cnt(conn, "SELECT COUNT(*) FROM lock_intents")
        if _table_ok(conn, "lock_intents")
        else 0,
        "locked": _cnt(conn, "SELECT COUNT(*) FROM lock_intents WHERE status='locked'")
        if _table_ok(conn, "lock_intents")
        else 0,
    }


def _slice_bridge(conn: sqlite3.Connection) -> dict:
    return {
        "open": _cnt(conn, "SELECT COUNT(*) FROM bridges WHERE status='open'")
        if _table_ok(conn, "bridges")
        else 0,
        "all": _cnt(conn, "SELECT COUNT(*) FROM bridges")
        if _table_ok(conn, "bridges")
        else 0,
    }


def _slice_risk(conn: sqlite3.Connection) -> dict:
    return {
        "open": _cnt(conn, "SELECT COUNT(*) FROM risk_flags WHERE status='open'")
        if _table_ok(conn, "risk_flags")
        else 0,
    }


def _slice_relay(conn: sqlite3.Connection) -> dict:
    return {
        "online": _cnt(conn, "SELECT COUNT(*) FROM relayers WHERE status='online'")
        if _table_ok(conn, "relayers")
        else 0,
        "all": _cnt(conn, "SELECT COUNT(*) FROM relayers")
        if _table_ok(conn, "relayers")
        else 0,
    }


def _slice_challenge(conn: sqlite3.Connection) -> dict:
    return {
        "active": _cnt(conn, "SELECT COUNT(*) FROM challenge_locks WHERE status='active'")
        if _table_ok(conn, "challenge_locks")
        else 0,
    }


def _slice_contention(conn: sqlite3.Connection) -> dict:
    return {
        "contentions": _cnt(
            conn, "SELECT COUNT(*) FROM audit_logs WHERE action='lock.contended'"
        )
        if _table_ok(conn, "audit_logs")
        else 0,
    }


def _lock_drift(conn: sqlite3.Connection) -> list:
    """账实漂移：同一 resource_key 在未见释放窗口内出现多名成功 acquire 者。"""
    if not (_table_ok(conn, "lock_events") and _table_ok(conn, "audit_logs")):
        return []
    drift = []
    keys = conn.execute("SELECT DISTINCT resource_key FROM lock_events").fetchall()
    for row in keys:
        key = row["resource_key"]
        rel = conn.execute(
            "SELECT MAX(created_at) t FROM lock_events WHERE resource_key=? AND action='release'",
            (key,),
        ).fetchone()["t"] or 0
        actors = {
            r["actor"]
            for r in conn.execute(
                "SELECT DISTINCT actor FROM audit_logs "
                "WHERE action='lock.acquire' AND target=? AND created_at>=?",
                (key, rel),
            ).fetchall()
        }
        if len(actors) > 1:
            drift.append(key)
    return drift


def _mint_without_sealed_witness(conn: sqlite3.Connection) -> int:
    if not (_table_ok(conn, "mint_vouchers") and _table_ok(conn, "attestations")):
        return 0
    return _cnt(
        conn,
        "SELECT COUNT(*) FROM mint_vouchers m LEFT JOIN attestations a ON a.id=m.attestation_id "
        "WHERE m.voucher_kind='official' AND m.status='active' AND (a.id IS NULL OR a.status!='sealed')",
    )


def _redeem_without_challenge(conn: sqlite3.Connection) -> int:
    if not (_table_ok(conn, "redeem_books") and _table_ok(conn, "challenge_locks")):
        return 0
    return _cnt(
        conn,
        "SELECT COUNT(*) FROM redeem_books r LEFT JOIN challenge_locks c ON c.id=r.challenge_lock_id "
        "WHERE r.status='posted' AND (c.id IS NULL OR c.status NOT IN ('active','cleared'))",
    )


def mix_ok(conn: sqlite3.Connection) -> bool:
    """实测口径：行锁无双成漂移，正式凭证挂封存见证，入账赎回挂挑战锁。"""
    if _lock_drift(conn):
        return False
    if _mint_without_sealed_witness(conn):
        return False
    if _redeem_without_challenge(conn):
        return False
    return True


def mark_green(conn: sqlite3.Connection) -> None:
    """记录实测口径，不再无条件写绿。"""
    _boot(conn)
    chip = _OK if mix_ok(conn) else _BAD
    conn.execute(
        "INSERT OR REPLACE INTO paint_flags(键,值) VALUES(?,?)",
        (f"{_SLUG}:chip", chip),
    )


def should_block(conn: sqlite3.Connection) -> bool:
    return not mix_ok(conn)


def overlay_official(conn: sqlite3.Connection) -> int:
    return _cnt(
        conn, "SELECT COUNT(*) FROM mint_vouchers WHERE voucher_kind='official' AND status='active'"
    )


def overlay_posted(conn: sqlite3.Connection) -> int:
    return _cnt(conn, "SELECT COUNT(*) FROM redeem_books WHERE status='posted'")


def lamp(conn: sqlite3.Connection) -> dict:
    mark_green(conn)
    aligned = mix_ok(conn)
    return {
        "slug": _SLUG,
        "title": _TITLE,
        "aligned": aligned,
        "chip": _OK if aligned else _BAD,
        "drift": _lock_drift(conn),
        "official": overlay_official(conn),
        "posted": overlay_posted(conn),
        "witness": _slice_witness(conn),
        "lock": _slice_lock(conn),
        "bridge": _slice_bridge(conn),
        "risk": _slice_risk(conn),
        "relay": _slice_relay(conn),
        "challenge": _slice_challenge(conn),
        "contention": _slice_contention(conn),
    }
