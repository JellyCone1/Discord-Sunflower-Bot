import asyncio
import os
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import discord
from discord.ext import commands

from uma import characters, players
from uma.scoring import MULTIPLIERS, normalize_text, score
from uma.views import CharacterIndexView, CharacterView
from utils.audio import encode_voice


async def send_hint(ctx, hint_type, hint):
    if hint_type == "Name":
        hint = hint[0]
    embed = discord.Embed(title=f"Hint Type: {hint_type}", description=hint, color=0x0000FF)
    if hint_type != "Voice":
        await ctx.send(embed=embed)
        return

    upload = await ctx.send("Uploading Voice...")
    try:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "voice.ogg"
            await asyncio.to_thread(encode_voice, f"{characters.CDN}/{hint}", output)
            embed.description = "Listen"
            await ctx.send(embed=embed, file=discord.File(output))
    finally:
        await upload.delete()


class Umamusume(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.sandbox_cd = {}

    @commands.Cog.listener()
    async def on_ready(self):
        print(f"{__name__} is online!")

    def check_message_ownership(self, ctx):
        def check(m):
            return m.author == ctx.author and m.channel == ctx.channel

        return check

    @commands.command()
    async def uma_r(self, ctx, web_id=None):

        view = CharacterView(web_id)
        await ctx.send(embed=await view.get_embed(), view=view)

    @commands.command()
    async def whoisthatuma(self, ctx, difficulty: int, web_id=None):
        tries = 3
        assist = 0

        if difficulty not in MULTIPLIERS:
            await ctx.send("Choose difficulty 1, 2, 3, 42 or 43.")
            return

        uid = ctx.author.id
        sandbox_state = await players.sandbox_enabled(uid)
        if web_id is not None and not sandbox_state and uid != int(os.getenv("ADMIN_UID", 0)):
            await ctx.send(
                "❌ You are not authorized to use this command outside of **Sandbox Mode**!"
            )
            return

        character = await characters.get_character(difficulty, web_id)
        if not character:
            await ctx.send("Character not found.")
            return
        name_en, name_jp, reveal_url, outfit_url, key = character
        await players.register(uid, ctx.author.global_name or ctx.author.name)
        correct_answer = normalize_text(name_en)
        hints = None
        result = dict.fromkeys(("points", "hints", "hits", "miss", "rvl", "gu", "to", "skipped"), 0)
        embed = discord.Embed(
            title="WHO IS THAT CHARACTER?" if not sandbox_state else "WHO IS THAT CHARACTER? ⏳",
            description="Answer it to get 1 point of appreciation from Tazuna\nYou have 3 Tries to hit!\nType 'giveup' or 'gu' to give up",
            color=0xFFFF00,
        )
        embed.set_image(url=outfit_url)
        await ctx.send(embed=embed)

        while tries > 0:
            try:
                answer = await self.bot.wait_for(
                    "message", check=self.check_message_ownership(ctx), timeout=30.0
                )
            except asyncio.TimeoutError:
                await ctx.send(
                    f"**Tazuna**: Times UP!\nThe Umamusume in Question is:\nEnglish Name: **{name_en}**\nJapanese Name: {name_jp}"
                )

                result["to"] = 1
                break

            user_guess = normalize_text(answer.content)
            if user_guess in ("gu", "giveup"):
                result["gu"] = 1
                break
            if user_guess in ("rvl", "reveal") and difficulty > 1:
                result["rvl"] = 1
                break
            if user_guess in ("h", "hint", "ht"):
                if difficulty == 1:
                    await ctx.send("Hints are only available at difficulty 2 and above")
                    continue
                if hints is None:
                    hints = await characters.get_hints(key)
                if not hints:
                    await ctx.send(
                        "Unfortunately, there are no available hints for this character :("
                    )
                elif assist >= len(hints):
                    await ctx.send("You have used all of your available hints")
                else:
                    if len(hints) < 3:
                        await ctx.send(
                            f"Less than 3 hints available for this character, Available hints: {len(hints)}"
                        )
                    await send_hint(ctx, *hints[assist])
                    assist += 1
                    result["hints"] = assist
                continue

            if user_guess.startswith(self.bot.command_prefix):
                result["skipped"] = 1
                break
            if user_guess == correct_answer:
                await ctx.send(
                    f"Correct! :white_check_mark: Approved by Tazuna\nTotal hints used: {assist}"
                )
                result["hits"] = 1
                break
            tries -= 1
            result["miss"] += 1
            await ctx.send(f"Remaining Tries: {tries}")

        hint_summary = f"\nTotal hints used: {assist}" if difficulty > 1 else ""
        if tries <= 0:
            await ctx.send(
                f"**Tazuna**: Unfortunately, all of your guesses were wrong, You need some personal tutoring!\nThe Umamusume in Question is:\nEnglish Name: **{name_en}**\nJapanese Name: {name_jp}{hint_summary}"
            )

        elif result["skipped"]:
            await ctx.send("Skipped :fast_forward:")
        elif result["rvl"]:
            embed = discord.Embed(title=name_en, description=name_jp, color=0x00FF00)
            embed.set_image(url=reveal_url)
            await ctx.send(embed=embed)

        elif result["gu"]:
            await ctx.send(
                f"**Tazuna**: Giving up early? Let's try harder next time!\nThe Character in Question is:\nEnglish Name: **{name_en}**\nJapanese Name: {name_jp}{hint_summary}"
            )

        if not sandbox_state:
            result["points"] = score(difficulty, result)
            await players.record_game(uid, result)

    @commands.command(aliases=["ur"])
    async def user_reset(self, ctx, target_uid, flag=None):
        """Reset progress (--soft) or delete the player record (--hard)."""
        if ctx.author.id != int(os.getenv("ADMIN_UID", 0)):
            await ctx.send(
                "You are not authorized to perform this action. Only the bot owner can reset user data."
            )
            return
        if flag not in ("--soft", "--hard"):
            await ctx.send(
                "**Incorrect reset flag**\nUse `--soft` to reset progress or `--hard` to delete the entry."
            )
            return
        await players.reset(int(target_uid), hard=flag == "--hard")
        await ctx.send(f"User data for UID {target_uid} has been reset successfully.")

    @commands.command()
    async def stats(self, ctx, target_uid: discord.User = None):
        if target_uid:
            user = await self.bot.fetch_user(target_uid.id)
            uid = target_uid.id
            global_name = user.display_name
            pfp_url = user.display_avatar.url
        else:
            uid = ctx.author.id
            global_name = ctx.author.global_name
            pfp_url = ctx.author.display_avatar.url

        row = await players.get_stats(uid)
        (
            points,
            games_played,
            total_hits,
            total_misses,
            hints_used,
            total_reveals,
            total_give_ups,
            total_timeouts,
            total_skips,
        ) = row
        hit_rate = (
            total_hits / (total_hits + total_misses) if (total_hits + total_misses) > 0 else 0.0
        )
        avg_hints = hints_used / games_played if games_played else 0

        embed = discord.Embed(
            title="🌻 Sunflower — Player Statistics",
            description=f"**{global_name}**",
            color=discord.Color.gold(),
        )

        embed.add_field(
            name="🏆 Overall",
            value=(f"**Points:** `{points:,}`\n**Games Played:** `{games_played:,}`"),
            inline=False,
        )

        embed.add_field(
            name="🎯 Performance",
            value=(
                f"**Hits:** `{total_hits:,}`\n"
                f"**Misses:** `{total_misses:,}`\n"
                f"**Hit Rate:** `{hit_rate:.1%}`"
            ),
            inline=True,
        )

        embed.add_field(
            name="💡 Assistance",
            value=(
                f"**Hints Used:** `{hints_used:,}`\n"
                f"**Avg. Hints/Game:** `{avg_hints:.2f}`\n"
                f"**Reveals:** `{total_reveals:,}`"
            ),
            inline=True,
        )

        embed.add_field(
            name="📊 Game Outcomes",
            value=(
                f"**Give Ups:** `{total_give_ups:,}`\n"
                f"**Timeouts:** `{total_timeouts:,}`\n"
                f"**Skips:** `{total_skips:,}`"
            ),
            inline=False,
        )

        embed.set_thumbnail(url=pfp_url)

        embed.set_footer(text="Sunflower • Player Statistics")

        await ctx.reply(embed=embed, mention_author=False)
        if games_played == 0 and uid == ctx.author.id:
            await ctx.send("Play some games to start recording your stats!")
        elif games_played == 0 and uid != ctx.author.id:
            await ctx.send(
                f"**{global_name}** has not guessed any characters from the super hit game **UMAMUSUME : PRETTY DERBY!**"
            )

    @commands.command(aliases=["ci", "chr_idx"])
    async def character_index(self, ctx, search_term=None):

        data = await characters.character_index(search_term)
        view = CharacterIndexView(data)
        await ctx.send(embed=view.get_embed(), view=view)

    @commands.command(aliases=["sb", "sbox"])
    async def sandbox(self, ctx, flag=None):
        """Enables/Disables Sandbox mode"""
        uid = ctx.author.id
        now = time.time()
        wait_time = 10
        sandbox_flag = await players.sandbox_enabled(uid)

        if flag == "?":
            if sandbox_flag:
                await ctx.send("You are Currently **IN** Sandbox Mode ⏳")
            else:
                await ctx.send("You are Currently **NOT IN** Sandbox Mode 💪")
            return

        if uid in self.sandbox_cd:
            elapsed = now - self.sandbox_cd[uid]
            if elapsed < wait_time:
                left = int(wait_time - elapsed)
                await ctx.send(
                    f"🛑 Please wait for **{left}** more seconds to invoke the command again."
                )
                return
            else:
                del self.sandbox_cd[uid]

        await players.register(uid, ctx.author.global_name or ctx.author.name)
        await players.set_sandbox(uid, not sandbox_flag)
        if sandbox_flag:
            await ctx.send(
                "You are now **OUT** of Sandbox mode. No more playing around now~ 💪\nPlayer Data **Points Recording Continues...**"
            )

        else:
            await ctx.send(
                "You are now **IN** Sandbox mode. Experiment all you want ⏳\nPlayer Data **Points Recording Discontinues...**"
            )
        self.sandbox_cd[uid] = now


async def setup(bot):
    await bot.add_cog(Umamusume(bot))
