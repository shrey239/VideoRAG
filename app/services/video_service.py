import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import VIDEO_DIR


ALLOWED_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".mkv",
    ".avi",
    ".webm",
}


async def save_video(
    file: UploadFile,
) -> tuple[str, Path]:

    if not file.filename:

        raise ValueError(
            "Filename is missing"
        )


    extension = Path(
        file.filename
    ).suffix.lower()


    if extension not in ALLOWED_EXTENSIONS:

        raise ValueError(
            f"Unsupported video format: {extension}"
        )


    # ======================================================
    # CREATE VIDEO ID
    # ======================================================

    video_id = str(
        uuid.uuid4()
    )


    # ======================================================
    # CREATE DESTINATION
    # ======================================================

    destination = (
        VIDEO_DIR
        / f"{video_id}{extension}"
    )


    # ======================================================
    # SAVE UPLOADED VIDEO
    # ======================================================

    try:

        with destination.open(
            "wb"
        ) as buffer:

            while True:

                chunk = await file.read(
                    1024 * 1024
                )

                if not chunk:
                    break

                buffer.write(
                    chunk
                )


        return (
            video_id,
            destination,
        )


    except Exception:

        destination.unlink(
            missing_ok=True
        )

        raise
