import numpy as np
from sentence_transformers import SentenceTransformer


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Reuse the model instead of loading it repeatedly.
_embedding_model = None


def get_embedding_model():
    """
    Load the embedding model once and reuse it.
    """

    global _embedding_model

    if _embedding_model is None:
        _embedding_model = SentenceTransformer(MODEL_NAME)

    return _embedding_model


def generate_embeddings(texts: list[str]) -> np.ndarray:
    """
    Convert a list of text chunks into numerical embeddings.

    Args:
        texts: List of text strings.

    Returns:
        NumPy array containing normalized embeddings.
    """

    if not isinstance(texts, list):
        raise TypeError("Texts must be provided as a list.")

    if not texts:
        raise ValueError("Text list cannot be empty.")

    for text in texts:
        if not isinstance(text, str):
            raise TypeError("Every item must be a string.")

        if not text.strip():
            raise ValueError("Text chunks cannot be empty.")

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    return np.asarray(embeddings, dtype=np.float32)