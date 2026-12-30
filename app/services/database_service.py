
import sqlite3
from datetime import datetime, timezone

from app.config import DATA_DIR


DATABASE_PATH = DATA_DIR / "video_rag.db"


def get_connection() -> sqlite3.Connection:
    """Create and return a connection to the SQLite database."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    """Create the videos table if it does not already exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS videos (
                video_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                file_hash TEXT NOT NULL,
                extension TEXT NOT NULL,
                duration REAL,
                status TEXT NOT NULL,
                uploaded_at TEXT NOT NULL
            )
            """
        )
        connection.commit()


def add_video(
    video_id: str,
    filename: str,
    file_hash: str,
    extension: str,
    duration: float | None = None,
    status: str = "uploaded",
) -> None:
    """Add a video record to the database."""
    uploaded_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO videos (
                video_id,
                filename,
                file_hash,
                extension,
                duration,
                status,
                uploaded_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                video_id,
                filename,
                file_hash,
                extension,
                duration,
                status,
                uploaded_at,
            ),
        )
        connection.commit()


def get_video_by_hash(file_hash: str):
    """Find a video using its SHA-256 hash."""
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT video_id, filename, file_hash, extension,
                   duration, status, uploaded_at
            FROM videos
            WHERE file_hash = ?
            ORDER BY uploaded_at DESC
            LIMIT 1
            """,
            (file_hash,),
        )
        row = cursor.fetchone()

    return dict(row) if row is not None else None


def get_video(video_id: str):
    """Find a video using its video ID."""
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT video_id, filename, file_hash, extension,
                   duration, status, uploaded_at
            FROM videos
            WHERE video_id = ?
            """,
            (video_id,),
        )
        row = cursor.fetchone()

    return dict(row) if row is not None else None


def get_all_videos() -> list[dict]:
    """Return all videos ordered by most recent upload."""
    with get_connection() as connection:
        cursor = connection.execute(
            """
            SELECT video_id, filename, file_hash, extension,
                   duration, status, uploaded_at
            FROM videos
            ORDER BY uploaded_at DESC
            """
        )
        rows = cursor.fetchall()

    return [dict(row) for row in rows]


def update_video_status(video_id: str, status: str) -> None:
    """Update the processing status of a video."""
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE videos
            SET status = ?
            WHERE video_id = ?
            """,
            (status, video_id),
        )
        connection.commit()


def update_video_duration(video_id: str, duration: float) -> None:
    """Store the duration of a video."""
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE videos
            SET duration = ?
            WHERE video_id = ?
            """,
            (duration, video_id),
        )
        connection.commit()
def delete_video(video_id: str) -> bool:
    """Delete a video record from the database."""

    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM videos
            WHERE video_id = ?
            """,
            (video_id,),
        )

        connection.commit()

        return cursor.rowcount > 0
