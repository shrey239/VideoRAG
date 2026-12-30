import json
from pathlib import Path

import whisper

from app.config import TRANSCRIPT_DIR


MODEL_NAME = "base"

model = whisper.load_model(MODEL_NAME)


def transcribe_audio(
    audio_path: Path,
    video_id: str,
) -> Path:

    result = model.transcribe(
        str(audio_path),
        verbose=False,
    )

    transcript = []

    for segment in result["segments"]:

        transcript.append(
            {
                "start": float(segment["start"]),
                "end": float(segment["end"]),
                "text": segment["text"].strip(),
            }
        )

    transcript_path = (
        TRANSCRIPT_DIR / f"{video_id}.json"
    )

    with transcript_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            transcript,
            file,
            indent=4,
            ensure_ascii=False,
        )

    return transcript_path
