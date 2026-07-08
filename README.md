# Pipeline Guardian

An autonomous AI agent that monitors a data pipeline, investigates failures using its own judgment, and takes real corrective action — retrying transient issues or escalating persistent ones to a human — using Claude's tool-use (function calling) capability.

## Why this project

Most pipeline monitoring is either a human staring at logs, or a rigid alerting script (`if error: send_email`). This project explores a middle ground: an LLM-based agent that reads the same logs a human would, reasons about *why* something failed and whether it's likely to recur, and then **acts** — not just reports.

## How it works

```
run_pipeline.py   → generates realistic ETL run logs (extract/transform/load),
                     with randomized, realistic failures (~15-20% of runs)

agent_tools.py     → plain Python functions for reading pipeline history,
                     retrying a step for real, and writing an alert for a human

agent.py           → the agent loop: gives Claude the tools above, lets it
                     decide which to call and in what order, and lets it keep
                     calling tools until it's confident enough to conclude
```

The agent is given six tools:

| Tool | Purpose |
|---|---|
| `get_recent_logs` | Pull the latest N pipeline events |
| `get_failed_runs` | Pull only the failures |
| `get_run_history` | Full history for one step (extract/transform/load) |
| `summarize_failures` | Failure counts + unique error messages per step |
| `retry_pipeline_step` | **Action:** actually re-runs a step for real |
| `send_alert` | **Action:** writes an escalation entry for a human to review |

Claude is not told which tool to call when — it decides for itself based on what it finds, in a loop, until it has enough information to reach a conclusion and act on it.

## Example output

Given a batch of failures across all three pipeline steps, the agent has correctly:
- Identified that repeated "connection timeout" errors that succeeded on the very next run were **transient**, and retried them itself
- Identified that a data-quality error affecting an identical row count (14 rows) across multiple independent runs was **not random noise**, but a systemic upstream data problem — and escalated it with a specific root-cause hypothesis
- Distinguished a one-off race condition from a recurring schema mismatch, recommending different remediation for each

## Setup

```bash
pip install anthropic
export ANTHROPIC_API_KEY="your-key-here"
```

Generate some pipeline history:
```bash
for i in $(seq 1 30); do python run_pipeline.py; done
```

Run the agent:
```bash
python agent.py
```

Check what it decided:
```bash
cat alerts.jsonl        # issues it escalated to a human
cat pipeline_logs.jsonl # full run history, including its retries
```

## Design notes / possible extensions

- **Why tool use instead of one big prompt?** Giving the agent narrow, well-scoped tools (rather than dumping the whole log file into the prompt) keeps it focused, lets it request only the data it decides it needs, and mirrors how a real production agent would be integrated with existing systems.
- **Guardrails:** the system prompt explicitly tells the agent *not* to retry data-quality issues, since a retry can't fix bad source data — this is the kind of domain judgment that has to be encoded somewhere, either in the prompt or in the tool descriptions themselves.
- **Possible next steps:** run this on a schedule (cron / Airflow), add a Slack/email tool instead of a local alert file, or add a second agent pass that reviews whether escalated issues were actually resolved.
