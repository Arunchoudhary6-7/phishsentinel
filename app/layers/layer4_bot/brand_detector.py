import json
import re
from pathlib import Path


BRAND_LIST_PATH = Path(__file__).resolve().parents[3] / "data" / "brand_list.json"


def load_brands(path=BRAND_LIST_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def levenshtein(left, right):
    previous = list(range(len(right) + 1))
    for left_index, left_char in enumerate(left, start=1):
        current = [left_index]
        for right_index, right_char in enumerate(right, start=1):
            current.append(min(current[-1] + 1, previous[right_index] + 1, previous[right_index - 1] + (left_char != right_char)))
        previous = current
    return previous[-1]


def detect_brand_lookalike(domain, brands=None, max_distance=2):
    labels = [label for label in re.split(r"[.-]", domain.lower()) if label]
    brands = brands or load_brands()
    matches = [(levenshtein(label, brand), brand, label) for label in labels for brand in brands]
    matches = [match for match in matches if match[0] <= max_distance]
    if not matches:
        return None
    distance, brand, label = min(matches)
    return {"brand": brand, "label": label, "distance": distance}