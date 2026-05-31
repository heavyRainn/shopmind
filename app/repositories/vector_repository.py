import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    Range,
    VectorParams,
)

from app.config import settings


def to_point_id(product_id: str) -> str:
    # Qdrant принимает только UUID или int; product id из JSON — строка вроде "p1".
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, product_id))


class VectorRepository:
    """
    Repository для работы с Qdrant.

    Repository — это слой доступа к хранилищу.
    В этом классе мы не думаем о бизнес-логике.
    Мы просто умеем:
    - создать collection;
    - сохранить vector;
    - найти похожие vectors;
    - достать товар по id.
    """

    def __init__(self) -> None:
        self.client = QdrantClient(url=settings.qdrant_url)
        # Создаём клиент Qdrant.
        # Внутри он будет ходить в Qdrant через HTTP API.

        self.collection_name = settings.qdrant_collection
        # Имя collection, где будут храниться product embeddings.

    def collection_is_populated(self) -> bool:
        if not self.client.collection_exists(self.collection_name):
            return False

        info = self.client.get_collection(self.collection_name)
        return info.points_count > 0

    def recreate_collection(self, vector_size: int) -> None:
        """
        Создаёт collection заново.

        Важно:
        recreate_collection удалит старую collection, если она уже была.

        Для MVP это удобно, потому что мы можем быстро переиндексировать товары.
        В production так делать опасно.
        """

        self.client.recreate_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(
                size=vector_size,
                # Размерность vector.
                # Для all-MiniLM-L6-v2 это 384.

                distance=Distance.COSINE,
                # Метрика похожести.
                # Cosine сравнивает направление vectors.
                # Для текстовых embeddings это частый выбор.
            ),
        )

    def upsert_product(
        self,
        product_id: str,
        vector: list[float],
        payload: dict,
    ) -> None:
        """
        Сохраняет товар в Qdrant.

        upsert = update or insert.
        Если point с таким id уже есть — он обновится.
        Если нет — создастся новый.

        Qdrant point состоит из:
        - id;
        - vector;
        - payload.
        """

        self.client.upsert(
            collection_name=self.collection_name,
            points=[
                PointStruct(
                    id=to_point_id(product_id),
                    # UUID point; исходный id товара лежит в payload.

                    vector=vector,
                    # Embedding товара.

                    payload=payload,
                    # Payload — дополнительные JSON-данные.
                    # Например title, price, category.
                )
            ],
        )

    def search(
        self,
        vector: list[float],
        limit: int = 5,
        category: str | None = None,
        max_price: float | None = None,
    ):
        """
        Ищет товары, похожие на query vector.

        vector — embedding пользовательского запроса.
        category и max_price — обычные structured filters.
        """

        conditions = []
        # Сюда будем складывать фильтры для Qdrant.

        if category:
            conditions.append(
                FieldCondition(
                    key="category",
                    # Фильтруем по полю category из payload.

                    match=MatchValue(value=category),
                    # category должна точно совпадать.
                    # Например category == "backpacks".
                )
            )

        if max_price is not None:
            conditions.append(
                FieldCondition(
                    key="price",
                    # Фильтруем по полю price из payload.

                    range=Range(lte=max_price),
                    # lte = less than or equal.
                    # То есть price <= max_price.
                )
            )

        query_filter = Filter(must=conditions) if conditions else None
        # Если conditions есть, создаём фильтр.
        # must значит, что все условия должны быть выполнены.
        # Например:
        # category == "backpacks" AND price <= 100

        response = self.client.query_points(
            collection_name=self.collection_name,
            query=vector,
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
        )

        return response.points

    def get_by_id(self, product_id: str):
        """
        Достаёт один point из Qdrant по product_id.

        Это нужно для similar products:
        - берём vector товара;
        - ищем другие товары с похожими vectors.
        """

        points = self.client.retrieve(
            collection_name=self.collection_name,
            ids=[to_point_id(product_id)],
            # Список id, которые хотим получить.

            with_vectors=True,
            # Нам нужен vector товара, чтобы искать похожие.

            with_payload=True,
            # Также хотим получить payload.
        )

        if not points:
            return None

        return points[0]

    def similar(
        self,
        product_id: str,
        limit: int = 5,
        max_price: float | None = None,
    ):
        """
        Ищет похожие товары для конкретного товара.

        Логика:
        1. Достаём товар по id.
        2. Берём его vector.
        3. Ищем ближайшие vectors в Qdrant.
        4. Исключаем сам товар из результатов.
        """

        point = self.get_by_id(product_id)

        if point is None:
            return []

        conditions = []

        if max_price is not None:
            conditions.append(
                FieldCondition(
                    key="price",
                    range=Range(lte=max_price),
                )
            )

        query_filter = Filter(must=conditions) if conditions else None

        response = self.client.query_points(
            collection_name=self.collection_name,
            query=point.vector,
            query_filter=query_filter,
            limit=limit + 1,
            with_payload=True,
        )

        source_point_id = to_point_id(product_id)

        return [
            result
            for result in response.points
            if str(result.id) != source_point_id
            # Исключаем сам товар из списка похожих.
        ][:limit]


vector_repository = VectorRepository()
# Глобальный instance repository.