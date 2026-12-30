import json
import hashlib
import subprocess
from pathlib import Path

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Response,
)

from app.config import (
    AUDIO_DIR,
    CHUNK_DIR,
    FAISS_DIR,
    SNIPPET_DIR,
    TRANSCRIPT_DIR,
    VIDEO_DIR,
)

from app.models.schemas import (
    VideoUploadResponse,
    ChatRequest,
    ChatResponse,
)

from app.services.chunking_service import create_chunks

from app.services.database_service import (
    add_video,
    get_all_videos,
    get_video,
    get_video_by_hash,
    delete_video,
    update_video_duration,
    update_video_status,
)

from app.services.evidence_service import select_best_evidence
from app.services.indexing_service import index_video_chunks
from app.services.llm_service import generate_answer
from app.services.retrieval_service import retrieve_chunks
from app.services.snippet_service import create_video_snippet
from app.services.transcription_service import transcribe_audio

from app.services.video_processing_service import (
    get_video_duration,
    extract_audio,
)

from app.services.video_service import save_video


router = APIRouter(
    prefix="/video",
    tags=["Video"],
)


# ==========================================================
# FILE UTILITIES
# ==========================================================

def calculate_file_hash(file_path: Path) -> str:
    """Calculate a video's SHA-256 hash in small blocks."""
    sha256 = hashlib.sha256()

    with file_path.open("rb") as video_file:
        for chunk in iter(
            lambda: video_file.read(1024 * 1024),
            b"",
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


def find_video_path(video_id: str) -> Path:
    """Find the original video file for a video ID."""
    video_files = list(VIDEO_DIR.glob(f"{video_id}.*"))

    if not video_files:
        raise HTTPException(
            status_code=404,
            detail="Video not found",
        )

    return video_files[0]


def ensure_video_record(video_id: str) -> dict:
    """Ensure the video exists in the database."""
    video = get_video(video_id)

    if video is None:
        raise HTTPException(
            status_code=404,
            detail="Video not found in the library.",
        )

    return video


def serialize_video(video: dict) -> dict:
    """Return public video metadata without internal file hashes."""
    return {
        "video_id": video["video_id"],
        "filename": video["filename"],
        "extension": video["extension"],
        "duration": video["duration"],
        "status": video["status"],
        "uploaded_at": video["uploaded_at"],
    }


# ==========================================================
# 1. VIDEO LIBRARY
# ==========================================================

@router.get("/library")
async def list_videos():
    """Return all saved videos, newest first."""
    try:
        videos = get_all_videos()

        return {
            "total": len(videos),
            "videos": [
                serialize_video(video)
                for video in videos
            ],
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not retrieve video library: {exc}",
        )

from app.config import (
    AUDIO_DIR,
    CHUNK_DIR,
    DATA_DIR,
    FAISS_DIR,
    SNIPPET_DIR,
    TRANSCRIPT_DIR,
    VIDEO_DIR,
)

@router.get("/library/{video_id}/thumbnail")
async def get_video_thumbnail(video_id: str):
    """Generate and return a cached thumbnail for a video."""

    try:
        video_path = find_video_path(video_id)

        thumbnail_dir = DATA_DIR / "thumbnails"
        thumbnail_dir.mkdir(parents=True, exist_ok=True)

        thumbnail_path = thumbnail_dir / f"{video_id}.jpg"

        # Reuse an existing thumbnail.
        if not thumbnail_path.exists():

            command = [
                "ffmpeg",
                "-y",
                "-loglevel", "error",
                "-ss", "1",
                "-i", str(video_path),
                "-frames:v", "1",
                "-vf", "scale=480:-2",
                "-q:v", "5",
                str(thumbnail_path),
            ]

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
            )

            # Retry at the beginning for very short videos.
            if result.returncode != 0 or not thumbnail_path.exists():

                thumbnail_path.unlink(missing_ok=True)

                command[4] = "0"

                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                )

            if result.returncode != 0 or not thumbnail_path.exists():
                raise HTTPException(
                    status_code=500,
                    detail="Could not generate video thumbnail.",
                )

        return Response(
            content=thumbnail_path.read_bytes(),
            media_type="image/jpeg",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not retrieve video thumbnail: {exc}",
        )


