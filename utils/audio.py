import platform
import subprocess
from pathlib import Path

FFMPEG = "bin/ffmpeg/ffmpeg.exe" if platform.system() == "Windows" else "/usr/bin/ffmpeg"


def encode_voice(voice_url: str, output_file: Path):
    command = [
        FFMPEG,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(voice_url),
        "-vn",
        "-c:a",
        "libopus",
        "-b:a",
        "48K",
        "-vbr",
        "on",
        "-compression_level",
        "10",
        "-application",
        "voip",
        "-frame_duration",
        "60",
        str(output_file),
    ]

    subprocess.run(command, check=True)
