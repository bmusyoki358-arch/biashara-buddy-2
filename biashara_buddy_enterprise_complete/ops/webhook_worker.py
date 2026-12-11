#!/usr/bin/env python3
"""Single-active-worker webhook dispatcher guarded by a Redis distributed lock."""
import os, time, logging
from app import app, _dispatch_webhook_batch
import redis
logging.basicConfig(level=os.getenv('LOG_LEVEL','INFO'))
url=os.getenv('RATELIMIT_STORAGE_URI') or os.getenv('REDIS_URL')
if not url or url.startswith('memory://'):
    raise SystemExit('Set REDIS_URL or RATELIMIT_STORAGE_URI to a shared Redis service.')
r=redis.Redis.from_url(url, socket_connect_timeout=5, socket_timeout=10)
lock=r.lock('biashara-buddy:webhook-dispatcher', timeout=300, blocking_timeout=10)
while True:
    if lock.acquire(blocking=True):
        try:
            with app.app_context():
                delivered, checked = _dispatch_webhook_batch()
            logging.info('Webhook batch checked=%s delivered=%s', checked, delivered)
        except Exception:
            logging.exception('Webhook worker batch failed')
        finally:
            try: lock.release()
            except redis.exceptions.LockError: pass
    time.sleep(max(2,int(os.getenv('WEBHOOK_POLL_SECONDS','5'))))