@router.get("/library/{video_id}")
async def get_video_details(video_id: str):
    """Return metadata for a single video."""
    try:
        video = get_video(video_id)

        if video is None:
            raise HTTPException(
                status_code=404,
                detail="Video not found in the library",
            )

        return serialize_video(video)

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not retrieve video details: {exc}",
        )


# ==========================================================
# 2. UPLOAD VIDEO — SHA-256 DUPLICATE DETECTION
# ==========================================================

@router.post(
    "/upload",
    response_model=VideoUploadResponse,
    status_code=201,
)
async def upload_video(
    file: UploadFile = File(...),
    response: Response = None,
):
    """
    Upload a video and detect duplicate file contents.

    New uploads return HTTP 201.
    Duplicate uploads return HTTP 200 and the existing video ID.
    """
    saved_path = None
    duplicate_detected = False

    try:
        # Save the incoming file under a newly generated video ID.
        video_id, saved_path = await save_video(file)

        # Calculate the SHA-256 hash of the saved file.
        file_hash = calculate_file_hash(saved_path)

        # Look for an existing database record with the same hash.
        existing_video = get_video_by_hash(file_hash)

        if existing_video is not None:
            duplicate_detected = True

            # Delete only the newly uploaded duplicate file.
            saved_path.unlink(missing_ok=True)

            if response is not None:
                response.status_code = 200

            return VideoUploadResponse(
                video_id=existing_video["video_id"],
                filename=existing_video["filename"],
                duplicate=True,
                status=existing_video["status"],
                message=(
                    "This video already exists in your library. "
                    "No duplicate record was created."
                ),
            )

        # Insert a record only when the file is new.
        add_video(
            video_id=video_id,
            filename=file.filename or saved_path.name,
            file_hash=file_hash,
            extension=saved_path.suffix.lower(),
            status="uploaded",
        )

        return VideoUploadResponse(
            video_id=video_id,
            filename=file.filename or saved_path.name,
            duplicate=False,
            status="uploaded",
            message="Video uploaded successfully",
        )

    except ValueError as exc:
        if saved_path is not None and not duplicate_detected:
            saved_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except HTTPException:
        if saved_path is not None and not duplicate_detected:
            saved_path.unlink(missing_ok=True)

        raise

    except Exception as exc:
        if saved_path is not None and not duplicate_detected:
            saved_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail=f"Video upload failed: {exc}",
        )


# ==========================================================
# 3. INGEST VIDEO
# ==========================================================

@router.post("/ingest/{video_id}")
async def ingest_video(video_id: str):
    """Extract audio and store video duration."""
    ensure_video_record(video_id)
    video_path = find_video_path(video_id)

    try:
        update_video_status(video_id, "processing")

        duration = get_video_duration(video_path)

        audio_path = extract_audio(
            video_path=video_path,
            video_id=video_id,
        )

        update_video_duration(
            video_id=video_id,
            duration=duration,
        )

        update_video_status(video_id, "ingested")

        return {
            "video_id": video_id,
            "video_filename": video_path.name,
            "duration_seconds": duration,
            "audio_filename": audio_path.name,
            "audio_path": str(audio_path),
            "message": "Video processing completed successfully",
        }

    except subprocess.CalledProcessError as exc:
        update_video_status(video_id, "failed")

        raise HTTPException(
            status_code=500,
            detail=f"FFmpeg processing failed: {exc.stderr}",
        )

    except HTTPException:
        update_video_status(video_id, "failed")
        raise

    except Exception as exc:
        update_video_status(video_id, "failed")

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


# ==========================================================
# 4. TRANSCRIBE VIDEO
# ==========================================================

@router.post("/transcribe/{video_id}")
async def transcribe_video(video_id: str):
    """Transcribe extracted audio using Whisper."""
    ensure_video_record(video_id)

    audio_path = AUDIO_DIR / f"{video_id}.wav"

    if not audio_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Audio file not found. Run ingestion first.",
        )

    try:
        update_video_status(video_id, "transcribing")

        transcript_path = transcribe_audio(
            audio_path=audio_path,
            video_id=video_id,
        )

        update_video_status(video_id, "transcribed")

        return {
            "video_id": video_id,
            "transcript_file": str(transcript_path),
            "message": "Video transcription completed successfully",
        }

    except Exception as exc:
        update_video_status(video_id, "failed")

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


