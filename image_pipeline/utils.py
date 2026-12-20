"""Small deterministic helpers shared by every subsystem."""
import hashlib
import re
import time
import unicodedata
import uuid


def clamp(value, low, high):
    return max(low, min(high, value))


def slugify(text, max_length=64):
    normalized = unicodedata.normalize("NFKD", str(text))
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return (slug or "untitled")[:max_length].strip("-") or "untitled"


def stable_hash(text, length=16):
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()[:length]


def deterministic_seed(*parts):
    digest = hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def new_id(prefix="img"):
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def chunked(items, size):
    if size <= 0:
        raise ValueError("size must be positive")
    items = list(items)
    return [items[i:i + size] for i in range(0, len(items), size)]


def dedupe_preserve_order(items):
    seen, out = set(), []
    for item in items:
        key = item.lower() if isinstance(item, str) else item
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def human_bytes(num):
    value = float(num)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if abs(value) < 1024 or unit == "GiB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024


def escape_xml(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;").replace("'", "&apos;"))


def lerp(a, b, t):
    return a + (b - a) * clamp(t, 0.0, 1.0)


def parse_bool(value, default=False):
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}
