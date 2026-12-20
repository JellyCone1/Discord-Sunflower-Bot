"""Select character images, hints and index entries from the local catalog."""

import random
from urllib.parse import quote

import aiosqlite
from rapidfuzz import fuzz, process

DB_FILE = "data/character_endpoint.db"
CDN = "https://pub-0d1e39b3b866499183216ace337215cc.r2.dev"
OUTFITS = (
    "racewear_img_url",
    "uniform_img_url",
    "concept_art_img_url",
    "stage_uniform_url",
    "default_img_url",
)


async def get_character(difficulty: int, web_id=None):
    """Return both names, reveal image, question image and character ID."""
    if difficulty == 1:
        query = f"""
            SELECT name_en, name_jp, COALESCE({", ".join(OUTFITS)})
            FROM character_data WHERE web_id = ?
        """
    else:
        table = "character_blur_modif" if difficulty in (2, 42) else "character_silhouette_modif"
        columns = ", ".join(f"r.{col}, q.{col}" for col in OUTFITS)
        query = f"""
            SELECT c.name_en, c.name_jp, {columns}
            FROM character_data c
            JOIN character_reveal_modif r ON c.web_id = r.web_id
            JOIN {table} q ON c.web_id = q.web_id
            WHERE c.web_id = ?
        """

    async with aiosqlite.connect(DB_FILE) as db:
        if web_id is None:
            async with db.execute(
                "SELECT web_id FROM character_data ORDER BY RANDOM() LIMIT 1"
            ) as cursor:
                (web_id,) = await cursor.fetchone()
        async with db.execute(query, (web_id,)) as cursor:
            row = await cursor.fetchone()

    if not row:
        return None
    name_en, name_jp, *images = row
    if difficulty == 1:
        return name_en, name_jp, images[0], images[0], web_id

    # Keep the two versions of an outfit together even when some columns are NULL.
    pairs = [(r, q) for r, q in zip(images[::2], images[1::2]) if r and q]
    if not pairs:
        return None
    reveal, question = random.choice(pairs) if difficulty in (42, 43) else pairs[0]
    return name_en, name_jp, f"{CDN}/{quote(reveal)}", f"{CDN}/{quote(question)}", web_id


async def get_hints(web_id):
    labels = (
        "Name",
        "Category",
        "Birthday",
        "Slogan",
        "Ears Fact",
        "Strengths",
        "Weaknesses",
        "Voice",
    )
    query = """
        SELECT name_en, category, birthday, slogan_en, ears_fact, strengths, weaknesses, voice_url
        FROM character_data WHERE web_id = ?
    """
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute(query, (web_id,)) as cursor:
            row = await cursor.fetchone()
    hints = [(key, value) for key, value in zip(labels, row or ()) if value is not None]
    random.shuffle(hints)
    return hints[:3]


async def character_index(search_term=None):
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT name_en, web_id FROM character_data") as cursor:
            data = await cursor.fetchall()
    if not search_term:
        return data
    characters = dict(data)
    results = process.extract(search_term, characters.keys(), scorer=fuzz.WRatio, limit=10)
    return [(name, characters[name]) for name, score, _ in results if score >= 60]
