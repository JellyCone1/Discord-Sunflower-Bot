import re
import unicodedata

MULTIPLIERS = {1: 1.0, 2: 1.5, 3: 1.5, 42: 2.0, 43: 2.5}
BASE_POINTS = 100
PENALTIES = {"hints": -10, "rvl": -50, "gu": -30, "to": -25, "skipped": -20, "miss": -15}


def normalize_text(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = s.casefold()
    s = re.sub(r"\s+", "", s)
    return s


def score(difficulty: int, result: dict[str, int]) -> float:
    """Skipping replaces the entire score, including any earlier penalties."""
    multiplier = MULTIPLIERS.get(difficulty, 0)
    if result.get("skipped"):
        return PENALTIES["skipped"] * multiplier
    penalty = sum(result.get(key, 0) * cost for key, cost in PENALTIES.items())
    return (BASE_POINTS + penalty) * multiplier
