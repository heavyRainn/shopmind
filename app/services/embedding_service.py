from sentence_transformers import SentenceTransformer

from app.config import settings


class EmbeddingService:
    """
    Сервис для превращения текста в embedding vector.

    Embedding — это массив чисел, который представляет смысл текста.
    Похожие тексты должны получать похожие vectors.
    """

    def __init__(self) -> None:
        self._model: SentenceTransformer | None = None

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(settings.embedding_model_name)
        return self._model

    def embed_text(self, text: str) -> list[float]:
        """
        Превращает текст в list[float].

        Например:
        "waterproof laptop backpack"
        ->
        [0.12, -0.03, 0.44, ...]
        """

        embedding = self.model.encode(
            text,
            normalize_embeddings=True,
            # normalize_embeddings=True делает длину vector равной 1.
            # Это удобно для cosine similarity.
        )

        return embedding.tolist()
        # sentence-transformers возвращает numpy.ndarray.
        # Qdrant client ожидает обычный Python list.


embedding_service = EmbeddingService()
# Создаём один общий instance сервиса.
# Для MVP так нормально.