from pathlib import Path


# Project root
BASE_DIR = Path(__file__).resolve().parent.parent


# Data directory
DATA_DIR = BASE_DIR / "data"


# Individual data directories
VIDEO_DIR = DATA_DIR / "videos"
AUDIO_DIR = DATA_DIR / "audio"
TRANSCRIPT_DIR = DATA_DIR / "transcripts"
CHUNK_DIR = DATA_DIR / "chunks"
FAISS_DIR = DATA_DIR / "faiss"
SNIPPET_DIR = DATA_DIR / "snippets"


# Create directories if they don't exist
VIDEO_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)
CHUNK_DIR.mkdir(parents=True, exist_ok=True)
FAISS_DIR.mkdir(parents=True, exist_ok=True)
SNIPPET_DIR.mkdir(parents=True, exist_ok=True)
