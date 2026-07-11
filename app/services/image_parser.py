import base64
import io
import logging
import re
from functools import lru_cache

from langchain_core.messages import HumanMessage
from PIL import Image

from app.services.llm import get_chat_model

logger = logging.getLogger(__name__)

_DATA_URL_PREFIX = re.compile(r"^data:(image/[a-zA-Z0-9.+-]+);base64,", re.IGNORECASE)


def _normalize_image_payload(
    image_base64: str, media_type: str
) -> tuple[str, str]:
    """Return (media_type, raw_base64) from a raw base64 string or data URL."""
    stripped = image_base64.strip()
    match = _DATA_URL_PREFIX.match(stripped)
    if match:
        return match.group(1), stripped[match.end() :]
    return media_type, stripped


def _decode_image_bytes(image_base64: str, media_type: str) -> tuple[str, bytes]:
    resolved_media_type, raw_b64 = _normalize_image_payload(image_base64, media_type)
    try:
        image_bytes = base64.b64decode(raw_b64, validate=True)
    except Exception as exc:
        raise ValueError("diagram_image_base64 is not valid base64.") from exc
    return resolved_media_type, image_bytes


@lru_cache(maxsize=1)
def _get_ocr_engine():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR()


def _parse_with_ocr(image_bytes: bytes) -> str:
    logger.info("image-parser: using local OCR (no LLM)")
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    engine = _get_ocr_engine()
    result, _ = engine(image)

    if not result:
        raise ValueError(
            "OCR found no readable text in the image. "
            "Try a clearer diagram, or paste diagram_text manually."
        )

    # RapidOCR returns rows like [box, text, confidence]
    lines = [item[1].strip() for item in result if len(item) > 1 and item[1].strip()]
    text = "\n".join(lines).strip()
    if not text:
        raise ValueError("OCR returned empty diagram text.")

    logger.info("image-parser: OCR extracted %s characters", len(text))
    return text


def _parse_with_llm(image_bytes: bytes, media_type: str) -> str:
    chat_model = get_chat_model()
    if chat_model is None:
        raise RuntimeError("LLM image parsing unavailable (no OPENAI_API_KEY).")

    raw_b64 = base64.b64encode(image_bytes).decode("ascii")
    data_url = f"data:{media_type};base64,{raw_b64}"
    prompt = (
        "You are parsing a system architecture diagram image. "
        "Extract a concise high-level architecture description that lists "
        "components and how they connect. Prefer arrows like "
        "'Client -> API Gateway -> Service -> Database'. "
        "Do not invent components that are not visible. "
        "If the image is not an architecture diagram, say so briefly."
    )

    logger.info("image-parser: calling vision LLM to extract diagram text")
    message = HumanMessage(
        content=[
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": data_url}},
        ]
    )
    response = chat_model.invoke([message])
    text = (response.content or "").strip()
    if not text:
        raise ValueError("Vision LLM returned empty diagram text.")

    logger.info("image-parser: LLM extracted %s characters", len(text))
    return text


def parse_architecture_image(
    image_base64: str, media_type: str = "image/png"
) -> str:
    """
    Extract architecture text from an image.

    Prefer a vision LLM when OPENAI_API_KEY is set.
    Otherwise fall back to local OCR (no API key required).
    """
    resolved_media_type, image_bytes = _decode_image_bytes(image_base64, media_type)

    if get_chat_model() is not None:
        try:
            return _parse_with_llm(image_bytes, resolved_media_type)
        except Exception:
            logger.exception(
                "image-parser: vision LLM failed, falling back to local OCR"
            )

    return _parse_with_ocr(image_bytes)
