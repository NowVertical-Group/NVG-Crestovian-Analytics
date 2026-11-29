import re
from typing import Any

_SECRET_KEY = re.compile(r"password|passwd|secret|token|api.?key|authorization|credential", re.I)
_URL_AUTH = re.compile(r"(https?://)[^/@\s]+:[^/@\s]+@", re.I)
_ASSIGNMENT = re.compile(r"((?:password|secret|token|api[_-]?key|authorization)\s*[=:]\s*)[^\s,;]+", re.I)
_BEARER = re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]+", re.I)


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): "[REDACTED]" if _SECRET_KEY.search(str(key)) else redact(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(item) for item in value]
    if isinstance(value, str):
        value = _URL_AUTH.sub(r"\1[REDACTED]@", value)
        value = _BEARER.sub("Bearer [REDACTED]", value)
        return _ASSIGNMENT.sub(r"\1[REDACTED]", value)
    return value
