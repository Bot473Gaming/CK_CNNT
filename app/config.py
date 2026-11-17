import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://app_rw:app_rw_pw@localhost:5433/registration")
ENABLE_NAIVE = os.getenv("ENABLE_NAIVE", "0") == "1"
ENABLE_ADMIN = os.getenv("ENABLE_ADMIN", "0") == "1"
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")
INSTANCE = os.getenv("INSTANCE", "local")
POOL_MIN = int(os.getenv("POOL_MIN", "5"))
POOL_MAX = int(os.getenv("POOL_MAX", "20"))
REQUEST_TIMEOUT_S = float(os.getenv("REQUEST_TIMEOUT_S", "5"))
NAIVE_DELAY_MS = int(os.getenv("NAIVE_DELAY_MS", "50"))
REDIS_URL = os.getenv("REDIS_URL", "")
QUEUE_KEY = "reg:queue"
TICKET_TTL_S = 600
WORKER_CONCURRENCY = int(os.getenv("WORKER_CONCURRENCY", "4"))
QUEUE_PROCESSING_KEY = "reg:processing"
QUEUE_MAX_DEPTH = int(os.getenv("QUEUE_MAX_DEPTH", "10000"))
RETRY_BACKOFF_S = float(os.getenv("RETRY_BACKOFF_S", "0.5"))
