"""Prefix commands for video downloads."""

from pathlib import Path

import discord
import yt_dlp
from discord.ext import commands

MAX_BYTES = 8 * 1024 * 1024


def video_options(height: int) -> dict:
    return {
        "outtmpl": "downloads/%(title)s [%(id)s].%(ext)s",
        "format": (
            f"bestvideo[height<={height}][ext=webm]+bestaudio[ext=webm]/"
            f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/best[height<={height}]"
        ),
        "format_sort": ["ext:webm:mp4:mkv", "codec:vp9:opus"],
        "noplaylist": True,
        "cookiefile": "cookies.txt",
        "verbose": True,
    }


class Downloads(commands.Cog):
    @commands.command(aliases=["dl"])
    async def download(self, ctx, url: str):
        for height in (1080, 720, 480, 360, 144):
            with yt_dlp.YoutubeDL(video_options(height)) as ydl:
                info = ydl.extract_info(url, download=False)
                size = info.get("filesize") or info.get("filesize_approx")
                if size is None or size > MAX_BYTES:
                    continue
                file_path = Path(ydl.prepare_filename(info))
                try:
                    ydl.download([url])
                    await ctx.reply(file=discord.File(file_path))
                except Exception as error:
                    await ctx.send(f"Error extracting info: {error}")
                finally:
                    file_path.unlink(missing_ok=True)
                return
        if size is None:
            await ctx.send("Could not determine the file size.")
        else:
            await ctx.send(
                f"Sorry, the file size exceeds 8MB even at the lowest resolution (144p). Approx File Size: {size / (1024 * 1024):.2f} MB."
            )

    @commands.command(aliases=["rdl"])
    async def redditdownload(self, ctx, url):
        try:
            with yt_dlp.YoutubeDL(video_options(720)) as ydl:
                ydl.download([url])
        except Exception as error:
            await ctx.send(f"Error extracting info: {error}")


async def setup(bot):
    await bot.add_cog(Downloads())
