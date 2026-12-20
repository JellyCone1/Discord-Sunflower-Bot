from discord.ext import commands

from utils.database import ensure_afk_table


class Afk(commands.Cog):
    @commands.Cog.listener()
    async def on_ready(self):
        print(f"{__name__} is online!")

    @commands.command()
    async def afk(self, ctx: commands.Context, afk_status: str) -> None:
        """Acknowledge an AFK status. Persistence is not implemented yet."""

        await ensure_afk_table()

        await ctx.reply(f"**Your AFK Status has been set to:** {afk_status}")


async def setup(bot):
    await bot.add_cog(Afk())
