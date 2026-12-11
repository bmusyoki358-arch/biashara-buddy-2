import os

# Conservative defaults while the application remains SQLite-backed.
# Do not scale replicas horizontally until the database is moved to a
# shared managed PostgreSQL service and the migration has been load-tested.
workers = int(os.getenv("WEB_CONCURRENCY", "2"))
threads = int(os.getenv("GUNICORN_THREADS", "4"))
worker_class = "gthread"
timeout = int(os.getenv("GUNICORN_TIMEOUT", "60"))
keepalive = 5
preload_app = False
accesslog = "-"
errorlog = "-"
loglevel = os.getenv("LOG_LEVEL", "info")
max_requests = 1500
max_requests_jitter = 150
