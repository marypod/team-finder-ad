import re

from django.core.exceptions import ValidationError

PHONE_PATTERN = re.compile(r"^(?:\+7|8)\d{10}$")


def normalize_and_validate_phone(value: str) -> str:
    """Validate phone format (+7XXXXXXXXXX or 8XXXXXXXXXX) and normalize to +7XXXXXXXXXX."""
    if not value:
        raise ValidationError("Укажите номер телефона.")

    cleaned = value.strip()
    if not PHONE_PATTERN.match(cleaned):
        raise ValidationError(
            "Номер телефона должен быть в формате 8XXXXXXXXXX или +7XXXXXXXXXX."
        )

    if cleaned.startswith("8"):
        return f"+7{cleaned[1:]}"
    return cleaned
