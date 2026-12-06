from io import BytesIO
from unittest.mock import patch

import pytest
from PIL import Image

from backend.ocr import InvalidImage, extract_text


def _png_bytes():
    image = Image.new("RGB", (4, 4), "white")
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def test_ocr_uses_requested_local_language():
    with patch("backend.ocr.pytesseract.image_to_string", return_value="sample text") as image_to_string:
        assert extract_text(_png_bytes(), "kn") == "sample text"

    assert image_to_string.call_args.kwargs["lang"] == "kan"


def test_ocr_enhances_small_screenshots_before_recognition():
    with patch("backend.ocr.pytesseract.image_to_string", return_value="sample text") as image_to_string:
        extract_text(_png_bytes())

    processed_image = image_to_string.call_args.args[0]
    assert processed_image.mode == "L"
    assert processed_image.size == (8, 8)


def test_ocr_rejects_non_image_bytes():
    with pytest.raises(InvalidImage):
        extract_text(b"not an image")
