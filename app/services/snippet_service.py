import subprocess
from pathlib import Path


def create_video_snippet(
    video_path: Path,
    start_time: float,
    end_time: float,
    output_path: Path,
) -> Path:

    if not video_path.exists():
        raise FileNotFoundError(
            f"Video file not found: {video_path}"
        )

    if start_time < 0:
        raise ValueError(
            "Start time cannot be negative."
        )

    if end_time <= start_time:
        raise ValueError(
            "End time must be greater than start time."
        )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    duration = end_time - start_time

    command = [
        "ffmpeg",
        "-y",
        "-ss",
        str(start_time),
        "-i",
        str(video_path),
        "-t",
        str(duration),
        "-c:v",
        "libx264",
        "-c:a",
        "aac",
        "-movflags",
        "+faststart",
        str(output_path),
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(
            "FFmpeg failed to create video snippet:\n"
            f"{result.stderr}"
        )

    if not output_path.exists():
        raise RuntimeError(
            "FFmpeg completed but the snippet "
            "file was not created."
        )

    return output_path
