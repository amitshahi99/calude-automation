import re
from typing import Dict

VALID_TYPES = {"bug", "code_review", "deployment", "task", "other"}
VALID_PRIORITIES = {"high", "normal", "low"}
REQUIRED_FLAGS = {"type", "title", "priority", "webhook"}


class FlagParseError(ValueError):
    pass


def parse_flags(text: str) -> Dict[str, str]:
    """Parse --key value or --key "quoted value" pairs from text."""
    # Match --key "quoted value" or --key value (stops at next -- or end)
    pattern = r'--(\w+)\s+(?:"([^"]*)"|((?:(?!--\w).)+?)(?=\s+--|$))'
    matches = re.findall(pattern, text.strip())

    flags: Dict[str, str] = {}
    for key, quoted, unquoted in matches:
        flags[key.strip()] = (quoted or unquoted).strip()

    # Validate required flags
    for required in REQUIRED_FLAGS:
        if required not in flags:
            raise FlagParseError(f"Missing required flag: --{required}")

    # Validate enum values
    if flags["type"] not in VALID_TYPES:
        raise FlagParseError(
            f"Invalid --type '{flags['type']}'. Must be one of: {', '.join(VALID_TYPES)}"
        )
    if flags["priority"] not in VALID_PRIORITIES:
        raise FlagParseError(
            f"Invalid --priority '{flags['priority']}'. Must be one of: {', '.join(VALID_PRIORITIES)}"
        )

    # Set optional flags to empty string if absent
    flags.setdefault("desc", "")
    flags.setdefault("link", "")

    return flags
