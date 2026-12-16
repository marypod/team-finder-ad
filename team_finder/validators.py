from urllib.parse import urlparse

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator


def validate_github_url(value: str) -> str:
    """Ensure an optional URL is a valid HTTP(S) link pointing to github.com."""
    if not value:
        return value

    value = value.strip()
    URLValidator(schemes=["http", "https"])(value)

    parsed = urlparse(value)
    host = (parsed.hostname or "").lower()
    if host not in {"github.com", "www.github.com"}:
        raise ValidationError("Ссылка должна вести на github.com.")

    return value
