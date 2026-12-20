"""SQLite operations on player statistics and sandbox settings."""

from datetime import datetime, timezone

import aiosqlite

from utils.database import USER_DB


async def _execute(query, parameters):
    async with aiosqlite.connect(USER_DB) as db:
        await db.execute(query, parameters)
        await db.commit()


async def register(uid: int, username: str):
    query = """
        INSERT OR IGNORE INTO user_stats (user_id, user_name, recording_since)
        VALUES (?, ?, ?)
    """

    await _execute(query, (uid, username, datetime.now(timezone.utc).isoformat(" ")))


async def record_game(uid: int, result: dict):
    query = """
        UPDATE user_stats
        SET
            points = points + ?,
            games_played = games_played + 1,
            total_hits = total_hits + ?,
            total_misses = total_misses + ?,
            hints_used = hints_used + ?,
            total_reveals = total_reveals + ?,
            total_give_ups = total_give_ups + ?,
            total_timeouts = total_timeouts + ?,
            total_skips = total_skips + ?
        WHERE user_id = ?
    """

    payload = (
        result["points"],
        result["hits"],
        result["miss"],
        result["hints"],
        result["rvl"],
        result["gu"],
        result["to"],
        result["skipped"],
        uid,
    )

    await _execute(query, payload)


async def reset(uid: int, *, hard: bool):
    if hard:
        query = "DELETE FROM user_stats WHERE user_id = ?"
    else:
        query = """
            UPDATE user_stats
            SET
                points = 0,
                games_played = 0,
                total_hits = 0,
                total_misses = 0,
                hints_used = 0,
                total_reveals = 0,
                total_give_ups = 0,
                total_timeouts = 0,
                total_skips = 0
            WHERE user_id = ?
        """

    await _execute(query, (uid,))


async def get_stats(uid: int):
    query = """
        SELECT
            points,
            games_played,
            total_hits,
            total_misses,
            hints_used,
            total_reveals,
            total_give_ups,
            total_timeouts,
            total_skips
        FROM user_stats WHERE user_id=?
    """

    async with aiosqlite.connect(USER_DB) as db:
        async with db.execute(query, (uid,)) as cursor:
            return await cursor.fetchone() or (0,) * 9


async def sandbox_enabled(uid: int) -> bool:
    async with aiosqlite.connect(USER_DB) as db:
        async with db.execute(
            "SELECT sandbox_mode FROM user_stats WHERE user_id = ?", (uid,)
        ) as cursor:
            row = await cursor.fetchone()
            return bool(row and row[0])


async def set_sandbox(uid: int, enabled: bool):
    await _execute("UPDATE user_stats SET sandbox_mode = ? WHERE user_id = ?", (int(enabled), uid))
