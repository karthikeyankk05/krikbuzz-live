import json
import re


def numbers(value: object) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", value if isinstance(value, str) else json.dumps(value)))


def numbers_are_grounded(text: str, facts: object) -> bool:
    """A cheap check: every number in the AI's text must appear in the facts it was given."""
    return numbers(text) <= numbers(facts)
