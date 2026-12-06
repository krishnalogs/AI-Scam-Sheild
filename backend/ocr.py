from io import BytesIO
import math
import os
import shutil
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
import pytesseract

if os.name == "nt" and not shutil.which("tesseract"):
    installed_tesseract = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if installed_tesseract.is_file():
        pytesseract.pytesseract.tesseract_cmd = str(installed_tesseract)

MAX_IMAGE_PIXELS = 20_000_000
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
OCR_LANGUAGES = {"en": "eng", "hi": "hin", "kn": "kan", "hinglish": "eng"}


class OCRUnavailable(Exception):
    pass


class InvalidImage(Exception):
    pass


def extract_text(image_bytes: bytes, lang: str = "en") -> str:
    try:
        image = Image.open(BytesIO(image_bytes))
        if image.format not in {"PNG", "JPEG", "WEBP"}:
            raise InvalidImage("Upload a PNG, JPEG, or WEBP image.")
        if image.width * image.height > MAX_IMAGE_PIXELS:
            raise InvalidImage("Image dimensions exceed the local processing limit.")
        image = ImageOps.autocontrast(ImageOps.grayscale(image.convert("RGB")))
        scale = min(2.0, math.sqrt(MAX_IMAGE_PIXELS / (image.width * image.height)))
        if scale > 1:
            image = image.resize(
                (max(1, int(image.width * scale)), max(1, int(image.height * scale))),
                Image.Resampling.LANCZOS,
            )
        try:
            return pytesseract.image_to_string(image, lang=OCR_LANGUAGES.get(lang, "eng")).strip()
        except pytesseract.TesseractNotFoundError as error:
            raise OCRUnavailable("Install the local Tesseract OCR engine to analyze screenshots.") from error
        except pytesseract.TesseractError as error:
            raise OCRUnavailable("The required local OCR language data is not installed.") from error
    except InvalidImage:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise InvalidImage("The uploaded file is not a supported image.") from error
