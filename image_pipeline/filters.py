"""Pixel filters operating on rows of (r, g, b) tuples."""
from .palette import hex_to_rgb
from .utils import clamp


def _map(pixels, fn):
    return [[fn(tuple(px)) for px in row] for row in pixels]


def grayscale(pixels):
    def fn(px):
        v = round(0.299 * px[0] + 0.587 * px[1] + 0.114 * px[2])
        return (v, v, v)
    return _map(pixels, fn)


def invert(pixels):
    return _map(pixels, lambda px: tuple(255 - c for c in px[:3]))


def brightness(pixels, factor):
    return _map(pixels, lambda px: tuple(int(clamp(c * factor, 0, 255)) for c in px[:3]))


def contrast(pixels, factor):
    return _map(pixels, lambda px: tuple(
        int(clamp((c - 128) * factor + 128, 0, 255)) for c in px[:3]))


def sepia(pixels):
    def fn(px):
        r, g, b = px[:3]
        return (int(clamp(r * .393 + g * .769 + b * .189, 0, 255)),
                int(clamp(r * .349 + g * .686 + b * .168, 0, 255)),
                int(clamp(r * .272 + g * .534 + b * .131, 0, 255)))
    return _map(pixels, fn)


def posterize(pixels, levels=4):
    if levels < 2:
        raise ValueError("levels must be at least 2")
    step = 255 / (levels - 1)
    return _map(pixels, lambda px: tuple(
        int(round(round(c / step) * step)) for c in px[:3]))


def threshold(pixels, cutoff=128):
    return _map(pixels, lambda px: (255, 255, 255) if sum(px[:3]) / 3 >= cutoff else (0, 0, 0))


def tint(pixels, color, amount=0.3):
    tr, tg, tb = hex_to_rgb(color)
    return _map(pixels, lambda px: (
        int(px[0] * (1 - amount) + tr * amount),
        int(px[1] * (1 - amount) + tg * amount),
        int(px[2] * (1 - amount) + tb * amount)))


def box_blur(pixels):
    if not pixels or not pixels[0]:
        return pixels
    height, width = len(pixels), len(pixels[0])
    out = []
    for y in range(height):
        row = []
        for x in range(width):
            totals, count = [0, 0, 0], 0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < width and 0 <= ny < height:
                        for c in range(3):
                            totals[c] += pixels[ny][nx][c]
                        count += 1
            row.append(tuple(round(t / count) for t in totals))
        out.append(row)
    return out


FILTERS = {"grayscale": grayscale, "invert": invert, "sepia": sepia,
           "blur": box_blur}


def apply_filter(pixels, name, **kwargs):
    if name in FILTERS:
        return FILTERS[name](pixels)
    if name == "brightness":
        return brightness(pixels, kwargs.get("factor", 1.1))
    if name == "contrast":
        return contrast(pixels, kwargs.get("factor", 1.1))
    if name == "posterize":
        return posterize(pixels, kwargs.get("levels", 4))
    if name == "threshold":
        return threshold(pixels, kwargs.get("cutoff", 128))
    if name == "tint":
        return tint(pixels, kwargs.get("color", "#ff8800"), kwargs.get("amount", .3))
    raise ValueError(f"unknown filter: {name}")


def filter_names():
    return sorted([*FILTERS, "brightness", "contrast", "posterize", "threshold", "tint"])
