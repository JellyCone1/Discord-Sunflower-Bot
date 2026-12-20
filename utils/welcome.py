"""Render a welcome card from a Discord avatar."""

import io
from pathlib import Path
from typing import Union

import discord
from PIL import Image, ImageDraw, ImageFont

BACKGROUND = Path("data/welcome/bg/bg.jpg")
FONT_NAME = Path("data/welcome/font/Mantinia Regular.otf")
FONT_WELCOME = Path("data/welcome/font/Mantinia Regular.otf")
WELCOME_TEXT = "WELCOME TO THE SERVER"

# Layout, as fractions of the background height (tuned to the reference card)
AVATAR_SIZE = 0.38  # avatar diameter
AVATAR_CY = 0.22  # avatar centre y
NAME_CY = 0.50  # username centre y
WELCOME_CY = 0.585  # welcome text centre y
NAME_FONT = 0.09
WELCOME_FONT = 0.065
MAX_TEXT_WIDTH = 0.80  # fraction of background width before the name wraps
LINE_SPACING = 1.15  # line height of wrapped name, as a multiple of the name font size
DARKEN = 0.45  # 0 = untouched background, 1 = black


async def create_welcome_image(user: Union[discord.User, discord.Member]) -> io.BytesIO:
    avatar_asset: discord.Asset = user.display_avatar

    avatar_bytes: bytes = await avatar_asset.with_format("png").with_size(1024).read()
    username = user.global_name if user.global_name else user.name

    return render_card(avatar_bytes, username)


def render_card(data: bytes, username: str) -> io.BytesIO:
    """Build the welcome card. avatar: PNG BytesIO. Returns a PNG BytesIO."""
    avatar = io.BytesIO(data)
    avatar.seek(0)
    fg = Image.open(avatar).convert("RGBA")
    bg = Image.open(BACKGROUND).convert("RGBA")
    w, h = bg.size

    # Darken the background
    bg = Image.alpha_composite(bg, Image.new("RGBA", bg.size, (0, 0, 0, int(255 * DARKEN))))

    # Circular avatar, centred horizontally near the top
    d = int(h * AVATAR_SIZE)
    fg = circle_crop(fg, d)
    bg.paste(fg, ((w - d) // 2, int(h * AVATAR_CY - d / 2)), fg)

    # Text (anchor "mm" = centred on the point, so no manual bbox maths)
    draw = ImageDraw.Draw(bg)
    name_font = load_font(FONT_NAME, int(h * NAME_FONT))
    welcome_font = load_font(FONT_WELCOME, int(h * WELCOME_FONT))

    lines = wrap_text(draw, username, name_font, w * MAX_TEXT_WIDTH)
    line_h = h * NAME_FONT * LINE_SPACING
    for i, line in enumerate(lines):
        draw.text(
            (w / 2, h * NAME_CY + i * line_h), line, fill="white", font=name_font, anchor="mm"
        )

    # The welcome line sits below however many lines the name needed
    welcome_y = h * WELCOME_CY + (len(lines) - 1) * line_h
    draw.text((w / 2, welcome_y), WELCOME_TEXT, fill="white", font=welcome_font, anchor="mm")

    out = io.BytesIO()
    bg.convert("RGB").save(out, "PNG")
    out.seek(0)
    return out


def load_font(path: Path, size: int):
    try:
        return ImageFont.truetype(str(path), size)
    except OSError:
        print(f"Could not load font at {path}. Using default font instead.")
        try:
            return ImageFont.load_default(size)  # Pillow >= 10.1
        except TypeError:
            return ImageFont.load_default()


def wrap_text(draw, text, font, max_width):
    """Wrap text to max_width: break at spaces where possible, otherwise mid-word."""
    lines, current = [], ""
    for word in text.split(" "):
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
            continue
        if current:
            lines.append(current)
            current = ""
        for ch in word:  # a single long word (e.g. snake_case names): split by character
            if not current or draw.textlength(current + ch, font=font) <= max_width:
                current += ch
            else:
                lines.append(current)
                current = ch
    if current:
        lines.append(current)
    return lines


def circle_crop(img, diameter):
    """Resize to a square and apply an anti-aliased circular alpha mask."""
    img = img.resize((diameter, diameter), Image.LANCZOS)
    ss = 4  # supersample the mask for smooth edges
    mask = Image.new("L", (diameter * ss, diameter * ss), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, diameter * ss - 1, diameter * ss - 1), fill=255)
    img.putalpha(mask.resize((diameter, diameter), Image.LANCZOS))
    return img
