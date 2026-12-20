import asyncio
import re
from collections import deque

import discord
import yt_dlp
from discord import app_commands
from discord.ext import commands

from utils.audio import FFMPEG


async def search_ytdlp_async(query, ydl_opts):
    return await asyncio.to_thread(_extract, query, ydl_opts)


def _extract(query, ydl_opts):
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        return ydl.extract_info(query, download=False)


class Music(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.song_queues = {}
        self.url_pattern = re.compile(r"^https?://")
        self.current_playing = {}

    @commands.Cog.listener()
    async def on_ready(self):
        print(f"{__name__} is online!")

    @app_commands.command(name="play", description="Play a song or add it to the queue.")
    @app_commands.describe(song_query="Search query")
    async def play(self, interaction: discord.Interaction, song_query: str):
        """
        Play a song from a URL or search query and or adding it to the queue.
        Usage: /play [song name or URL]
        """
        await interaction.response.defer()

        voice_channel = interaction.user.voice.channel if interaction.user.voice else None

        if voice_channel is None:
            await interaction.followup.send("You must be in a voice channel.")
            return

        voice_client = interaction.guild.voice_client

        if voice_client is None:
            voice_client = await voice_channel.connect()
        elif voice_channel != voice_client.channel:
            await voice_client.move_to(voice_channel)

        ydl_options = {
            "format": "bestaudio/best",
            "noplaylist": True,
            "youtube_include_dash_manifest": False,
            "youtube_include_hls_manifest": False,
        }

        if self.url_pattern.match(song_query):
            query = song_query
        else:
            query = "ytsearch1: " + song_query
        results = await search_ytdlp_async(query, ydl_options)

        if "entries" in results:
            tracks = results.get("entries", [])
            if not tracks:
                await interaction.followup.send("No results found.")
                return
            first_track = tracks[0]
        else:
            first_track = results

        audio_url = first_track["url"]
        title = first_track.get("title", "Untitled")

        guild_id = interaction.guild_id
        self.song_queues.setdefault(guild_id, deque()).append((audio_url, title))
        if voice_client.is_playing() or voice_client.is_paused():
            await interaction.followup.send(f"Added to queue: **{title}**")
        else:
            await interaction.followup.send(f"Now playing: **{title}**")
            await self.play_next_song(voice_client, guild_id, interaction.channel)

    @app_commands.command(name="skip", description="Skips the current playing song")
    async def skip(self, interaction: discord.Interaction):
        """
        Skip the currently playing song.
        Usage: /skip
        """
        if interaction.guild.voice_client and (
            interaction.guild.voice_client.is_playing()
            or interaction.guild.voice_client.is_paused()
        ):
            interaction.guild.voice_client.stop()
            await interaction.response.send_message("Skipped the current song.")
        else:
            await interaction.response.send_message("Not playing anything to skip.")

    @app_commands.command(name="pause", description="Pause the currently playing song.")
    async def pause(self, interaction: discord.Interaction):
        """
        Pause the currently playing song.
        Usage: /pause
        """
        voice_client = interaction.guild.voice_client

        if voice_client is None:
            return await interaction.response.send_message("I'm not in a voice channel.")

        if not voice_client.is_playing():
            return await interaction.response.send_message("Nothing is currently playing.")

        voice_client.pause()
        await interaction.response.send_message("Playback paused!")

    @app_commands.command(name="resume", description="Resume the currently paused song.")
    async def resume(self, interaction: discord.Interaction):
        """
        Resume the currently paused song.
        Usage: /resume
        """
        voice_client = interaction.guild.voice_client

        if voice_client is None:
            return await interaction.response.send_message("I'm not in a voice channel.")

        if not voice_client.is_paused():
            return await interaction.response.send_message("I’m not paused right now.")

        voice_client.resume()
        await interaction.response.send_message("Playback resumed!")

    @app_commands.command(name="clear", description="Stop playback and clear the queue.")
    async def clear(self, interaction: discord.Interaction):
        """
        Stop playback and clear the queue.
        Usage: /clear
        """
        await interaction.response.defer()
        voice_client = interaction.guild.voice_client

        if not voice_client or not voice_client.is_connected():
            await interaction.followup.send("I'm not connected to a voice channel")
            return

        self.clear_queue(interaction.guild_id)

        if voice_client.is_playing() or voice_client.is_paused():
            voice_client.stop()

        await interaction.followup.send("Stopped playback and Cleared Queue.")

    @app_commands.command(name="disconnect", description="Disconnect bot from voice channel.")
    async def disconnect(self, interaction: discord.Interaction):
        """
        Disconnect the bot from the voice channel
        Usage: /disconnect
        """
        voice_client = interaction.guild.voice_client
        user_voice = getattr(interaction.user.voice, "channel", None)

        if not user_voice:
            await interaction.response.send_message("You are not connected to any Voice channels.")
            return

        if not voice_client:
            await interaction.response.send_message("I am not connected to any Voice channels.")
            return

        if user_voice != voice_client.channel:
            await interaction.response.send_message("You are not in the same voice channel as me.")
            return

        self.clear_queue(interaction.guild_id)
        if voice_client.is_playing() or voice_client.is_paused():
            voice_client.stop()
        await asyncio.sleep(1)  # Give it a moment to stop properly (for ffmpeg)
        await voice_client.disconnect()
        await interaction.response.send_message("Disconnected Successfully!")

    @app_commands.command(name="queue", description="Check the media in queue.")
    async def queue(self, interaction: discord.Interaction):
        """
        Check the current media queue.
        Usage: /queue
        """
        guild_id = interaction.guild.id
        queue = self.song_queues.get(guild_id, [])
        message = [f"\nCurrent Media: **{self.current_playing.get(guild_id, '')}**"]

        for index, item in enumerate(list(queue)[:10]):
            message.append(f"{index + 1} : {item[1]}")

        await interaction.response.send_message("\n".join(message))

    def clear_queue(self, guild_id):
        """
        Helper function to clear the song queue for a specific guild.
        """
        if guild_id in self.song_queues:
            self.song_queues[guild_id].clear()

    async def play_next_song(self, voice_client, guild_id, channel):
        """
        Helper function to play the next song in the queue.
        """
        if self.song_queues[guild_id]:
            audio_url, title = self.song_queues[guild_id].popleft()
            self.current_playing[guild_id] = title

            ffmpeg_options = {
                "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
                "options": "-vn -c:a libopus -b:a 96k",
            }

            source = discord.FFmpegOpusAudio(audio_url, **ffmpeg_options, executable=FFMPEG)

            def after_play(error):
                if error:
                    print(f"Error playing {title}: {error}")
                asyncio.run_coroutine_threadsafe(
                    self.play_next_song(voice_client, guild_id, channel), self.bot.loop
                )

            voice_client.play(source, after=after_play)
            asyncio.create_task(channel.send(f"Now playing: **{title}**"))

        else:
            self.current_playing.pop(guild_id, None)


async def setup(bot):
    await bot.add_cog(Music(bot))
