import logging

from app.config import settings
from app.services.product_import_service import product_import_service

logger = logging.getLogger(__name__)


def bootstrap() -> dict | None:
    if not settings.auto_import_on_startup:
        logger.info("Auto-import on startup is disabled")
        return None

    logger.info(
        "Starting product bootstrap from %s (qdrant: %s)",
        settings.products_file_path,
        settings.qdrant_url,
    )

    result = product_import_service.ensure_indexed(settings.products_file_path)

    if result.get("skipped"):
        logger.info(
            "Products already indexed in collection '%s'",
            result["collection"],
        )
    else:
        logger.info(
            "Indexed %s products into collection '%s'",
            result["imported"],
            result["collection"],
        )

    return result