# ==========================================================
# 5. CHUNK TRANSCRIPT
# ==========================================================

@router.post("/chunk/{video_id}")
async def chunk_video(video_id: str):
    """Split the transcript into searchable chunks."""
    ensure_video_record(video_id)

    transcript_path = TRANSCRIPT_DIR / f"{video_id}.json"

    if not transcript_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Transcript not found. Run transcription first.",
        )

    try:
        update_video_status(video_id, "chunking")

        chunk_path = create_chunks(
            transcript_path=transcript_path,
            video_id=video_id,
        )

        update_video_status(video_id, "chunked")

        return {
            "video_id": video_id,
            "chunks_file": str(chunk_path),
            "message": "Video chunking completed successfully",
        }

    except Exception as exc:
        update_video_status(video_id, "failed")

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


# ==========================================================
# 6. INDEX VIDEO
# ==========================================================

@router.post("/index/{video_id}")
async def index_video(video_id: str):
    """Generate embeddings and build the FAISS index."""
    ensure_video_record(video_id)

    chunk_path = CHUNK_DIR / f"{video_id}.json"

    if not chunk_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Chunks not found. Run chunking first.",
        )

    try:
        update_video_status(video_id, "indexing")

        result = index_video_chunks(
            chunk_path=chunk_path,
            video_id=video_id,
        )

        update_video_status(video_id, "indexed")

        return {
            **result,
            "message": "Video indexing completed successfully",
        }

    except Exception as exc:
        update_video_status(video_id, "failed")

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


# ==========================================================
# 7. SEARCH VIDEO
# ==========================================================

@router.get("/search/{video_id}")
async def search_video(
    video_id: str,
    question: str,
    top_k: int = 3,
):
    """Retrieve the most relevant transcript chunks."""
    ensure_video_record(video_id)

    index_path = FAISS_DIR / f"{video_id}.index"
    metadata_path = FAISS_DIR / f"{video_id}_metadata.json"

    if not index_path.exists() or not metadata_path.exists():
        raise HTTPException(
            status_code=404,
            detail="FAISS index not found. Index the video first.",
        )

    if not 1 <= top_k <= 20:
        raise HTTPException(
            status_code=400,
            detail="top_k must be between 1 and 20",
        )

    try:
        results = retrieve_chunks(
            question=question,
            index_path=index_path,
            metadata_path=metadata_path,
            top_k=top_k,
        )

        return {
            "video_id": video_id,
            "question": question,
            "results": results,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )

# ==========================================================
# TRANSCRIPT RETRIEVAL
# ==========================================================

@router.get("/transcript/{video_id}")
async def get_video_transcript(video_id: str):
    """Retrieve the complete timestamped transcript of a video."""

    ensure_video_record(video_id)

    transcript_path = TRANSCRIPT_DIR / f"{video_id}.json"

    if not transcript_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Transcript not found. Transcribe the video first."
        )

    try:
        with transcript_path.open("r", encoding="utf-8") as file:
            transcript = json.load(file)

        return {
            "video_id": video_id,
            "total_segments": len(transcript),
            "transcript": transcript
        }

    except json.JSONDecodeError:
        raise HTTPException(
            status_code=500,
            detail="Transcript file contains invalid JSON."
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not retrieve transcript: {exc}"
        )


# ==========================================================
# VIDEO SNIPPET RETRIEVAL
# ==========================================================

@router.get("/snippets/{video_id}")
async def get_video_snippets(video_id: str):
    """List previously generated video snippets."""

    ensure_video_record(video_id)

    try:
        snippet_files = sorted(
            SNIPPET_DIR.glob(f"{video_id}_*.mp4")
        )

        snippets = []

        for snippet_path in snippet_files:
            chunk_id = snippet_path.stem[len(video_id) + 1:]

            snippets.append({
                "chunk_id": chunk_id,
                "filename": snippet_path.name,
                "url": f"/snippets/{snippet_path.name}"
            })

        return {
            "video_id": video_id,
            "total_snippets": len(snippets),
            "snippets": snippets
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not retrieve video snippets: {exc}"
        )
