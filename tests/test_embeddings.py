import numpy as np
import pytest

from app.rag.embeddings import generate_embeddings


class FakeEmbeddingModel:

    def encode(self, texts, convert_to_numpy, normalize_embeddings):
        assert convert_to_numpy is True
        assert normalize_embeddings is True

        return np.array(
            [
                [0.6, 0.8, 0.0]
                for _ in texts
            ],
            dtype=np.float32
        )


@pytest.fixture
def mock_embedding_model(monkeypatch):
    from app.rag import embeddings

    fake_model = FakeEmbeddingModel()

    monkeypatch.setattr(
        embeddings,
        "get_embedding_model",
        lambda: fake_model
    )


def test_generate_embeddings(mock_embedding_model):
    texts = [
        "Vendor provides a two-year warranty.",
        "Delivery will happen within seven days."
    ]

    result = generate_embeddings(texts)

    assert isinstance(result, np.ndarray)
    assert result.shape == (2, 3)
    assert result.dtype == np.float32


def test_embeddings_are_normalized(mock_embedding_model):
    texts = ["Vendor provides a warranty."]

    result = generate_embeddings(texts)

    norms = np.linalg.norm(result, axis=1)

    assert np.allclose(norms, 1.0)


def test_empty_text_list_rejected():
    with pytest.raises(ValueError):
        generate_embeddings([])


def test_invalid_input_rejected():
    with pytest.raises(TypeError):
        generate_embeddings("This is not a list")


def test_empty_text_chunk_rejected():
    with pytest.raises(ValueError):
        generate_embeddings([""])