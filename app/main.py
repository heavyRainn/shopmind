import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query

from app.config import settings
from app.services.product_import_service import product_import_service
from app.services.search_service import search_service
from app.startup import bootstrap

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    await asyncio.to_thread(bootstrap)
    yield


app = FastAPI(
    title="ShopMind",
    description="AI-powered product search and recommendation engine",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    """
    Health endpoint.

    Нужен, чтобы быстро проверить, что приложение запущено.
    """

    return {
        "status": "ok",
    }


@app.post("/products/import")
def import_products():
    """
    Переиндексирует товары из JSON и сохраняет embeddings в Qdrant.
    """

    return product_import_service.import_products(settings.products_file_path)


@app.get("/search")
def search(
    q: str = Query(..., min_length=2),
    # q — обязательный query parameter.
    # Например: /search?q=waterproof backpack

    limit: int = Query(5, ge=1, le=20),
    # limit — сколько товаров вернуть.
    # По умолчанию 5.
    # ge=1 значит >= 1.
    # le=20 значит <= 20.

    category: str | None = None,
    # Optional filter.
    # Например: /search?q=bag&category=backpacks

    max_price: float | None = None,
    # Optional filter.
    # Например: /search?q=bag&max_price=100
):
    """
    Semantic search по товарам.

    Flow:
    1. Пользователь отправляет текстовый запрос.
    2. Мы превращаем запрос в embedding.
    3. Ищем похожие product embeddings в Qdrant.
    4. Возвращаем товары.
    """

    return {
        "query": q,
        "filters": {
            "category": category,
            "max_price": max_price,
        },
        "results": search_service.search(
            query=q,
            limit=limit,
            category=category,
            max_price=max_price,
        ),
    }


@app.get("/products/{product_id}/similar")
def similar_products(
    product_id: str,
    # product_id берётся из path.
    # Например /products/p1/similar -> product_id = "p1"

    limit: int = Query(5, ge=1, le=20),
    max_price: float | None = None,
):
    """
    Ищет похожие товары.

    Flow:
    1. Берём товар по product_id.
    2. Берём его embedding из Qdrant.
    3. Ищем ближайшие vectors.
    4. Исключаем сам товар.
    """

    results = search_service.similar(
        product_id=product_id,
        limit=limit,
        max_price=max_price,
    )

    if not results:
        raise HTTPException(
            status_code=404,
            detail="Product not found or no similar products",
        )
        # Если товар не найден или похожих нет — возвращаем HTTP 404.

    return {
        "product_id": product_id,
        "results": results,
    }