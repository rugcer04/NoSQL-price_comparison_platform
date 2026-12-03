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

### 1a. ClickHouse lentelės (vieną kartą)
cmd:
```bash
docker compose exec -T clickhouse clickhouse-client --user admin --password admin123 --multiquery < clickhouse/init.sql
```
PowerShell:
```powershell
Get-Content clickhouse/init.sql | docker compose exec -T clickhouse clickhouse-client --user admin --password admin123 --multiquery
```
Patikrinti:
```bash
docker compose exec clickhouse clickhouse-client --user admin --password admin123 --query "SHOW TABLES FROM price_comparison"
```
Turi matytis `price_events` ir `user_events`.


### 2. Backend

**Pirmą kartą** (sukuria Python aplinką ir įdiegia bibliotekas):
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
> Jei `activate` rodo klaidą *running scripts is disabled*, pirmiausia paleiskite
> `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` ir pakartokite `activate`.
>
> VS Code: apačioje dešinėje paspauskite Python versiją → **Enter interpreter path...** →
> `backend\.venv\Scripts\python.exe`.


**Duomenų įkėlimas (vieną kartą)**, aplanke `backend`, su `(.venv)`:
```bash
python seed_catalog.py
python import_prices.py
```
- `seed_catalog.py`: tinklai, kategorijos ir 209 prekės → MongoDB ir Elasticsearch.
- `import_prices.py`: 4 savaičių kainos → MongoDB, ClickHouse ir Redis.

Patikrinti: http://localhost:9200/products/_count turi rodyti `"count": 209`.


**Kiekvieną kartą:**
```bash
cd backend
.venv\Scripts\activate
uvicorn main:app --reload
```
Patikrinti: http://localhost:8000/api/health turi rodyti `"ok"` prie visų keturių DB.
Sustabdyti: **Ctrl + C**.

### 3. Frontend
Paleidžiamas **atskirame terminale**, backend turi veikti tuo pačiu metu:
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