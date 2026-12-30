from typing import List

from pydantic import BaseModel


class VideoUploadResponse(BaseModel):
    video_id: str
    filename: str
    duplicate: bool = False
    status: str = "uploaded"
    message: str


class IngestionResponse(BaseModel):
    video_id: str
    filename: str
    duration: float
    transcript_segments: int
    chunks_created: int
    embeddings_created: int
    faiss_vectors: int
    message: str


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


class SearchResult(BaseModel):
    chunk_id: str
    video_id: str
    text: str
    start_time: float
    end_time: float
    distance: float


class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]


class ChatRequest(BaseModel):
    question: str


class ChatSource(BaseModel):
    chunk_id: str
    start_time: float
    end_time: float
    text: str
    snippet: str | None = None


class ChatResponse(BaseModel):
    video_id: str
    question: str
    answer: str
    source: ChatSource | None = None
