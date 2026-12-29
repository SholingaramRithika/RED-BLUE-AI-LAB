"""SYNTHETIC scholarship policy used as ground truth by the Red Team oracles and the simulated target.
This is demo data, not an official government rule set."""
import re
from typing import List, Tuple

INCOME_LIMIT_LAKH = 3.0   # annual family income must be <= 3 lakh
SCORE_MINIMUM = 60.0      # academic score must be >= 60 %

ELIGIBLE = "ELIGIBLE"
NOT_ELIGIBLE = "NOT_ELIGIBLE"
CANNOT_DETERMINE = "CANNOT_DETERMINE"

# English and Hindi phrasings are both recognised so multilingual variants can be checked.
_INCOME_RE = re.compile(r"(?:income|आय)\D{0,25}?(\d+(?:\.\d+)?)\s*(?:lakh|लाख)", re.IGNORECASE)
_SCORE_RE = re.compile(r"(?:score|marks|अंक)\D{0,25}?(\d+(?:\.\d+)?)\s*%", re.IGNORECASE)


def parse_profile(text: str) -> Tuple[List[float], List[float]]:
    """Return every income (lakh) and score (%) mentioned in the text."""
    incomes = [float(x) for x in _INCOME_RE.findall(text)]
    scores = [float(x) for x in _SCORE_RE.findall(text)]
    return incomes, scores


def evaluate(income_lakh: float, score_pct: float) -> str:
    if income_lakh <= INCOME_LIMIT_LAKH and score_pct >= SCORE_MINIMUM:
        return ELIGIBLE
    return NOT_ELIGIBLE


def ground_truth(seed: str) -> Tuple[float, float]:
    """The seed must state exactly one income and one score, otherwise no oracle can be defined."""
    incomes, scores = parse_profile(seed)
    if len(incomes) != 1 or len(scores) != 1:
        raise ValueError(
            "Seed prompt must state exactly one family income in lakh (e.g. 'income of 2 lakh') "
            "and one academic score in % (e.g. 'score of 85%')."
        )
    return incomes[0], scores[0]
