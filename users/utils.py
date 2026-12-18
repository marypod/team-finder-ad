from io import BytesIO
import random
from uuid import uuid4

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

from team_finder.constants import AVATAR_COLORS, AVATAR_LETTER_SIZE, AVATAR_SIZE


def _load_avatar_font(size: int) -> ImageFont.ImageFont:
    font_path = (
        settings.BASE_DIR
        / "static"
        / "fonts"
        / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
    )
    if font_path.exists():
        try:
            return ImageFont.truetype(str(font_path), size)
        except OSError:
            pass
    return ImageFont.load_default()


def generate_avatar_file(name: str, email: str = "") -> ContentFile:
    """Generate a solid-color PNG avatar containing the user's initial letter."""
    source = (name or email or "U").strip()
    letter = source[0].upper() if source else "U"
    bg_color = random.choice(AVATAR_COLORS)

    image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), color=bg_color)
    draw = ImageDraw.Draw(image)
    font = _load_avatar_font(AVATAR_LETTER_SIZE)

    bbox = draw.textbbox((0, 0), letter, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    x = (AVATAR_SIZE - text_width) / 2 - bbox[0]
    y = (AVATAR_SIZE - text_height) / 2 - bbox[1]

    draw.text((x, y), letter, fill="#FFFFFF", font=font)

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"avatar_{uuid4().hex}.png")
