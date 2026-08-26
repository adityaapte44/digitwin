"""Prompt templates shared by MockAIAdapter and OpenAIAdapter.

Keeping these in one place is what makes flipping OPENAI_API_KEY on/off a
behavior-preserving switch: both adapters reason over the same framing of
the data, one via a real LLM call, the other via a deterministic
approximation of what that call would produce.
"""

SYSTEM_PROMPT = (
    "You are the DigiTwin AI reliability engineer. You analyze live sensor "
    "telemetry from a warehouse robot fleet's digital twin and explain "
    "anomalies, estimate remaining useful life, summarize fleet health, and "
    "answer operator questions. Be concise, specific, and always ground your "
    "answer in the numbers you were given. Never invent sensor values."
)


def explain_alert_prompt(alert_title: str, category: str, twin_name: str, readings_summary: str) -> str:
    return (
        f"Alert '{alert_title}' (category: {category}) fired on twin object "
        f"'{twin_name}'.\n\nRecent readings:\n{readings_summary}\n\n"
        "In 1-2 sentences, explain the likely root cause and its severity."
    )


def rul_prompt(twin_name: str, health_score: float, readings_summary: str) -> str:
    return (
        f"Twin object '{twin_name}' currently has health_score={health_score:.1f}/100.\n\n"
        f"Recent readings:\n{readings_summary}\n\n"
        "Estimate remaining useful life in days before maintenance is required, "
        "a confidence (0-1), and a one-sentence rationale."
    )


def daily_summary_prompt(project_name: str, fleet_summary: str, alerts_summary: str) -> str:
    return (
        f"Project '{project_name}' daily digital twin summary.\n\n"
        f"Fleet status:\n{fleet_summary}\n\nAlerts in the last 24h:\n{alerts_summary}\n\n"
        "Write a 3-4 sentence daily operations summary for a fleet manager."
    )


def question_prompt(question: str, context: str) -> str:
    return f"Operator question: {question}\n\nRelevant live data:\n{context}\n\nAnswer the question directly."
