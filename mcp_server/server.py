
import os
import requests
from mcp.server import MCPServer

API_BASE_URL = os.getenv(
    "VIDEORAG_API_URL",
    "http://127.0.0.1:8000"
)

REQUEST_TIMEOUT = 120

mcp = MCPServer(
    name="VideoRAG MCP Server",
    instructions=(
        "Access the user's local VideoRAG video library. "
        "You can list videos, inspect video details, search "
        "video transcripts, and ask questions about videos "
        "using the existing RAG pipeline."
    ),
)


def api_request(method: str, endpoint: str, params=None, json_body=None):
    """Communicate with the existing VideoRAG FastAPI backend."""

    url = f"{API_BASE_URL}{endpoint}"

    try:
        response = requests.request(
            method=method,
            url=url,
            params=params,
            json=json_body,
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Cannot connect to VideoRAG. "
            "Make sure the FastAPI backend is running."
        )

    except requests.exceptions.Timeout:
        raise RuntimeError(
            "VideoRAG API request timed out. "
            "The AI model may still be processing the question."
        )

    except requests.exceptions.HTTPError as exc:
        raise RuntimeError(
            f"VideoRAG API returned HTTP {response.status_code}: "
            f"{response.text}"
        ) from exc

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"VideoRAG API request failed: {exc}"
        ) from exc


@mcp.tool()
def list_videos() -> dict:
    """
    List all videos available in the VideoRAG library.
    """
    return api_request(
        "GET",
        "/api/video/library"
    )


@mcp.tool()
def get_video_details(video_id: str) -> dict:
    """
    Retrieve metadata for a particular video.

    Args:
        video_id: UUID of the video.
    """

    if not video_id or not video_id.strip():
        raise ValueError("video_id cannot be empty.")

    return api_request(
        "GET",
        f"/api/video/library/{video_id.strip()}"
    )


@mcp.tool()
def search_video(
    video_id: str,
    question: str,
    top_k: int = 3
) -> dict:
    """
    Search an indexed video's transcript for relevant content.

    Returns relevant transcript chunks with timestamps and
    similarity distances.

    Args:
        video_id: UUID of the video.
        question: Natural-language search query.
        top_k: Number of relevant chunks (1–20).
    """

    if not video_id or not video_id.strip():
        raise ValueError("video_id cannot be empty.")

    if not question or not question.strip():
        raise ValueError("question cannot be empty.")

    if not isinstance(top_k, int) or isinstance(top_k, bool):
        raise ValueError("top_k must be an integer.")

    if not 1 <= top_k <= 20:
        raise ValueError("top_k must be between 1 and 20.")

    return api_request(
        "GET",
        f"/api/video/search/{video_id.strip()}",
        params={
            "question": question.strip(),
            "top_k": top_k
        }
    )



@mcp.tool()
def search_all_videos(
    question: str,
    top_k_per_video: int = 3
) -> dict:
    """
    Search all indexed videos for relevant transcript content.

    Returns timestamped evidence grouped by video.

    Args:
        question: Natural-language search query.
        top_k_per_video: Maximum results per video (1–20).
    """

    if not question or not question.strip():
        raise ValueError("question cannot be empty.")

    if (
        not isinstance(top_k_per_video, int)
        or isinstance(top_k_per_video, bool)
    ):
        raise ValueError("top_k_per_video must be an integer.")

    if not 1 <= top_k_per_video <= 20:
        raise ValueError(
            "top_k_per_video must be between 1 and 20."
        )

    # Retrieve the complete video library.
    library = api_request(
        "GET",
        "/api/video/library"
    )

    videos = library.get("videos", [])

    # Only search videos that have been indexed.
    indexed_videos = [
        video for video in videos
        if video.get("status") == "indexed"
    ]

    results = []
    errors = []

    # Search each indexed video independently.
    for video in indexed_videos:

        video_id = video.get("video_id")

        if not video_id:
            continue

        try:
            search_result = api_request(
                "GET",
                f"/api/video/search/{video_id}",
                params={
                    "question": question.strip(),
                    "top_k": top_k_per_video
                }
            )

            results.append({
                "video_id": video_id,
                "filename": video.get("filename"),
                "duration": video.get("duration"),
                "results": search_result.get("results", [])
            })

        except Exception as exc:
            errors.append({
                "video_id": video_id,
                "filename": video.get("filename"),
                "error": str(exc)
            })

    total_matches = sum(
        len(video["results"])
        for video in results
    )

    return {
        "success": True,
        "question": question.strip(),
        "total_videos_in_library": len(videos),
        "indexed_videos_searched": len(indexed_videos),
        "videos_with_results": sum(
            1 for video in results if video["results"]
        ),
        "total_matches": total_matches,
        "results_by_video": results,
        "errors": errors
    }


