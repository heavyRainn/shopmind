import json
from pathlib import Path

from app.repositories.vector_repository import vector_repository
from app.services.embedding_service import embedding_service


def build_product_text(product: dict) -> str:
    """
    Превращает товар из JSON в текст для embedding model.

    Почему не embed'им только title?
    Потому что title может быть коротким.
    Нам нужно дать модели больше смысла:
    - category;
    - brand;
    - price;
    - description;
    - attributes.
    """

    attributes = ", ".join(product.get("attributes", []))
    # attributes в JSON — это список.
    # Например ["waterproof", "laptop", "city"].
    # join превратит его в строку "waterproof, laptop, city".

    return f"""
    Title: {product.get("title")}
    Category: {product.get("category")}
    Brand: {product.get("brand")}
    Price: {product.get("price")} {product.get("currency")}
    Description: {product.get("description")}
    Attributes: {attributes}
    """
    # Мы делаем структурированный текст.
    # Модели легче понять товар, когда поля подписаны.


class ProductImportService:
    """
    Сервис индексации товаров.

    Индексация:
    product JSON -> text -> embedding -> Qdrant point
    """

    def import_products(self, file_path: str) -> dict:
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"Products file not found: {path.resolve()}")

        with path.open("r", encoding="utf-8") as file:
            products = json.load(file)
            # Читаем JSON-файл и получаем список товаров.

        if not products:
            return {
                "imported": 0,
                "message": "No products found",
            }

        sample_vector = embedding_service.embed_text("sample")
        # Нам нужно узнать размерность embedding.
        # Для all-MiniLM-L6-v2 это будет 384.

        vector_repository.recreate_collection(vector_size=len(sample_vector))
        # Создаём Qdrant collection под vectors нужного размера.
        # Важно: старая collection будет удалена.

        for product in products:
            text = build_product_text(product)
            # Собираем осмысленный текст товара.

            vector = embedding_service.embed_text(text)
            # Превращаем текст товара в embedding.

            vector_repository.upsert_product(
                product_id=product["id"],
                # ID товара обязателен.
                # Если его нет, пусть код упадёт — это ошибка данных.

                vector=vector,
                # Embedding товара.

                payload=product,
                # Сохраняем весь товар как payload.
                # Для MVP удобно: search сразу вернёт данные товара.
            )

        return {
            "imported": len(products),
            "collection": vector_repository.collection_name,
        }

    def ensure_indexed(self, file_path: str) -> dict:
        if vector_repository.collection_is_populated():
            return {
                "imported": 0,
                "skipped": True,
                "message": "Products already indexed",
                "collection": vector_repository.collection_name,
            }

        return self.import_products(file_path)


product_import_service = ProductImportService()