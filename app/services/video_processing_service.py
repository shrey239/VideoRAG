import subprocess
from pathlib import Path

from app.config import AUDIO_DIR


def get_video_duration(video_path: Path) -> float:

    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(video_path),
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
    )

    return float(result.stdout.strip())


def extract_audio(
    video_path: Path,
    video_id: str,
) -> Path:

    audio_path = AUDIO_DIR / f"{video_id}.wav"

    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-ac",
        "1",
        str(audio_path),
    ]

    subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
    )

    return audio_path