@mcp.tool()
def ask_video(
    video_id: str,
    question: str
) -> dict:
    """
    Ask a natural-language question about a particular video.

    Uses the existing VideoRAG retrieval and Ollama-powered
    answer generation pipeline.

    Returns an AI-generated answer and its supporting source
    evidence, including timestamps when available.

    Args:
        video_id: UUID of the video.
        question: Question to ask about the video.
    """

    if not video_id or not video_id.strip():
        raise ValueError("video_id cannot be empty.")

    if not question or not question.strip():
        raise ValueError("question cannot be empty.")

    return api_request(
        "POST",
        f"/api/video/chat/{video_id.strip()}",
        json_body={
            "question": question.strip()
        }
    )

@mcp.tool()
def get_video_transcript(video_id: str) -> dict:
    """
    Retrieve the complete timestamped transcript of a video.

    Args:
        video_id: Unique ID of the video.
    """
    if not video_id or not video_id.strip():
        raise ValueError("video_id cannot be empty.")

    return api_request(
        "GET",
        f"/api/video/transcript/{video_id}"
    )


@mcp.tool()
def list_video_snippets(video_id: str) -> dict:
    """
    List all previously generated video snippets for a video.

    Args:
        video_id: Unique ID of the video.
    """
    if not video_id or not video_id.strip():
        raise ValueError("video_id cannot be empty.")

    return api_request(
        "GET",
        f"/api/video/snippets/{video_id}"
    )
@mcp.tool()
def ingest_video(video_id: str) -> dict:
    """
    Extract audio and retrieve video duration.

    Args:
        video_id: Unique ID of the uploaded video.
    """
    if not video_id or not video_id.strip():
        raise ValueError("video_id cannot be empty.")

    return api_request(
        "POST",
        f"/api/video/ingest/{video_id}"
    )


@mcp.tool()
def transcribe_video(video_id: str) -> dict:
    """
    Transcribe the extracted audio using Whisper.

    Ingestion must be completed first.

    Args:
        video_id: Unique ID of the video.
    """
    if not video_id or not video_id.strip():
        raise ValueError("video_id cannot be empty.")

    return api_request(
        "POST",
        f"/api/video/transcribe/{video_id}"
    )


@mcp.tool()
def chunk_video(video_id: str) -> dict:
    """
    Split the video transcript into searchable chunks.

    Transcription must be completed first.

    Args:
        video_id: Unique ID of the video.
    """
    if not video_id or not video_id.strip():
        raise ValueError("video_id cannot be empty.")

    return api_request(
        "POST",
        f"/api/video/chunk/{video_id}"
    )


@mcp.tool()
def index_video(video_id: str) -> dict:
    """
    Generate embeddings and build the FAISS index.

    Chunking must be completed first.

    Args:
        video_id: Unique ID of the video.
    """
    if not video_id or not video_id.strip():
        raise ValueError("video_id cannot be empty.")

    return api_request(
        "POST",
        f"/api/video/index/{video_id}"
    )
@mcp.tool()
def process_video(video_id: str) -> dict:
    """
    Process an uploaded video through the complete VideoRAG pipeline.

    Executes ingestion, transcription, chunking and FAISS indexing
    sequentially. Stops immediately if any stage fails.

    Args:
        video_id: Unique ID of the uploaded video.
    """

    if not video_id or not video_id.strip():
        raise ValueError("video_id cannot be empty.")

    results = {}

    stages = [
        ("ingestion", "POST", f"/api/video/ingest/{video_id}"),
        ("transcription", "POST", f"/api/video/transcribe/{video_id}"),
        ("chunking", "POST", f"/api/video/chunk/{video_id}"),
        ("indexing", "POST", f"/api/video/index/{video_id}"),
    ]

    for stage_name, method, endpoint in stages:
        try:
            results[stage_name] = api_request(
                method,
                endpoint
            )

        except Exception as exc:
            return {
                "success": False,
                "video_id": video_id,
                "failed_stage": stage_name,
                "error": str(exc),
                "completed_stages": list(results.keys()),
                "stage_results": results,
            }

    return {
        "success": True,
        "video_id": video_id,
        "message": "Video processed and indexed successfully.",
        "completed_stages": list(results.keys()),
        "stage_results": results,
    }


@mcp.tool()
def delete_video(video_id: str) -> dict:
    """
    Permanently delete a video and its associated data.

    WARNING: This operation is irreversible.

    Args:
        video_id: Unique ID of the video to delete.
    """
    if not video_id or not video_id.strip():
        raise ValueError("video_id cannot be empty.")

    return api_request(
        "DELETE",
        f"/api/video/{video_id}"
    )
if __name__ == "__main__":
    mcp.run()
