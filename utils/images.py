import io

import aiohttp
from PIL import Image


def count_nontransparent_pixels(img: Image.Image) -> int:
    """Count Non-Transparent Pixels in an RGBA image."""
    img = img.convert("RGBA")
    pixels = img.getdata()
    return sum(1 for p in pixels if p[3] > 0)


async def download_image(url: str) -> Image.Image | None:
    """
    Download image from a URL and return as PIL Image, or None on failure.\n
    Explore User Agents: https://explore.whatismybrowser.com/useragents/explore/software_name/discord-bot/
    """
    headers = {"User-Agent": "Mozilla/5.0 (compatible; DiscordBot/2.0; +https://discordapp.com)"}
    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get(url) as resp:
            if resp.status != 200:
                return None
            data = io.BytesIO(await resp.read())
            return Image.open(data)
