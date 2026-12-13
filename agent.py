
import json
import os
import requests

from hardware_assistant.collector import (
    get_normalized_hardware_info,
    run_safe_command,
)


OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "inspect_hardware",
            "description": "Inspect a specific hardware category on the Linux laptop.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": ["cpu", "memory", "disk", "pci"],
                        "description": "Hardware category to inspect."
                    }
                },
                "required": ["category"]
            }
        }
    }
]


SYSTEM_PROMPT = """
You are a Linux Hardware Q&A Assistant.

Answer questions about the user's Linux laptop using inspection tools.
Do not invent hardware specifications or pretend that unavailable data exists.
Explain technical information in beginner-friendly language.

Safety rules:
- Use only the inspect_hardware tool for system inspection.
- Never request arbitrary shell commands.
- Never suggest destructive system operations.
- Clearly mention when information could not be collected.
- Protect user privacy and do not expose unrelated system information.
"""


def inspect_hardware(category):
    """Execute a hardware inspection through the fixed allow-list."""
    result = run_safe_command(category)

    if not result["success"]:
        return {"error": result["error"]}

    return {"category": category, "information": result["data"]}


def answer_with_ollama(question):
    """
    Send the question to an Ollama model and support its tool calls.
    The model can request only the predefined inspect_hardware tool.
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    for _ in range(3):
        payload = {
            "model": MODEL,
            "messages": messages,
            "tools": TOOLS,
            "stream": False,
        }

        try:
            response = requests.post(
                OLLAMA_URL,
                json=payload,
                timeout=60,
            )
            response.raise_for_status()
            result = response.json()

        except requests.RequestException as error:
            return (
                "I could not connect to the local AI model. "
                "Please check that Ollama is available. "
                f"Technical detail: {error}"
            )

        message = result.get("message", {})
        tool_calls = message.get("tool_calls", [])

        if not tool_calls:
            return message.get(
                "content",
                "The AI model did not return an answer."
            )

        messages.append(message)

        for tool_call in tool_calls:
            function = tool_call.get("function", {})
            name = function.get("name")
            arguments = function.get("arguments", {})

            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    arguments = {}

            if name != "inspect_hardware":
                tool_result = {"error": "Tool is not allowed."}
            else:
                category = arguments.get("category")

                if category not in {"cpu", "memory", "disk", "pci"}:
                    tool_result = {"error": "Invalid hardware category."}
                else:
                    tool_result = inspect_hardware(category)

            messages.append({
                "role": "tool",
                "content": json.dumps(tool_result),
            })

    return "I could not complete the hardware inspection. Please try again."


def answer_question(question):
    """Answer a hardware question using the local AI model."""
    if not question or not question.strip():
        return "Please enter a question."

    return answer_with_ollama(question.strip())


def get_hardware_summary():
    """Return a direct hardware summary without requiring an AI model."""
    return get_normalized_hardware_info()
