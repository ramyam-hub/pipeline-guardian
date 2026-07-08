"""
Pipeline Guardian - Agent Tools
---------------------------------
Read tools let the agent investigate. Action tools let it actually
DO something: retry a step, or escalate to a human via an alert log.
"""

import json
from datetime import datetime, timezone
from run_pipeline import run_step

LOG_FILE = "pipeline_logs.jsonl"
ALERTS_FILE = "alerts.jsonl"


def load_all_logs():
    logs = []
    with open(LOG_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                logs.append(json.loads(line))
    return logs


def get_recent_logs(limit=10):
    logs = load_all_logs()
    return logs[-limit:]


def get_failed_runs():
    logs = load_all_logs()
    return [entry for entry in logs if entry["status"] == "failed"]


def get_run_history(step_name):
    logs = load_all_logs()
    return [entry for entry in logs if entry["step"] == step_name]


def summarize_failures():
    failed = get_failed_runs()
    summary = {}
    for entry in failed:
        step = entry["step"]
        if step not in summary:
            summary[step] = {"count": 0, "messages": set()}
        summary[step]["count"] += 1
        summary[step]["messages"].add(entry["message"])
    for step, data in summary.items():
        data["messages"] = list(data["messages"])
    return summary


def retry_pipeline_step(step_name):
    """Actually re-run one pipeline step for real, and report whether it
    succeeded this time. Use this when a failure looks transient
    (e.g. a timeout or a one-off glitch) - not for data-quality issues
    that a retry can't fix."""
    retry_run_id = "retry_" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    success = run_step(retry_run_id, step_name)
    return {
        "step": step_name,
        "retry_run_id": retry_run_id,
        "succeeded_this_time": success,
    }


def send_alert(message):
    """Escalate an issue to a human by writing it to the alerts log.
    Use this for problems a retry cannot fix (e.g. persistent data quality
    issues, schema mismatches, anything needing a code or upstream fix)."""
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "message": message,
    }
    with open(ALERTS_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")
    return {"status": "alert_sent", "message": message}


if __name__ == "__main__":
    print("=== Recent logs ===")
    for entry in get_recent_logs(5):
        print(entry)
    print("\n=== Failure summary ===")
    summary = summarize_failures()
    for step, data in summary.items():
        print(f"\n{step}: failed {data['count']} time(s)")
        for msg in data["messages"]:
            print(f"  - {msg}")
