"""
Pipeline Guardian - The AI Agent
-----------------------------------
Claude investigates pipeline failures using read tools, then can
take real action: retry a step, or send an alert for human escalation.
"""

import json
import anthropic
from agent_tools import (
    get_recent_logs, get_failed_runs, get_run_history,
    summarize_failures, retry_pipeline_step, send_alert
)

client = anthropic.Anthropic()

TOOLS = [
    {
        "name": "get_recent_logs",
        "description": "Get the most recent pipeline log entries.",
        "input_schema": {
            "type": "object",
            "properties": {"limit": {"type": "integer"}},
            "required": []
        }
    },
    {
        "name": "get_failed_runs",
        "description": "Get all log entries where a pipeline step failed.",
        "input_schema": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "get_run_history",
        "description": "Get history for one pipeline step: extract, transform, or load.",
        "input_schema": {
            "type": "object",
            "properties": {"step_name": {"type": "string"}},
            "required": ["step_name"]
        }
    },
    {
        "name": "summarize_failures",
        "description": "Get a summary count of failures per step with error messages.",
        "input_schema": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "retry_pipeline_step",
        "description": "Re-run one pipeline step for real. Use for transient issues only.",
        "input_schema": {
            "type": "object",
            "properties": {"step_name": {"type": "string"}},
            "required": ["step_name"]
        }
    },
    {
        "name": "send_alert",
        "description": "Escalate to a human. Use for persistent data or schema issues.",
        "input_schema": {
            "type": "object",
            "properties": {"message": {"type": "string"}},
            "required": ["message"]
        }
    },
]

TOOL_FUNCTIONS = {
    "get_recent_logs": lambda limit=10: get_recent_logs(limit),
    "get_failed_runs": lambda: get_failed_runs(),
    "get_run_history": lambda step_name: get_run_history(step_name),
    "summarize_failures": lambda: summarize_failures(),
    "retry_pipeline_step": lambda step_name: retry_pipeline_step(step_name),
    "send_alert": lambda message: send_alert(message),
}

SYSTEM_PROMPT = """You are Pipeline Guardian, an autonomous AI agent that monitors a data pipeline.

Your job:
1. Investigate recent failures using the read tools
2. Decide, for each issue, whether it is transient (worth retrying) or persistent (needs escalation)
3. Take real action: call retry_pipeline_step for transient issues, or send_alert for persistent ones
4. Conclude with a short final report of what you found and what actions you took

Be decisive: investigate enough to be confident, then act."""


def run_agent(user_request):
    messages = [{"role": "user", "content": user_request}]

    while True:
        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=3000,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        for block in response.content:
            if block.type == "text":
                print("\n[Claude]:", block.text)

        if response.stop_reason != "tool_use":
            break

        messages.append({"role": "assistant", "content": response.content})
        tool_results = []

        for block in response.content:
            if block.type == "tool_use":
                tool_name = block.name
                tool_input = block.input
                print(f"\n[Tool call]: {tool_name}({tool_input})")

                func = TOOL_FUNCTIONS[tool_name]
                result = func(**tool_input)
                print(f"[Tool result]: {result}")

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result, default=str),
                })

        messages.append({"role": "user", "content": tool_results})


if __name__ == "__main__":
    run_agent("Investigate the pipeline's recent history. For each issue, decide to retry or escalate, take that action, then give a final report.")
