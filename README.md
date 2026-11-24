# Krepšelio kainų palyginimo platforma

Python (FastAPI) backend, HTML + JavaScript frontend, MongoDB, Redis, Elasticsearch, ClickHouse (Docker).

## Reikalavimai
- Docker Desktop
- Python 3.10+

## Paleidimas

### 1. Duomenų bazės
```bash
docker compose up -d
```
Patikrinti: `docker compose ps`. Turi veikti 4 konteineriai.

### 2. Backend


### 3. Frontend
```bash
cd frontend
python -m http.server 5500
```

## Adresai
| Kas | Adresas |
|---|---|
| Programa | http://localhost:5500 |
| API | http://localhost:8000 |
| Swagger (API dokumentacija) | http://localhost:8000/api/docs |

## Sustabdymas
```bash
docker compose stop      # sustabdo DB (duomenys lieka)
docker compose down -v   # ištrina ir duomenis
```