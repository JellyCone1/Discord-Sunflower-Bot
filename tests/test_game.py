import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, patch

from cogs.umamusume import Umamusume
from uma import characters, players
from uma.scoring import score
from utils import database


class ScoringTests(TestCase):
    def test_penalties_scale_with_difficulty(self):
        for difficulty, expected in [(1, 75), (2, 112.5), (3, 112.5), (42, 150), (43, 187.5)]:
            self.assertEqual(score(difficulty, {"hints": 1, "miss": 1}), expected)

    def test_skip_overrides_penalties(self):
        self.assertEqual(score(42, {"skipped": 1, "miss": 2}), -40)


class CatalogTests(IsolatedAsyncioTestCase):
    async def test_all_difficulties(self):
        name, key = (await characters.character_index())[0]
        for difficulty in (1, 2, 3, 42, 43):
            english, _, reveal, question, identifier = await characters.get_character(
                difficulty, key
            )
            self.assertEqual((english, identifier), (name, key))
            self.assertEqual(reveal == question, difficulty == 1)
            self.assertEqual(reveal.split("/")[-1], question.split("/")[-1])
        self.assertLessEqual(len(await characters.get_hints(key)), 3)


class PlayerTests(IsolatedAsyncioTestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.path = Path(directory) / "test.db"
        self.enterContext(patch.object(players, "USER_DB", self.path))
        self.enterContext(patch.object(database, "USER_DB", self.path))
        with sqlite3.connect("file:data/user_data.db?mode=ro", uri=True) as source:
            (schema,) = source.execute(
                "SELECT sql FROM sqlite_master WHERE name='user_stats'"
            ).fetchone()
        source.close()
        with sqlite3.connect(self.path) as db:
            db.execute(schema)
        db.close()

    async def test_afk_schema_is_idempotent(self):
        await database.ensure_afk_table()
        await database.ensure_afk_table()
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM user_afk").fetchone(), (0,))
        db.close()

    async def test_round_and_sandbox(self):
        ctx = SimpleNamespace(author=SimpleNamespace(id=7, global_name="Player"), send=AsyncMock())
        bot = SimpleNamespace(command_prefix="s!", wait_for=AsyncMock())
        game = Umamusume(bot)
        answers = ["h", "h", "wrong", "TEST name", "testname"]
        bot.wait_for.side_effect = [SimpleNamespace(content=text) for text in answers]
        character = ("Test Name", "JP", "reveal", "question", 42)
        with (
            patch.object(characters, "get_character", return_value=character),
            patch.object(characters, "get_hints", return_value=[("Category", "A")]),
        ):
            await game.whoisthatuma.callback(game, ctx, 2)
            self.assertEqual(await players.get_stats(7), (112.5, 1, 1, 1, 1, 0, 0, 0, 0))
            await game.sandbox.callback(game, ctx)
            self.assertTrue(await players.sandbox_enabled(7))
            await game.whoisthatuma.callback(game, ctx, 2, "42")
            self.assertEqual((await players.get_stats(7))[1], 1)

        await players.reset(7, hard=False)
        self.assertEqual(await players.get_stats(7), (0,) * 9)
        self.assertTrue(await players.sandbox_enabled(7))
        await players.reset(7, hard=True)
        self.assertFalse(await players.sandbox_enabled(7))
