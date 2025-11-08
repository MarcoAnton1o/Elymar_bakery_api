from __future__ import annotations
import os
from datetime import timedelta
from redis import Redis
from rq import Queue
from rq_scheduler import Scheduler

from app.ml.jobs.retrain_eta import run_retrain

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
RETRAIN_ENABLED = os.getenv("RETRAIN_ENABLED", "true").lower() == "true"
RETRAIN_SCHEDULE_MODE = os.getenv(
    "RETRAIN_SCHEDULE_MODE", "cron")  # cron|interval

RETRAIN_INTERVAL_MIN = int(os.getenv("RETRAIN_INTERVAL_MIN", "60"))
RETRAIN_CRON = os.getenv("RETRAIN_CRON", "0 2 * * *")  # 02:00 AM diarios

# params del job
PARAMS = {
    "use_base_csv": os.getenv("RETRAIN_USE_BASE_CSV", "true").lower() == "true",
    "since_days": int(os.getenv("RETRAIN_SINCE_DAYS", "30")),
    "limit_new": None if (v := os.getenv("RETRAIN_LIMIT_NEW", "")) == "" else int(v),
    "min_improvement_pct": float(os.getenv("RETRAIN_MIN_IMPROVEMENT_PCT", "0.03")),
    "auto_activate": os.getenv("RETRAIN_AUTO_ACTIVATE", "true").lower() == "true",
}

JOB_ID = "retrain:xgb_eta"  # nombre único para evitar duplicados
QUEUE_NAME = "ml"


def main():
    if not RETRAIN_ENABLED:
        print("[INFO] Retraining disabled.")
        return

    redis = Redis.from_url(REDIS_URL)
    q = Queue(QUEUE_NAME, connection=redis)
    sched = Scheduler(queue=q, connection=redis)

    # Elimina cualquier job previo con el mismo id (idempotente)
    for j in sched.get_jobs():
        if j.id == JOB_ID:
            sched.cancel(j)

    if RETRAIN_SCHEDULE_MODE == "interval":
        sched.schedule(
            scheduled_time=None,  # now
            func=run_retrain,
            kwargs=PARAMS,
            interval=RETRAIN_INTERVAL_MIN * 60,
            repeat=None,
            id=JOB_ID,
        )
        print(
            f"[OK] Programado cada {RETRAIN_INTERVAL_MIN} min (job_id={JOB_ID})")

    else:  # cron
        # rq-scheduler >= 0.13 tiene .cron()
        sched.cron(
            RETRAIN_CRON,
            func=run_retrain,
            kwargs=PARAMS,
            queue_name=QUEUE_NAME,
            id=JOB_ID,
        )
        print(f"[OK] Programado con CRON '{RETRAIN_CRON}' (job_id={JOB_ID})")


if __name__ == "__main__":
    main()
