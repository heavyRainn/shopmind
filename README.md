# ShopMind

AI-powered product search and recommendation engine.

## What this MVP does

- Imports products from JSON
- Converts product data into embeddings
- Stores embeddings in Qdrant
- Searches products by semantic meaning
- Supports filters by category and max price
- Finds similar products

## Architecture

```text
products.json
    ↓
ProductImportService
    ↓
EmbeddingService
    ↓
Qdrant

User query
    ↓
EmbeddingService
    ↓
Qdrant search
    ↓
Search results
```

## Run Qdrant

```bash
docker compose up -d
```

## Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

For Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run API

```bash
uvicorn app.main:app --reload
```

## Open Swagger

```text
http://localhost:8000/docs
```

## Import products

Products are indexed automatically on startup.

To force re-indexing:

```http
POST /products/import
```

## Search examples

```http
GET /search?q=waterproof laptop backpack&max_price=100
```

```http
GET /search?q=lightweight running shoes for road&category=shoes
```

```http
GET /search?q=jacket for rainy city weather
```

## Similar products

```http
GET /products/p1/similar
```

## Key concepts

### Embedding

A numerical representation of text.

Example:

```text
"waterproof laptop backpack" -> [0.12, -0.03, 0.44, ...]
```

### Vector database

A database that can search similar vectors quickly.

### Semantic search

Search by meaning, not only exact keywords.

### Qdrant point

```text
id + vector + payload
```
### Payload

Product JSON stored together with vector.

### Cosine similarity

A metric that compares vector direction.
For text embeddings, similar meanings should have similar directions.
