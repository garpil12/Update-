import re
from typing import Callable

PATTERNS = {
    "emoji": re.compile(
        "["
        "\U0001f600-\U0001f64f"  # emoticons
        "\U0001f300-\U0001f5ff"  # symbols & pictographs
        "\U0001f680-\U0001f6ff"  # transport & map symbols
        "\U0001f1e0-\U0001f1ff"  # flags
        "\U00002702-\U000027b0"  # misc symbols
        "\U000024c2-\U0001f251"  # enclosed characters
        "]+",
        re.UNICODE,
    ),
    "nonascii": re.compile(r"[^\x00-\x7F\n]"),
    "repeat_space": re.compile(r"^(\w \b)+\w$"),
    "fullcaps": re.compile(r"^[A-Z\s]+$"),
    "nonspace": re.compile(r"\w{10,}"),
    "repeat_char": re.compile(r"([a-zA-Z])\1{1,}"),
    "number_in_mid": re.compile(r"[a-zA-Z]+\d+[a-zA-Z]+"),
    "vertical_text": re.compile(r"^([A-Za-z]\n){2,}[A-Za-z]$"),
    "flex_spaced": re.compile(r"^(\S\s+){2,}\S+(\s+\S+)*$"),
    "start_nonletter": re.compile(r"^[^a-zA-Z]"),
}


def remove_emoji(text: str) -> str:
    return PATTERNS["emoji"].sub("", text)


def count_emojis(text: str) -> int:
    return len(PATTERNS["emoji"].findall(text))


def has_pattern(name: str, text: str) -> bool:
    return bool(PATTERNS[name].search(text))


def is_entity(message) -> bool:
    return bool(
        (message.text and message.entities)
        or (message.caption and message.caption_entities)
    )


def gibberish(message) -> bool:
    text = (message.text or message.caption or "").strip()
    if len(text) < 4:
        return True

    checks: list[Callable[[], bool]] = [
        lambda: has_pattern("start_nonletter", text),
        lambda: has_pattern("flex_spaced", text),
        lambda: "\n" in text,
        lambda: has_pattern("fullcaps", text),
        lambda: has_pattern("number_in_mid", text),
        lambda: is_entity(message),
        lambda: has_pattern("nonspace", text),
        lambda: count_emojis(text) > 1,
        lambda: has_pattern("repeat_space", text),
        lambda: has_pattern("repeat_char", text),
        lambda: has_pattern("nonascii", remove_emoji(text)),
        lambda: bool(message.forward_from or message.forward_from_chat),
    ]

    return any(check() for check in checks)
