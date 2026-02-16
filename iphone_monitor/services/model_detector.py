import re


RUSSIAN_MAP = {
    "айфон": "iphone",
    "про": "pro",
    "макс": "max",
    "плюс": "plus",
    "мини": "mini",
}

STORAGE_PATTERN = re.compile(r"(\d+)\s*(?:gb|гб|tb|тб)", re.IGNORECASE)

MODEL_PATTERN = re.compile(
    r"(?:iphone|айфон)\s*(\d{2})\s*(pro\s*max|pm|про\s*макс|pro|про|plus|плюс|mini|мини)?",
    re.IGNORECASE,
)

VALID_MODELS = {11, 12, 13, 14, 15, 16, 17}

VARIANT_MAP = {
    "pro max": "Pro Max",
    "pm": "Pro Max",
    "про макс": "Pro Max",
    "pro": "Pro",
    "про": "Pro",
    "plus": "Plus",
    "плюс": "Plus",
    "mini": "Mini",
    "мини": "Mini",
}


def detect(title: str) -> tuple[str | None, str | None]:
    model = _detect_model(title)
    storage = _detect_storage(title)
    return model, storage


def _detect_model(title: str) -> str | None:
    match = MODEL_PATTERN.search(title)
    if not match:
        return None

    number = int(match.group(1))
    if number not in VALID_MODELS:
        return None

    variant_raw = match.group(2)
    if variant_raw:
        variant_key = variant_raw.strip().lower()
        # Normalize spaces for multi-word variants
        variant_key = re.sub(r"\s+", " ", variant_key)
        variant = VARIANT_MAP.get(variant_key)
        if variant:
            return f"iPhone {number} {variant}"

    return f"iPhone {number}"


def _detect_storage(title: str) -> str | None:
    match = STORAGE_PATTERN.search(title)
    if not match:
        return None

    size = int(match.group(0).upper().replace(" ", "").replace("ГБ", "GB").replace("ТБ", "TB")[:1])
    # Re-extract properly
    raw = match.group(0).strip()
    num = int(match.group(1))

    if re.search(r"tb|тб", raw, re.IGNORECASE):
        return f"{num}TB"
    return f"{num}GB"
