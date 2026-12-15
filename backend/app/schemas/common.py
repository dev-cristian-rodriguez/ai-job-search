import re
from typing import Annotated

from pydantic import AfterValidator, BeforeValidator


def _clean_tags(value: object) -> object:
    """Tech stack tags: lowercase, trimmed, unique, order kept. Accepts a list or a comma-separated string."""
    if value is None:
        return []
    if isinstance(value, str):
        value = value.split(",")
    if not isinstance(value, list):
        return value
    seen: list[str] = []
    for item in value:
        tag = re.sub(r"\s+", " ", str(item)).strip().lower()
        if tag and tag not in seen:
            seen.append(tag)
    return seen


def _clean_country(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    return value.upper() if len(value) == 2 else value


def _clean_currency(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip().upper()
    return value or None


Tags = Annotated[list[str], BeforeValidator(_clean_tags)]
Country = Annotated[str | None, AfterValidator(_clean_country)]
Currency = Annotated[str | None, AfterValidator(_clean_currency)]
