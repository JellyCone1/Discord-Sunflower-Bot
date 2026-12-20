import io

import discord
from discord.ext import commands

from utils.welcome import create_welcome_image


class Welcome(commands.Cog):
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        WELCOME_CHANNEL_ID = (
            931591015092060230 if member.guild.id == 873991280600956998 else 1570069436029739021
        )
        RULES_CHANNEL_ID = 931587525267558400
        SELF_ROLE_CHANNEL_ID = 1062800095558500422
        GENERAL_CHANNEL_ID = 873991280600957001

        username = member.global_name if member.global_name else member.name
        member_count = member.guild.member_count

        filestream: io.BytesIO = await create_welcome_image(member)

        welcome_file = discord.File(fp=filestream, filename="welcome.png")

        channel = member.guild.get_channel(WELCOME_CHANNEL_ID)
        if isinstance(channel, discord.TextChannel):
            try:
                await channel.send(file=welcome_file)
                await channel.send(
                    f"""
🎉 Welcome to {member.guild.name}, {username}! 🎉

Hey {member.mention}, we're so happy to have you join our community! You're member #{member_count} in our growing server.

Here's how to get started:
📜 Check out the rules: Make sure to read <#{RULES_CHANNEL_ID}>.
🎭 Pick your roles: Head over to <#{SELF_ROLE_CHANNEL_ID}> to personalize your experience.
💬 Say hello: Introduce yourself in <#{GENERAL_CHANNEL_ID}> and let's get to know you!

We're glad you're here, let's make some great memories together! 🚀
"""
                )
            except discord.Forbidden:
                print("Missing permissions to send to the welcome channel.")


async def setup(bot):
    await bot.add_cog(Welcome())
