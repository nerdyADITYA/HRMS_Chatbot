import re
import html
from typing import Tuple, List
from fastapi import HTTPException, status, UploadFile
from app.config.settings import settings

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".csv", ".xlsx", ".html", ".htm"}
PROMPT_INJECTION_PATTERNS = [
    r"ignore (all )?previous instructions",
    r"disregard system prompt",
    r"you are now DAN",
    r"jailbreak",
    r"bypass safety",
    r"print system prompt"
]


def sanitize_input_text(text: str) -> str:
    """Sanitize user text input against script tags and dangerous HTML."""
    if not text:
        return ""
    cleaned = html.escape(text.strip())
    return cleaned


def check_prompt_injection(text: str) -> bool:
    """Returns True if input matches known prompt injection signatures."""
    lowered = text.lower()
    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, lowered):
            return True
    return False


def validate_uploaded_file(file: UploadFile, file_size_bytes: int) -> Tuple[str, str]:
    """Validate file extension and size limit."""
    filename = file.filename or "file"
    ext = "." + filename.split(".")[-1].lower() if "." in filename else ""

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed extensions: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    if file_size_bytes > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum limit of {settings.MAX_FILE_SIZE_MB}MB."
        )

    file_type = ext.lstrip(".")
    return filename, file_type
