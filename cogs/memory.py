import os
from pathlib import Path

from discord.ext import commands


class Memory(commands.Cog):
    @staticmethod
    def _path(guild_id: int) -> Path:
        return Path("memory") / str(guild_id) / f"{guild_id}.txt"

    @commands.command(aliases=["mw", "memo"])
    async def memwrite(self, ctx, *, args):
        path = self._path(ctx.guild.id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as file:
            file.write(f"{args}\n")
        await ctx.send(f"Written to Memory: {args}")

    @commands.command()
    async def memlist(self, ctx):
        content = self._path(ctx.guild.id).read_text()
        await ctx.send(f"```{content}```")

    @commands.command()
    async def memclear(self, ctx: commands.Context):
        file_dir_name = str(ctx.guild.id)
        full_path = os.path.join("memory", file_dir_name)
        os.remove(full_path)


async def setup(bot):
    await bot.add_cog(Memory())
