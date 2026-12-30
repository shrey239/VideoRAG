import json
from pathlib import Path

from app.services.embedding_service import (
    generate_embeddings,
)

from app.services.faiss_service import (
    create_faiss_index,
)


def index_video_chunks(
    chunk_path: Path,
    video_id: str,
):

    with chunk_path.open(
        "r",
        encoding="utf-8",
    ) as file:

        chunks = json.load(file)

    if not chunks:

        raise ValueError(
            "No chunks found for this video."
        )

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    embeddings = generate_embeddings(
        texts
    )

    index_path, metadata_path = (
        create_faiss_index(
            embeddings=embeddings,
            metadata=chunks,
            video_id=video_id,
        )
    )

    return {
        "video_id": video_id,
        "chunk_count": len(chunks),
        "embedding_dimension": embeddings.shape[1],
        "index_path": str(index_path),
        "metadata_path": str(metadata_path),
    }
