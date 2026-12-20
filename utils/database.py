"""Shared storage location and AFK schema setup."""

from pathlib import Path

import aiosqlite

USER_DB = Path("../bot_user_db/user_data.db")
AFK_SCHEMA = Path("db_schemas/user_afk.sql")


async def ensure_afk_table() -> None:
    async with aiosqlite.connect(USER_DB) as db:
        await db.executescript(AFK_SCHEMA.read_text(encoding="utf-8"))
