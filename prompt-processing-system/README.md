# Prompt Processing System

A complete take-home project for building a distributed prompt processing system.

This project includes:
- FastAPI REST API for prompt submission and status tracking
- Celery workers for durable parallel background processing
- Redis-backed global rate limiting capped at **300 requests/minute**
- Semantic cache to avoid redundant LLM calls
- PostgreSQL for durable job state and cache persistence
- Crash recovery for stale/in-flight jobs
- Docker Compose setup for direct local execution

## 1. Architecture

```text
Client
  |
  v
FastAPI API  ---> PostgreSQL (durable job + cache metadata)
  |
  v
Celery Broker (Redis) ---> Celery Workers (parallel execution)
                              |
                              +--> Global rate limiter in Redis
                              +--> Semantic cache lookup
                              +--> External LLM provider

Celery Beat ---> Requeue stale processing jobs after worker crashes
```

## 2. Why this design works

### REST API
The API accepts requests fast and returns a `job_id` immediately. This prevents long synchronous HTTP calls.

### Durable execution
Jobs are stored in PostgreSQL before they are queued. If the API or worker crashes, the job record still exists.

### Parallel processing
Multiple Celery workers process jobs concurrently.

### Rate limiting
Before each LLM call, workers acquire a token from a **distributed Redis rate limiter**. This guarantees the entire cluster stays under 300 req/min.

### Semantic caching
Each prompt is embedded with `sentence-transformers`. If a similar successful prompt already exists above the configured threshold, the cached response is reused.

### Crash recovery
Jobs stuck in `processing` beyond a timeout are requeued by a periodic recovery task.

## 3. Repository structure

```text
prompt-processing-system/
├── app/
│   ├── api/routes.py
│   ├── core/database.py
│   ├── config.py
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   ├── services/
│   │   ├── llm_provider.py
│   │   ├── prompt_service.py
│   │   ├── rate_limiter.py
│   │   ├── recovery.py
│   │   └── semantic_cache.py
│   ├── tasks.py
│   └── worker.py
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
├── scripts/init_db.py
└── tests/
```

## 4. How to run

### Step 1: copy environment file

```bash
cp .env.example .env
```

### Step 2: start everything

```bash
docker compose up --build
```

### Step 3: initialize database tables

In another terminal:

```bash
docker compose exec api python scripts/init_db.py
```

### Step 4: open API docs

```text
http://localhost:8000/docs
```

## 5. Example API usage

### Submit a prompt

```bash
curl -X POST http://localhost:8000/prompts \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Explain vector databases in simple terms",
    "metadata": {"team": "platform"}
  }'
```

### Check job status

```bash
curl http://localhost:8000/jobs/<JOB_ID>
```

```bash
curl http://localhost:8000/jobs
```

## 8. Optional improvements you can mention

- Replace local semantic search scan with pgvector or a vector database
- Add tenant-aware rate limits
- Add dead-letter queue for permanently failing prompts
- Add observability with Prometheus + Grafana
- Add auth and per-customer quotas
- Add Kubernetes deployment manifests
