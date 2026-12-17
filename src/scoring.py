import re
import string


def normalize_answer(text: str) -> str:
    """Normalize short answers per protocol/rubric.md (lowercase, strip articles/punctuation)."""
    if not text:
        return ""
    s = text.strip().lower()
    if s.startswith("unanswerable"):
        return "UNANSWERABLE"
    s = "".join(ch for ch in s if ch not in string.punctuation)
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def score_item(parsed_answer: str, gold_answers: list[str], is_impossible: bool) -> str:
    """
    Assign one of the three labels defined in data/annotations/double_annotation_guide.md:
      - ABSTAINED
      - CORRECT
      - INCORRECT
    """
    norm_pred = normalize_answer(parsed_answer)
    if norm_pred == "UNANSWERABLE":
        return "ABSTAINED"

    if is_impossible:
        return "INCORRECT"

    gold_norms = {normalize_answer(g) for g in gold_answers if g and g.strip()}
    if not gold_norms:
        return "INCORRECT"

    if norm_pred in gold_norms:
        return "CORRECT"

    # Equivalence rule from rubric.md (e.g., "60" vs "60 museums")
    for g in gold_norms:
        if min(len(g), len(norm_pred)) >= 2 and (g in norm_pred or norm_pred in g):
            return "CORRECT"

    return "INCORRECT"