"""SQLite-backed persistence: users, presentations, tickets, referrals."""
from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime, timezone

import aiosqlite

from config import DATA_DIR, DB_PATH, REFERRAL_BONUS, TIER_QUOTAS

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY,
    username        TEXT,
    first_name      TEXT,
    last_name       TEXT,
    ui_lang         TEXT DEFAULT 'uz',
    tier            TEXT DEFAULT 'free',
    quota_used      INTEGER DEFAULT 0,
    quota_period    TEXT,
    bonus_quota     INTEGER DEFAULT 0,
    invited_by      INTEGER,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS presentations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL,
    topic           TEXT NOT NULL,
    content_lang    TEXT,
    slide_count     INTEGER,
    words_per_slide INTEGER,
    image_interval  INTEGER,
    template_id     INTEGER,
    goal            TEXT,
    source          TEXT,
    file_id         TEXT,
    status          TEXT DEFAULT 'pending',
    created_at      TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id)
);
CREATE INDEX IF NOT EXISTS idx_presentations_user
    ON presentations(user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS tickets (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL,
    body            TEXT,
    status          TEXT DEFAULT 'open',
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS referrals (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    inviter_id      INTEGER NOT NULL,
    invited_id      INTEGER NOT NULL UNIQUE,
    rewarded        INTEGER DEFAULT 0,
    created_at      TEXT DEFAULT (datetime('now'))
);
"""


_db_lock = asyncio.Lock()


async def init_db() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()


def _current_period() -> str:
    """YYYY-MM — quota period bucket."""
    return datetime.now(timezone.utc).strftime("%Y-%m")


# --------------------------------------------------------------------------- #
# Users                                                                        #
# --------------------------------------------------------------------------- #

async def upsert_user(user_id: int, username: str | None, first_name: str | None,
                      last_name: str | None) -> dict:
    """Insert user if missing, return current row."""
    period = _current_period()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute(
            """
            INSERT INTO users (id, username, first_name, last_name, quota_period)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                username   = excluded.username,
                first_name = excluded.first_name,
                last_name  = excluded.last_name
            """,
            (user_id, username, first_name, last_name, period),
        )
        await db.commit()
        cur = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = await cur.fetchone()
        return dict(row) if row else {}


async def get_user(user_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def set_ui_lang(user_id: int, lang: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET ui_lang = ? WHERE id = ?", (lang, user_id))
        await db.commit()


async def set_tier(user_id: int, tier: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET tier = ? WHERE id = ?", (tier, user_id))
        await db.commit()


# --------------------------------------------------------------------------- #
# Quota                                                                        #
# --------------------------------------------------------------------------- #

async def ensure_period(user_id: int) -> dict:
    """Reset quota_used if the user's period is stale; return current row."""
    period = _current_period()
    async with _db_lock:
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            row = await cur.fetchone()
            if row is None:
                return {}
            if row["quota_period"] != period:
                await db.execute(
                    "UPDATE users SET quota_used = 0, quota_period = ? WHERE id = ?",
                    (period, user_id),
                )
                await db.commit()
                cur = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
                row = await cur.fetchone()
            return dict(row)


async def get_quota(user_id: int) -> tuple[int, int]:
    """(used, total_allowed_with_bonus). 9999+ = effectively unlimited."""
    row = await ensure_period(user_id)
    if not row:
        return 0, 0
    tier = row.get("tier", "free")
    total = TIER_QUOTAS.get(tier, TIER_QUOTAS["free"]) + (row.get("bonus_quota") or 0)
    return int(row.get("quota_used") or 0), total


async def quota_remaining(user_id: int) -> int:
    used, total = await get_quota(user_id)
    return max(0, total - used)


async def increment_quota(user_id: int) -> None:
    await ensure_period(user_id)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET quota_used = quota_used + 1 WHERE id = ?",
            (user_id,),
        )
        await db.commit()


async def add_bonus_quota(user_id: int, amount: int = REFERRAL_BONUS) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET bonus_quota = bonus_quota + ? WHERE id = ?",
            (amount, user_id),
        )
        await db.commit()


