from io import BytesIO

from PIL import Image, UnidentifiedImageError
import pytesseract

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
        image = image.convert("RGB")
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
