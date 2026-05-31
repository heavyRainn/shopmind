from app.repositories.vector_repository import vector_repository
from app.services.embedding_service import embedding_service


class SearchService:
    """
    Сервис бизнес-логики поиска.

    Он не знает деталей HTTP.
    Он не знает деталей Qdrant API.
    Он просто реализует use cases:
    - search by query;
    - find similar products.
    """

    def search(
        self,
        query: str,
        limit: int = 5,
        category: str | None = None,
        max_price: float | None = None,
    ) -> list[dict]:
        """
        Semantic search по текстовому запросу.
        """

        query_vector = embedding_service.embed_text(query)
        # Превращаем пользовательский запрос в vector.
        # Например "waterproof laptop backpack" -> [0.12, -0.04, ...]

        results = vector_repository.search(
            vector=query_vector,
            # Передаём query vector в Qdrant.

            limit=limit,
            category=category,
            max_price=max_price,
        )

        return [
            {
                "score": result.score,
                # score — оценка похожести от Qdrant.

                "product": result.payload,
                # payload — товар, который мы сохранили при импорте.
            }
            for result in results
        ]

    def similar(
        self,
        product_id: str,
        limit: int = 5,
        max_price: float | None = None,
    ) -> list[dict]:
        """
        Поиск похожих товаров.
        """

        results = vector_repository.similar(
            product_id=product_id,
            limit=limit,
            max_price=max_price,
        )

        return [
            {
                "score": result.score,
                "product": result.payload,
            }
            for result in results
        ]


search_service = SearchService()