import json
from pathlib import Path

import faiss
import numpy as np

from app.services.embedding_service import generate_embeddings


def retrieve_chunks(
    question: str,
    index_path: Path,
    metadata_path: Path,
    top_k: int = 3,
):
    # Load FAISS index
    index = faiss.read_index(
        str(index_path)
    )

    # Load chunk metadata
    with metadata_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        metadata = json.load(file)

    # Make sure top_k does not exceed the number
    # of vectors available in the FAISS index
    top_k = min(
        top_k,
        index.ntotal,
    )

    if top_k <= 0:
        return []

    # Convert question into embedding
    question_embedding = generate_embeddings(
        [question]
    )

    # FAISS expects float32 vectors
    question_embedding = (
        question_embedding.astype(
            np.float32
        )
    )

    # Search FAISS
    distances, indices = index.search(
        question_embedding,
        top_k,
    )

    results = []

    for distance, index_position in zip(
        distances[0],
        indices[0],
    ):
        # FAISS can return -1 when a result does not exist
        if index_position < 0:
            continue

        # Protect against invalid metadata indexes
        if index_position >= len(metadata):
            continue

        chunk = metadata[index_position]

        results.append(
            {
                "chunk_id": chunk["chunk_id"],
                "video_id": chunk["video_id"],
                "text": chunk["text"],
                "start_time": chunk["start_time"],
                "end_time": chunk["end_time"],
                "distance": float(distance),
            }
        )

    return results
