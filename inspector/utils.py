from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from io import BytesIO
from typing import Any, Iterable, Type, TypeVar

from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, ValidationError

from inspector.config import SUPPORTED_MIME_TYPES

T = TypeVar("T", bound=BaseModel)


class InvalidImageError(Exception):
    """Raised when an uploaded image is invalid or unsupported."""


class APIResponseError(Exception):
    """Raised when the LLM response cannot be processed."""


@dataclass
class PreparedImage:
    filename: str
    mime_type: str
    data: bytes

    @property
    def data_url(self) -> str:
        encoded = base64.b64encode(self.data).decode("utf-8")
        return f"data:{self.mime_type};base64,{encoded}"


def validate_image_bytes(data: bytes, mime_type: str, filename: str) -> PreparedImage:
    if not data:
        raise InvalidImageError(f"{filename}: empty file.")

    if mime_type not in SUPPORTED_MIME_TYPES:
        raise InvalidImageError(
            f"{filename}: unsupported format '{mime_type}'. Supported: JPG, PNG, WEBP."
        )

    try:
        with Image.open(BytesIO(data)) as img:
            img.verify()
    except (UnidentifiedImageError, OSError) as exc:
        raise InvalidImageError(f"{filename}: invalid image file.") from exc

    return PreparedImage(filename=filename, mime_type=mime_type, data=data)


def parse_json_model(raw_text: str, schema: Type[T]) -> T:
    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise APIResponseError("Model returned malformed JSON.") from exc

    try:
        return schema.model_validate(payload)
    except ValidationError as exc:
        raise APIResponseError(f"JSON validation failed: {exc}") from exc


def extract_output_text(response: Any) -> str:
    output_text = getattr(response, "output_text", "")
    if output_text:
        return output_text

    # Fallback for SDK variants that expose nested output content.
    output_items = getattr(response, "output", [])
    chunks: list[str] = []
    for item in output_items:
        for content in getattr(item, "content", []):
            text = getattr(content, "text", None)
            if text:
                chunks.append(text)

    merged = "\n".join(chunks).strip()
    if not merged:
        raise APIResponseError("Model response did not contain text output.")
    return merged


def weighted_average(values: Iterable[float]) -> float:
    vals = list(values)
    if not vals:
        return 0.0
    return sum(vals) / len(vals)
