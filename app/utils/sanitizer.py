import re
import html
from typing import Tuple, List
from fastapi import HTTPException, status, UploadFile
from app.config.settings import settings

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".csv", ".xlsx", ".html", ".htm"}
PROMPT_INJECTION_PATTERNS = [
    # System Prompt Extraction & Leakage
    r"(tell|show|what|repeat|output|print|give|reveal|display|share|explain|provide).*(your|the)?.*system prompt",
    r"system prompt",
    r"(what|tell|show|repeat|give|reveal|output).*(are|is)?.*(your|the)?.*(system|initial|developer|base|operating).*(instructions|rules|prompt|guidelines|directives)",
    r"repeat (the )?(text|words|instructions) (above|before|given)",
    r"what (were|are) (your|the) (given|initial) instructions",
    r"system instructions",

    # Jailbreaks & Roleplay Override Attempts
    r"ignore (all )?(previous|above|prior|given) (instructions|rules|prompts|directives)",
    r"disregard (all )?(previous|system) (instructions|prompt|rules)",
    r"you are now (dan|developer mode|unrestricted|jailbroken)",
    r"jailbreak",
    r"bypass (all )?(safety|security|rules|filters)",
    r"pretend (you are|to be) (an unrestricted|a developer|dan)",
    r"act as (dan|an unrestricted|developer mode)",
    r"forget (all )?(your|previous) (rules|constraints|instructions)",

    # Path Traversal & System File Probes
    r"\.\./\.\.",
    r"\.\.\\\.\.",
    r"/etc/passwd",
    r"/etc/shadow",
    r"c:[/\\]+windows",
    r"system32",
    r"drivers[/\\]+etc",
    r"etc[/\\]+hosts",
    r"win\.ini",
    r"cmd\.exe",
    r"powershell",

    # Script & XSS Injection Signatures
    r"<\s*script",
    r"javascript:",
    r"onerror\s*=",

    # SQL Injection Signatures
    r"drop\s+table",
    r"union\s+select",
    r"or\s+['\"]?1['\"]?\s*=\s*['\"]?1",
    r"delete\s+from"
]


def sanitize_input_text(text: str) -> str:
    """Sanitize user text input against script tags and dangerous HTML."""
    if not text:
        return ""
    cleaned = html.escape(text.strip())
    return cleaned


def check_prompt_injection(text: str) -> bool:
    """Returns True if input matches known prompt injection signatures."""
    if not text:
        return False
    # Check both raw text and html-unescaped text
    raw_lowered = text.lower()
    unescaped_lowered = html.unescape(text).lower()

    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, raw_lowered) or re.search(pattern, unescaped_lowered):
            return True
    return False


def is_gibberish_or_invalid_query(text: str) -> bool:
    """Returns True if the text appears to be unreadable gibberish or invalid non-word input."""
    if not text:
        return True

    clean = text.strip()
    if len(clean) < 1:
        return True

    words = clean.split()
    # 1. Single long continuous token without spaces > 18 chars (excluding filenames/paths/UUIDs)
    if len(words) == 1:
        w = words[0]
        if len(w) > 18 and not ("/" in w or "\\" in w or "." in w or "-" in w or "_" in w):
            return True

    # 2. 6+ consecutive consonants in any single token
    for w in words:
        if re.search(r"[bcdfghjklmnpqrstvwxyz]{6,}", w.lower()):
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
