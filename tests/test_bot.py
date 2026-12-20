"""Offline checks for the command registry and Discord event wiring."""

import os
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from cogs.moderation import Moderation
from main import create_bot, load_extensions


class BotTests(IsolatedAsyncioTestCase):
    async def test_extensions(self):
        async with create_bot() as bot:
            with (
                patch.dict(os.environ, GCP_PROJECTID="test"),
                patch("google.cloud.translate_v3.TranslationServiceAsyncClient"),
            ):
                await load_extensions(bot)
            self.assertEqual(bot.command_prefix, "s!")
            expected = """
                afk assign av avatar cf character_index chr_idx ci dl dm download hello help
                memclear memlist memo memwrite mw pc pfp ping poll purge purgeall qt random
                rdl redditdownload remove reply req sandbox sb sbox secret stats testing
                uma_r ur user_reset whoisthatuma
            """
            self.assertEqual(set(bot.all_commands), set(expected.split()))
            self.assertEqual(
                {cmd.name for cmd in bot.tree.get_commands()},
                set("clear disconnect pause play queue resume skip translate".split()),
            )
            self.assertEqual(
                {name: len(items) for name, items in bot.extra_events.items()},
                {"on_member_join": 2, "on_member_remove": 1, "on_message": 2, "on_ready": 8},
            )

    async def test_purge_respects_cancellation_and_limit(self):
        for answer in ("no", "yes", TimeoutError()):
            bot = SimpleNamespace(
                wait_for=AsyncMock(
                    side_effect=[
                        answer if isinstance(answer, Exception) else SimpleNamespace(content=answer)
                    ]
                )
            )
            ctx = SimpleNamespace(channel=AsyncMock(), send=AsyncMock())
            cog = Moderation(bot)
            await cog.purgeall.callback(cog, ctx, 500)
            if answer == "yes":
                ctx.channel.purge.assert_awaited_once_with(limit=101)
            else:
                ctx.channel.purge.assert_not_awaited()
