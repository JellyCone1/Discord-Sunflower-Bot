import re

import discord
from discord.ext import commands


class SocialEmbeds(commands.Cog):
    FIX_TWEET_ID = 1164651057243238400

    def __init__(self, bot):
        self.command_prefix = bot.command_prefix

        # REGEX Patterns for Various Social media Platforms
        self.social_media_url_regex_list = [
            (
                "Instagram",
                r"(?P<base>https?://(?:www\.)?instagram\.com/)"
                r"(?:(?P<by>[a-zA-Z0-9_.]+)/)?"
                r"(?P<type>p|reel|tv)/"
                r"(?P<shortcode>[a-zA-Z0-9_-]+)/?",
                "https://www.oginstagram.com/",
                "OGInstagram",
            ),
            (
                "Reddit",
                r"(?P<base>https?://(?:www\.)?reddit\.com/)"
                r"(?P<by>r/[a-zA-Z0-9_]+)/.+",
                "https://www.vxreddit.com/",
                "vxreddit",
            ),
            (
                "Tweet",
                r"(?P<base>https?://(?:www\.)?x\.com/)"
                r"(?P<by>[a-zA-Z0-9_]+)/.+",
                "https://www.fxtwitter.com/",
                "FxTwitter",
            ),
            (
                "TikTok",
                r"(?P<base>https?://(?:www\.)?tiktok\.com/)"
                r"(?P<by>@[a-zA-Z0-9_]+)/.+",
                "https://a.tnktok.com/",
                "Tnktok",
            ),
            (
                "YouTube",
                r"(?P<base>https?://(?:www\.)?youtube\.com/)"
                r"post/[A-Za-z0-9_-]+/?(?:[?#][^\s<>)]*)?",
                "https://ytp.drks.f5.si/",
                "yt-post",
            ),
        ]

    def should_ignore(self, message: discord.Message):
        if not message.guild:
            return False  # If a guild, do not ignore

        if message.content.startswith(f"{self.command_prefix}force "):
            return False  # Ignore if it starts with the command prefix for the f command

        if message.content.startswith(self.command_prefix):
            return True  # Ignore if it starts with the command prefix

        target = message.guild.get_member(self.FIX_TWEET_ID)

        if target and target.status != discord.Status.offline:
            # If its not offline then check its perms
            perms = message.channel.permissions_for(target)
            if perms.view_channel and perms.send_messages:
                return True  # Ignore

        return False

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return

        if self.should_ignore(message):
            return

        reply = self.format_links(message.content)
        if not reply:
            return
        try:
            await message.edit(suppress=True)
        except discord.HTTPException as error:
            print(f"Could not suppress embed for {message.id}: {error}")
        await message.reply(reply, mention_author=False)

    def format_links(self, content: str) -> str | None:
        """Use the first matching platform in the configured priority order."""
        urls = []

        for social, url_regex, replacement, service in self.social_media_url_regex_list:
            match = re.search(url_regex, content)

            if not match:
                continue

            groups = match.groupdict()

            full_url = match.group()
            base = groups["base"]

            by = groups.get("by")

            embeddable_url = replacement + full_url[len(base) :]
            urls.append(f"[{social}](<{full_url}>)")

            if by:
                display_by = by if social == "Reddit" else f"@{by}"
                social_by = f"{base}{by}/"

                urls.append(f"[{display_by}](<{social_by}/>)")

            urls.append(f"[{service}]({embeddable_url})")
            return " • ".join(urls)

        return None


async def setup(bot):
    await bot.add_cog(SocialEmbeds(bot))
