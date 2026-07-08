import json
import random
import time
import os
from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc)


LOG_FILE = "pipeline_logs.jsonl"

FAILURE_RATES = {
    "extract": 0.08,
    "transform": 0.10,
    "load": 0.06,
}

FAILURE_MESSAGES = {
    "extract": [
        "Source file not found: sales_data_{date}.csv",
        "Connection timeout to source database",
        "Source file is empty (0 bytes)",
    ],
    "transform": [
        "Unexpected null values in 'customer_id' column (14 rows affected)",
        "Schema mismatch: expected 8 columns, found 6",
        "Data type error: 'amount' column contains non-numeric value 'N/A'",
    ],
    "load": [
        "Destination database connection refused",
        "Write failed: disk quota exceeded on destination",
        "Duplicate key violation on primary key 'transaction_id'",
    ],
}


def log_event(run_id, step, status, message=None, duration_ms=None):
    entry = {
        "run_id": run_id,
        "timestamp": utc_now().isoformat(),
        "step": step,
        "status": status,
        "message": message,
        "duration_ms": duration_ms,
    }
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


def run_step(run_id, step_name):
    log_event(run_id, step_name, "started")
    start = time.time()
    time.sleep(random.uniform(0.05, 0.2))
    fails = random.random() < FAILURE_RATES[step_name]
    duration_ms = round((time.time() - start) * 1000, 1)

    if fails:
        msg_template = random.choice(FAILURE_MESSAGES[step_name])
        message = msg_template.format(date=utc_now().strftime("%Y-%m-%d"))
        log_event(run_id, step_name, "failed", message=message, duration_ms=duration_ms)
        return False
    else:
        log_event(run_id, step_name, "success", duration_ms=duration_ms)
        return True


def run_pipeline():
    run_id = utc_now().strftime("run_%Y%m%d_%H%M%S_") + str(random.randint(1000, 9999))
    print(f"\n--- Starting {run_id} ---")

    for step in ["extract", "transform", "load"]:
        ok = run_step(run_id, step)
        print(f"  {step}: {'OK' if ok else 'FAILED'}")
        if not ok:
            print(f"--- {run_id} stopped early due to failure in '{step}' ---")
            return
    print(f"--- {run_id} completed successfully ---")


if __name__ == "__main__":
    run_pipeline()