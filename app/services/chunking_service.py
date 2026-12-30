import json
from pathlib import Path

from app.config import CHUNK_DIR


TARGET_CHUNK_DURATION = 40.0
OVERLAP_DURATION = 8.0


def create_chunks(
    transcript_path: Path,
    video_id: str,
) -> Path:

    with transcript_path.open(
        "r",
        encoding="utf-8",
    ) as file:

        segments = json.load(file)

    chunks = []

    current_segments = []
    current_duration = 0.0

    chunk_number = 1

    for segment in segments:

        segment_duration = (
            segment["end"] - segment["start"]
        )

        current_segments.append(segment)
        current_duration += segment_duration

        if current_duration >= TARGET_CHUNK_DURATION:

            chunk = build_chunk(
                current_segments,
                video_id,
                chunk_number,
            )

            chunks.append(chunk)

            chunk_number += 1

            overlap_segments = []

            overlap_duration = 0.0

            for previous_segment in reversed(
                current_segments
            ):

                overlap_segments.insert(
                    0,
                    previous_segment,
                )

                overlap_duration += (
                    previous_segment["end"]
                    - previous_segment["start"]
                )

                if overlap_duration >= OVERLAP_DURATION:
                    break

            current_segments = overlap_segments

            current_duration = sum(
                segment["end"] - segment["start"]
                for segment in current_segments
            )

    if current_segments:

        chunk = build_chunk(
            current_segments,
            video_id,
            chunk_number,
        )

        chunks.append(chunk)

    chunk_path = (
        CHUNK_DIR / f"{video_id}.json"
    )

    with chunk_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            chunks,
            file,
            indent=4,
            ensure_ascii=False,
        )

    return chunk_path


def build_chunk(
    segments: list,
    video_id: str,
    chunk_number: int,
) -> dict:

    text = " ".join(
        segment["text"].strip()
        for segment in segments
    )

    return {
        "chunk_id": f"chunk_{chunk_number:03d}",
        "video_id": video_id,
        "text": text,
        "start_time": segments[0]["start"],
        "end_time": segments[-1]["end"],
    }
