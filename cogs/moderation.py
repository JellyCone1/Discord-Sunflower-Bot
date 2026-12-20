import re

import discord
from discord.ext import commands

forbidden_words = r"\b(nigger.|nigger)\b"


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        print(f"{__name__} is online!")

    @staticmethod
    def is_unstarred(message):
        return not any(
            getattr(r.emoji, "name", r.emoji) in ("⭐", "star") for r in message.reactions
        )

    async def _purge(self, ctx, limit: int, check=None):
        if limit > 100:
            prompt = await ctx.channel.send(
                "Max Purge limit is 100 messages, are you sure you want to continue deleting 100 messages?"
            )
            try:
                confirmation = await self.bot.wait_for(
                    "message",
                    check=lambda m: m.author == ctx.author and m.channel == ctx.channel,
                    timeout=15.0,
                )
            except TimeoutError:
                confirmation = None
            await prompt.delete(delay=3)
            if not confirmation or confirmation.content.lower() not in (
                "yes",
                "y",
                "yeah",
                "sure",
                "a",
            ):
                await ctx.send("Purge cancelled.", delete_after=3)
                return
            limit = 100

        # Include the invoking message in the scan.
        options = {"check": check} if check else {}
        deleted = await ctx.channel.purge(limit=limit + 1, **options)
        msg = await ctx.channel.send(f"Deleted {len(deleted) - 1} message(s)")
        await msg.delete(delay=3)

    @commands.command()
    async def purge(self, ctx, limit: int):
        """Delete up to 100 messages, preserving starred messages."""
        await self._purge(ctx, limit, self.is_unstarred)

    @commands.command()
    async def purgeall(self, ctx, limit: int):
        """Delete up to 100 messages, including starred messages."""
        await self._purge(ctx, limit)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return

        if message.guild is None or message.guild.id == 873991280600956998:
            return

        if re.search(forbidden_words, message.content.lower()):
            await message.delete()
            await message.channel.send(f"{message.author.mention} Nuh-uh", delete_after=3)


async def setup(bot):
    await bot.add_cog(Moderation(bot))
