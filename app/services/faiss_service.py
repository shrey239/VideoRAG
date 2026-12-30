import json
from pathlib import Path

import faiss
import numpy as np

from app.config import FAISS_DIR


def create_faiss_index(
    embeddings: np.ndarray,
    metadata: list[dict],
    video_id: str,
):

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatL2(dimension)

    index.add(
        embeddings.astype(np.float32)
    )

    index_path = (
        FAISS_DIR / f"{video_id}.index"
    )

    metadata_path = (
        FAISS_DIR / f"{video_id}_metadata.json"
    )

    faiss.write_index(
        index,
        str(index_path),
    )

    with metadata_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            metadata,
            file,
            indent=4,
            ensure_ascii=False,
        )

    return index_path, metadata_path