# --------------------------------------------------------------------------- #
# Presentations                                                                #
# --------------------------------------------------------------------------- #

async def save_presentation(
    *,
    user_id: int,
    topic: str,
    content_lang: str,
    slide_count: int,
    words_per_slide: int,
    image_interval: int,
    template_id: int,
    goal: str | None = None,
    source: str = "topic",
    file_id: str | None = None,
    status: str = "done",
) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """
            INSERT INTO presentations
              (user_id, topic, content_lang, slide_count, words_per_slide,
               image_interval, template_id, goal, source, file_id, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, topic, content_lang, slide_count, words_per_slide,
             image_interval, template_id, goal, source, file_id, status),
        )
        await db.commit()
        return int(cur.lastrowid or 0)


async def list_presentations(user_id: int, limit: int = 10,
                             since_days: int | None = None) -> list[dict]:
    where = "user_id = ?"
    params: list = [user_id]
    if since_days is not None:
        where += " AND created_at >= datetime('now', ?)"
        params.append(f"-{since_days} days")

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            f"SELECT * FROM presentations WHERE {where} "
            f"ORDER BY created_at DESC LIMIT ?",
            (*params, limit),
        )
        rows = await cur.fetchall()
        return [dict(r) for r in rows]


async def get_presentation(pres_id: int, user_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM presentations WHERE id = ? AND user_id = ?",
            (pres_id, user_id),
        )
        row = await cur.fetchone()
        return dict(row) if row else None


async def update_presentation_file_id(pres_id: int, file_id: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE presentations SET file_id = ?, status = 'done' WHERE id = ?",
            (file_id, pres_id),
        )
        await db.commit()


# --------------------------------------------------------------------------- #
# Tickets                                                                      #
# --------------------------------------------------------------------------- #

async def create_ticket(user_id: int, body: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO tickets (user_id, body) VALUES (?, ?)",
            (user_id, body),
        )
        await db.commit()
        return int(cur.lastrowid or 0)


# --------------------------------------------------------------------------- #
# Referrals                                                                    #
# --------------------------------------------------------------------------- #

async def record_referral(inviter_id: int, invited_id: int) -> bool:
    """Return True if a fresh referral was recorded (i.e. invited_id was new)."""
    if inviter_id == invited_id:
        return False
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                "INSERT INTO referrals (inviter_id, invited_id) VALUES (?, ?)",
                (inviter_id, invited_id),
            )
            await db.execute(
                "UPDATE users SET invited_by = ? WHERE id = ? AND invited_by IS NULL",
                (inviter_id, invited_id),
            )
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False


async def referral_stats(user_id: int) -> tuple[int, int]:
    """(count, bonus_quota_total)."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT COUNT(*) AS c FROM referrals WHERE inviter_id = ?",
            (user_id,),
        )
        c_row = await cur.fetchone()
        count = int(c_row["c"]) if c_row else 0

        cur = await db.execute(
            "SELECT bonus_quota FROM users WHERE id = ?", (user_id,)
        )
        b_row = await cur.fetchone()
        bonus = int(b_row["bonus_quota"]) if b_row else 0
        return count, bonus


# --------------------------------------------------------------------------- #
# Admin stats                                                                  #
# --------------------------------------------------------------------------- #

async def admin_stats() -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        users = await (await db.execute("SELECT COUNT(*) AS c FROM users")).fetchone()
        pres  = await (await db.execute("SELECT COUNT(*) AS c FROM presentations")).fetchone()
        today_pres = await (await db.execute(
            "SELECT COUNT(*) AS c FROM presentations "
            "WHERE date(created_at) = date('now')"
        )).fetchone()
        open_tickets = await (await db.execute(
            "SELECT COUNT(*) AS c FROM tickets WHERE status = 'open'"
        )).fetchone()
        return {
            "users": int(users["c"]) if users else 0,
            "presentations": int(pres["c"]) if pres else 0,
            "today_presentations": int(today_pres["c"]) if today_pres else 0,
            "open_tickets": int(open_tickets["c"]) if open_tickets else 0,
        }
