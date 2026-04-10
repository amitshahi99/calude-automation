import re
from typing import Dict

VALID_TYPES = {"bug", "code_review", "deployment", "task", "other"}
VALID_PRIORITIES = {"high", "normal", "low"}
REQUIRED_FLAGS = ("type", "title", "priority", "webhook")


class FlagParseError(ValueError):
    pass


def parse_flags(text: str) -> Dict[str, str]:
    """Parse --key value or --key "quoted value" pairs from text."""
    # Match --key "quoted value" or --key value (stops at next -- or end)
    pattern = r'--(\w+)\s+(?:"([^"]*)"|((?:(?!--\w).)+?)(?=\s+--|$))'
    matches = re.findall(pattern, text.strip())

    flags: Dict[str, str] = {}
    for key, quoted, unquoted in matches:
        k = key.strip()
        if k in flags:
            raise FlagParseError(f"Duplicate flag: --{k}")
        flags[k] = (quoted or unquoted).strip()

    # Validate required flags
    for required in REQUIRED_FLAGS:
        if required not in flags:
            raise FlagParseError(f"Missing required flag: --{required}")

    # Validate title is non-empty
    if not flags.get("title", "").strip():
        raise FlagParseError("--title must not be empty")

    # Validate enum values
    if flags["type"] not in VALID_TYPES:
        raise FlagParseError(
            f"Invalid --type '{flags['type']}'. Must be one of: {', '.join(VALID_TYPES)}"
        )
    if flags["priority"] not in VALID_PRIORITIES:
        raise FlagParseError(
            f"Invalid --priority '{flags['priority']}'. Must be one of: {', '.join(VALID_PRIORITIES)}"
        )

    # Validate webhook is a valid URL
    if not flags["webhook"].startswith(("http://", "https://")):
        raise FlagParseError("--webhook must be a valid URL starting with http:// or https://")

    # Set optional flags to empty string if absent
    flags.setdefault("desc", "")
    flags.setdefault("link", "")

    return flags
