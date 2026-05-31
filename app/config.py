from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "products"
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    products_file_path: str = "data/products.json"
    auto_import_on_startup: bool = True


settings = Settings()
