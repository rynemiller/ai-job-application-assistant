import logging

import numpy as np
from google.genai import errors, types
from sqlmodel import Session, select

from app.config import settings
from app.models import Resume, ResumeChunk
from app.services.chunking import chunk_text
from app.services.gemini import AIServiceError, _retry_transient, client

logger = logging.getLogger(__name__)


@_retry_transient
def _embed(texts: list[str], task_type: str) -> list[list[float]]:
    response = client.models.embed_content(
        model=settings.embedding_model,
        contents=texts,
        config=types.EmbedContentConfig(task_type=task_type),
    )
    return [embedding.values for embedding in response.embeddings]


def embed_texts(texts: list[str], task_type: str) -> list[list[float]]:
    try:
        return _embed(texts, task_type)
    except errors.APIError as exc:
        logger.exception("Embedding failed")
        raise AIServiceError("The AI service could not process this text") from exc


def index_resume(session: Session, resume: Resume) -> int:
    texts = chunk_text(resume.content)
    vectors = embed_texts(texts, "RETRIEVAL_DOCUMENT")
    for text, vector in zip(texts, vectors):
        session.add(ResumeChunk(resume_id=resume.id, text=text, embedding=vector))
    session.commit()
    return len(texts)


def find_relevant_chunks(session: Session, resume_id: int, query: str, k: int = 5) -> list[str]:
    chunks = session.exec(select(ResumeChunk).where(ResumeChunk.resume_id == resume_id)).all()
    if not chunks:
        return []

    [query_vector] = embed_texts([query[:6000]], "RETRIEVAL_QUERY")
    matrix = np.array([chunk.embedding for chunk in chunks])
    q = np.array(query_vector)
    scores = matrix @ q / (np.linalg.norm(matrix, axis=1) * np.linalg.norm(q))
    best = np.argsort(scores)[::-1][:k]
    return [chunks[i].text for i in best]