# ==========================================================
# 8. CHAT WITH VIDEO
# ==========================================================

@router.post(
    "/chat/{video_id}",
    response_model=ChatResponse,
)
async def chat_with_video(
    video_id: str,
    request: ChatRequest,
):
    """Answer a question using video evidence and return a snippet."""
    ensure_video_record(video_id)
    video_path = find_video_path(video_id)

    index_path = FAISS_DIR / f"{video_id}.index"
    metadata_path = FAISS_DIR / f"{video_id}_metadata.json"

    if not index_path.exists() or not metadata_path.exists():
        raise HTTPException(
            status_code=404,
            detail="FAISS index not found. Index the video first.",
        )

    try:
        retrieved_chunks = retrieve_chunks(
            question=request.question,
            index_path=index_path,
            metadata_path=metadata_path,
            top_k=5,
        )

        if not retrieved_chunks:
            raise HTTPException(
                status_code=404,
                detail="Could not find relevant evidence in the video.",
            )

        best_evidence = select_best_evidence(
            question=request.question,
            candidates=retrieved_chunks,
        )

        if best_evidence is None:
            raise HTTPException(
                status_code=404,
                detail="Could not find relevant evidence in the video.",
            )

        # Use all retrieved chunks to support the answer.
        answer = generate_answer(
            question=request.question,
            retrieved_chunks=retrieved_chunks,
        )

        # Generate a video snippet from the strongest evidence.
        snippet_filename = (
            f"{video_id}_{best_evidence['chunk_id']}.mp4"
        )

        snippet_path = SNIPPET_DIR / snippet_filename

        create_video_snippet(
            video_path=video_path,
            start_time=best_evidence["start_time"],
            end_time=best_evidence["end_time"],
            output_path=snippet_path,
        )

        source = {
            "chunk_id": best_evidence["chunk_id"],
            "start_time": best_evidence["start_time"],
            "end_time": best_evidence["end_time"],
            "text": best_evidence["text"],
            "snippet": f"/snippets/{snippet_filename}",
        }

        return ChatResponse(
            video_id=video_id,
            question=request.question,
            answer=answer,
            source=source,
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )
# ==========================================================
# 9. DELETE VIDEO
# ==========================================================

@router.delete("/{video_id}")
async def delete_video_from_library(video_id: str):
    """
    Permanently delete a video and all its associated data.
    """

    # ------------------------------------------------------
    # 1. Verify that the video exists in the database
    # ------------------------------------------------------

    video = get_video(video_id)

    if video is None:
        raise HTTPException(
            status_code=404,
            detail="Video not found in the library.",
        )

    try:
        # --------------------------------------------------
        # 2. Identify all associated files
        # --------------------------------------------------

        files_to_delete = [
            VIDEO_DIR / f"{video_id}{video['extension']}",
            AUDIO_DIR / f"{video_id}.wav",
            TRANSCRIPT_DIR / f"{video_id}.json",
            CHUNK_DIR / f"{video_id}.json",
            FAISS_DIR / f"{video_id}.index",
            FAISS_DIR / f"{video_id}_metadata.json",
            DATA_DIR / "thumbnails" / f"{video_id}.jpg",
        ]

        # --------------------------------------------------
        # 3. Delete the original video and generated files
        # --------------------------------------------------

        deleted_files = 0

        for file_path in files_to_delete:
            if file_path.is_file():
                file_path.unlink()
                deleted_files += 1

        # --------------------------------------------------
        # 4. Delete generated video snippets
        # --------------------------------------------------

        snippet_files = SNIPPET_DIR.glob(
            f"{video_id}_*.mp4"
        )

        for snippet_path in snippet_files:
            if snippet_path.is_file():
                snippet_path.unlink()
                deleted_files += 1

        # --------------------------------------------------
        # 5. Remove the database record
        # --------------------------------------------------

        delete_video(video_id)

        return {
            "success": True,
            "video_id": video_id,
            "message": "Video and associated data deleted successfully.",
            "deleted_files": deleted_files,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not delete video: {str(exc)}",
        )
