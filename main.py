"""Start Sunflower and discover Discord extensions."""

import asyncio
import os
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv

from utils.logs import configure_logging

COGS = Path(__file__).parent / "cogs"


def create_bot() -> commands.Bot:
    intents = discord.Intents.default()
    intents.message_content = True
    intents.members = True
    intents.presences = True
    bot = commands.Bot(command_prefix="s!", intents=intents)

    @bot.event
    async def on_ready():
        await bot.tree.sync()
        print(f"We are ready to go in, {bot.user.name}")

    return bot


async def load_extensions(bot: commands.Bot) -> None:
    for path in sorted(COGS.glob("[!_]*.py")):
        await bot.load_extension(f"cogs.{path.stem}")


async def main() -> None:
    load_dotenv()
    configure_logging()
    async with create_bot() as bot:
        await load_extensions(bot)
        await bot.start(os.environ["DISCORD_TOKEN"])


if __name__ == "__main__":
    asyncio.run(main())
