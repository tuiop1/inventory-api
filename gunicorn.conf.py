import os

bind = os.getenv("GUNICORN_BIND", "127.0.0.1:8000")

workers = int(os.getenv("GUNICORN_WORKERS", "2"))
threads = int(os.getenv("GUNICORN_THREADS", "4"))

worker_class = "gthread"

timeout = 30
graceful_timeout = 30
keepalive = 5

preload_app = False

errorlog = "-"
loglevel = "info"
