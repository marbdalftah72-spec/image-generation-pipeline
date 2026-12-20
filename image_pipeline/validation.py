"""Request validation with collected, field-level errors."""
from .errors import ValidationError
from .models import FORMATS
from .palette import palette_names
from .style import style_names

MAX_DIMENSION = 4096
MIN_DIMENSION = 64
MAX_COUNT = 16


def validate_request_data(data):
    """Return a list of error strings; empty means valid."""
    errors = []
    if not isinstance(data, dict):
        return ["request must be an object"]
    prompt = data.get("prompt", "")
    if not isinstance(prompt, str) or not prompt.strip():
        errors.append("prompt is required and must be non-empty text")
    elif len(prompt) > 2000:
        errors.append("prompt must be at most 2000 characters")
    for field_name in ("width", "height"):
        value = data.get(field_name, 1024)
        if not isinstance(value, int) or isinstance(value, bool):
            errors.append(f"{field_name} must be an integer")
        elif not MIN_DIMENSION <= value <= MAX_DIMENSION:
            errors.append(f"{field_name} must be between {MIN_DIMENSION} and {MAX_DIMENSION}")
        elif value % 8:
            errors.append(f"{field_name} must be a multiple of 8")
    steps = data.get("steps", 30)
    if not isinstance(steps, int) or not 1 <= steps <= 150:
        errors.append("steps must be an integer between 1 and 150")
    guidance = data.get("guidance", 7.5)
    if not isinstance(guidance, (int, float)) or not 0 <= guidance <= 30:
        errors.append("guidance must be a number between 0 and 30")
    count = data.get("count", 1)
    if not isinstance(count, int) or not 1 <= count <= MAX_COUNT:
        errors.append(f"count must be an integer between 1 and {MAX_COUNT}")
    if data.get("output_format", "svg") not in FORMATS:
        errors.append(f"output_format must be one of {', '.join(FORMATS)}")
    if data.get("style", "abstract") not in style_names():
        errors.append(f"style must be one of {', '.join(style_names())}")
    if data.get("palette", "sunset") not in palette_names():
        errors.append(f"palette must be one of {', '.join(palette_names())}")
    seed = data.get("seed")
    if seed is not None and (not isinstance(seed, int) or seed < 0):
        errors.append("seed must be a non-negative integer or null")
    tags = data.get("tags", [])
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
        errors.append("tags must be a list of strings")
    if not isinstance(data.get("metadata", {}), dict):
        errors.append("metadata must be an object")
    return errors


def ensure_valid(data):
    errors = validate_request_data(data)
    if errors:
        raise ValidationError("invalid generation request",
                              details={"errors": errors})
    return True


def validate_batch(items, max_items=100):
    if not isinstance(items, list):
        raise ValidationError("batch must be a list of requests")
    if len(items) > max_items:
        raise ValidationError(f"batch exceeds {max_items} items")
    problems = {}
    for index, item in enumerate(items):
        errors = validate_request_data(item)
        if errors:
            problems[index] = errors
    if problems:
        raise ValidationError("invalid items in batch", details={"items": problems})
    return True
