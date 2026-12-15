import re
import unicodedata


def _norm(value: str | None) -> str:
    if not value:
        return ""
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def compute_dedupe_key(company: str, title: str, country: str | None) -> str:
    """Same company + title + country = same job, whichever board or alert it came from.

    'ACME, Inc.' / 'Sr. Backend Engineer' / 'co'  ->  'acme inc|sr backend engineer|co'
    """
    return "|".join((_norm(company), _norm(title), _norm(country)))
