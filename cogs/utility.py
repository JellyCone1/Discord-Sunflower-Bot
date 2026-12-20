import re
from random import choice, randint

import aiohttp
import discord
from discord.ext import commands

from utils.images import count_nontransparent_pixels, download_image


class Utility(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

        self.general_url_regex = re.compile(r"https?://[^\s)]+")

    @commands.Cog.listener()
    async def on_ready(self):
        print(f"{__name__} is online!")

    @commands.command()
    async def ping(self, ctx):
        """Check the bot's latency."""
        ping_embed = discord.Embed(
            title=":ping_pong: Pong!", description="Latency in ms", color=discord.Color.blue()
        )
        ping_embed.add_field(
            name=f"{self.bot.user.name}'s Latency (ms): ",
            value=f"{round(self.bot.latency * 1000)}ms.",
            inline=False,
        )
        ping_embed.set_footer(text=f"Requested by {ctx.author.name}.", icon_url=ctx.author.avatar)
        await ctx.send(embed=ping_embed)

    @commands.command(name="avatar", aliases=["av", "pfp"])
    async def avatar(self, ctx: commands.Context, *, user: discord.User = commands.Author):
        """Download a user's avatar. Usage: s!avatar [mention | ID | username]"""
        if ctx.guild:
            user = ctx.guild.get_member(user.id) or user
            if isinstance(user, discord.User):
                try:
                    user = await ctx.guild.fetch_member(user.id)
                except discord.HTTPException:
                    pass  # not in this server: use the global avatar

        asset = user.display_avatar.with_size(1024)
        ext = "gif" if asset.is_animated() else "png"
        asset = asset.with_format(ext)

        async with ctx.typing():
            try:
                file = await asset.to_file(filename=f"avatar_{user.id}.{ext}")
                await ctx.send(f"Avatar of **{user}**", file=file)
            except discord.HTTPException:
                # Download failed or file is too large to upload: send the link instead
                await ctx.send(f"Couldn't attach the file. Direct link: {asset.url}")

    @avatar.error
    async def avatar_error(self, ctx: commands.Context, error: commands.CommandError):
        if isinstance(error, commands.BadArgument):
            await ctx.send("User not found. Try a mention or user ID.")
        else:
            raise error  # -> Goes to on_command_handler if it exists else goes to default_error_handler (traceback to your terminal)

    @commands.command(name="req")
    async def fetch_api(self, ctx: commands.Context):
        url = "http://127.0.0.1:8000/welcome/MEGA"
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()

                    await ctx.send(f"Data Received! : {data}")
                else:
                    await ctx.send(f"Failed to retreive data from {url}")

    @commands.command()
    async def cf(self, ctx):
        """Usage:\ns!cf"""
        await ctx.send(choice(["Heads", "Tails"]))

    @commands.command()
    async def random(self, ctx, lower: int, upper: int):
        """Usage:\ns!random (Lower Bound) (Upper Bound)"""
        if lower > upper:
            await ctx.send("⚠️ Lower bound must be <= Upper bound")
            return
        random_number = randint(lower, upper)
        await ctx.send(f"🎲 Random Number from **{lower}** to **{upper}**: `{random_number}`")

    @random.error
    async def random_error(self, ctx, error):
        if isinstance(error, commands.BadArgument):
            await ctx.send("❌Both Bounds must be Integers.")
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send("❌ You need to provide Both **Upper** and **Lower** Bounds")
        else:
            await ctx.send("❌ Something Went Wrong...")

    @commands.command()
    async def pc(self, ctx, *, arg: str = None):
        """Usage:\n
        s!pc (with image attachment)\n
        s!pc (image-url)
        """
        image = None

        # Case 1: User attached an image
        if ctx.message.attachments:
            attachment = ctx.message.attachments[0]
            image = await download_image(attachment.url)

        # Case 2: Match Markdown-wrapped Link
        elif arg:
            urls = self.general_url_regex.findall(arg)
            if urls:
                url = urls[0]
                image = await download_image(url)

        else:
            await ctx.send("⚠️ Please attach an image or provide an image URL.")
            return

        # If image failed to load
        if not image:
            await ctx.send("❌ Failed to load the image.")
            return

        # Count pixels
        count = count_nontransparent_pixels(image)

        # Send result
        await ctx.reply(f"Pixel Count (non-transparent): `{count}`")

    @commands.command()
    async def hello(self, ctx):
        await ctx.send(f"Hello {ctx.author.mention}")

    @commands.command()
    async def dm(self, ctx, *, msg):
        await ctx.author.send(f"You said {msg}")

    @commands.command()
    async def reply(self, ctx):
        await ctx.reply("This is a reply to your message!")

    @commands.command()
    async def poll(self, ctx, *, question):
        embed = discord.Embed(title="New Poll", description=question)
        poll_message = await ctx.send(embed=embed)
        await poll_message.add_reaction("👍")
        await poll_message.add_reaction("👎")


async def setup(bot):
    await bot.add_cog(Utility(bot))
