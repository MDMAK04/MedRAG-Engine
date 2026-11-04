"""Semantic chunker for MedRAG-Engine.

Splits a text into sentences, embeds each sentence, and starts a new chunk when
the topic changes (low similarity between consecutive sentences) or when the
chunk would exceed max_chunk_size.
"""
import re
from functools import lru_cache
from typing import Callable, List, Optional

import numpy as np

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Do not end a sentence after these abbreviations (common in scientific text).
_ABBREVIATIONS = ("dr.", "mr.", "mrs.", "ms.", "prof.", "fig.", "eq.", "no.",
                  "vs.", "al.", "e.g.", "i.e.", "etc.")


@lru_cache(maxsize=1)
def _get_model():
    # Loaded lazily (not at import time) so tests and imports stay fast.
    # Ideally share this single instance with the retriever and ingestion code.
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL_NAME)


def _default_encode(sentences: List[str]) -> np.ndarray:
    return _get_model().encode(
        sentences, normalize_embeddings=True, show_progress_bar=False
    )


def split_sentences(text: str) -> List[str]:
    """Split on . ! ? followed by whitespace, without cutting after abbreviations.
    No sentence is dropped, even if it is short."""
    sentences: List[str] = []
    for part in re.split(r"(?<=[.!?])\s+", text.strip()):
        part = part.strip()
        if not part:
            continue
        if sentences and sentences[-1].lower().endswith(_ABBREVIATIONS):
            sentences[-1] += " " + part
        else:
            sentences.append(part)
    return sentences


def _split_long(sentence: str, max_size: int) -> List[str]:
    """Hard-split a sentence longer than max_size on word boundaries."""
    if len(sentence) <= max_size:
        return [sentence]
    pieces, current, size = [], [], 0
    for word in sentence.split():
        if current and size + 1 + len(word) > max_size:
            pieces.append(" ".join(current))
            current, size = [], 0
        current.append(word)
        size += len(word) + (1 if size else 0)
    if current:
        pieces.append(" ".join(current))
    return pieces


def chunk_text(
    text: str,
    similarity_threshold: float = 0.5,
    min_chunk_size: int = 200,
    max_chunk_size: int = 1000,
    encode: Optional[Callable[[List[str]], np.ndarray]] = None,
) -> List[str]:
    """Return semantic chunks. Sizes are in characters.

    - A new chunk starts when similarity(prev sentence, next sentence) is below
      `similarity_threshold` AND the current chunk has at least `min_chunk_size`.
    - A new chunk always starts when adding the sentence would exceed
      `max_chunk_size` (hard limit).
    - `encode` can be replaced (for tests) by any function returning one vector
      per sentence.
    """
    sentences: List[str] = []
    for s in split_sentences(text):
        sentences.extend(_split_long(s, max_chunk_size))

    if not sentences:
        return []
    if len(sentences) == 1:
        return sentences

    embeddings = np.asarray((encode or _default_encode)(sentences), dtype=float)
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    embeddings = embeddings / np.maximum(norms, 1e-12)
    # cosine similarity between each sentence and the next one (vectorized)
    similarities = np.sum(embeddings[:-1] * embeddings[1:], axis=1)

    chunks: List[str] = []
    current, size = [sentences[0]], len(sentences[0])
    for i in range(1, len(sentences)):
        sentence = sentences[i]
        too_big = size + 1 + len(sentence) > max_chunk_size
        topic_change = similarities[i - 1] < similarity_threshold and size >= min_chunk_size
        if too_big or topic_change:
            chunks.append(" ".join(current))
            current, size = [sentence], len(sentence)
        else:
            current.append(sentence)
            size += 1 + len(sentence)
    chunks.append(" ".join(current))

    # Merge a tiny last chunk into the previous one if it still fits.
    if (len(chunks) > 1 and len(chunks[-1]) < min_chunk_size
            and len(chunks[-2]) + 1 + len(chunks[-1]) <= max_chunk_size):
        last = chunks.pop()
        chunks[-1] = chunks[-1] + " " + last
    return chunks