"""
Shared utility functions.
"""


def flatten_content(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(c.get("text", "") for c in content if isinstance(c, dict))
    return str(content or "")


def format_content(text: str) -> list:
    return [{"text": text, "type": "text"}]
