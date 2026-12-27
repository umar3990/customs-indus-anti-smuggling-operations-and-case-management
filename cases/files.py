"""Bounded private binary records for the demonstration database."""

import re
import warnings
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from django.core.exceptions import ValidationError
from PIL import Image

LIMIT = 8 * 1024 * 1024
TYPES = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".mp4": "video/mp4",
}


def mp4(data):
    offset = 0
    boxes = set()
    while offset + 8 <= len(data):
        size = int.from_bytes(data[offset : offset + 4], "big")
        box = data[offset + 4 : offset + 8]
        if offset == 0 and box != b"ftyp":
            return False
        if size == 1:
            size = int.from_bytes(data[offset + 8 : offset + 16], "big")
        if size < 9 or offset + size > len(data):
            return False
        boxes.add(box)
        offset += size
    return offset == len(data) and {b"ftyp", b"mdat", b"moov"} <= boxes and b"vide" in data


def checked(upload):
    if not upload.size or upload.size > LIMIT:
        raise ValidationError("Use a non-empty file of up to 8 MiB.")
    mime = TYPES.get(Path(upload.name).suffix.lower())
    data = upload.read()
    valid = False
    if mime == "application/pdf":
        valid = (
            data.startswith(b"%PDF-")
            and data.rstrip().endswith(b"%%EOF")
            and b"/Root" in data
            and re.search(rb"startxref\s+[0-9]+\s+%%EOF\s*$", data)
            and not re.search(rb"/(JavaScript|JS|Launch|EmbeddedFile|Encrypt)\b", data)
        )
    elif mime == "video/mp4":
        valid = mp4(data)
    elif mime:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(BytesIO(data), formats=["JPEG", "PNG"]) as image:
                    if Image.MIME[image.format] == mime and image.width * image.height <= 24000000:
                        image.verify()
                        with Image.open(BytesIO(data), formats=["JPEG", "PNG"]) as copy:
                            copy.load()
                        valid = True
        except (
            OSError,
            ValueError,
            SyntaxError,
            Image.DecompressionBombWarning,
            Image.DecompressionBombError,
        ):
            valid = False
    if not valid:
        raise ValidationError("File did not pass format checks. Use JPG, PNG, MP4 or a plain PDF.")
    return data, mime


def store(evidence, data, mime, user):
    evidence.uploader = user
    evidence.content = data
    evidence.digest = sha256(data).hexdigest()
    evidence.mime = mime
    evidence.size = len(data)
    evidence.save()
