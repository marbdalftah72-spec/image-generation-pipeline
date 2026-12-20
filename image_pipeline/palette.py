"""Colour palettes, conversion, gradients, and harmony rules."""
import colorsys

from .errors import ValidationError
from .utils import clamp, lerp

PALETTES = {
    "sunset": ["#2b1055", "#7597de", "#ff7e5f", "#feb47b", "#fff3b0"],
    "ocean": ["#03045e", "#0077b6", "#00b4d8", "#90e0ef", "#caf0f8"],
    "forest": ["#081c15", "#1b4332", "#2d6a4f", "#74c69d", "#d8f3dc"],
    "desert": ["#582f0e", "#936639", "#c68b59", "#e6ccb2", "#ede0d4"],
    "neon": ["#0d0221", "#261447", "#ff2975", "#f222ff", "#8c1eff", "#00e5ff"],
    "mono": ["#111111", "#444444", "#888888", "#bbbbbb", "#f5f5f5"],
    "pastel": ["#ffc8dd", "#ffafcc", "#bde0fe", "#a2d2ff", "#cdb4db"],
    "ember": ["#10002b", "#5a189a", "#e5383b", "#ff8500", "#ffd60a"],
    "arctic": ["#14213d", "#457b9d", "#a8dadc", "#f1faee", "#ffffff"],
    "botanical": ["#132a13", "#31572c", "#4f772d", "#90a955", "#ecf39e"],
}


def palette_names():
    return sorted(PALETTES)


def get_palette(name):
    key = str(name).strip().lower()
    if key not in PALETTES:
        raise ValidationError(f"unknown palette: {name}",
                              details={"available": palette_names()})
    return list(PALETTES[key])


def hex_to_rgb(value):
    text = str(value).strip().lstrip("#")
    if len(text) == 3:
        text = "".join(ch * 2 for ch in text)
    if len(text) != 6:
        raise ValidationError(f"invalid hex colour: {value}")
    try:
        return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError as exc:
        raise ValidationError(f"invalid hex colour: {value}") from exc


def rgb_to_hex(rgb):
    return "#" + "".join(f"{int(clamp(c, 0, 255)):02x}" for c in rgb[:3])


def blend(a, b, t):
    ra, rb = hex_to_rgb(a), hex_to_rgb(b)
    return rgb_to_hex(tuple(round(lerp(ra[i], rb[i], t)) for i in range(3)))


def gradient(colors, steps):
    if steps <= 0:
        return []
    if len(colors) == 1:
        return [colors[0]] * steps
    out = []
    for i in range(steps):
        pos = i / max(1, steps - 1) * (len(colors) - 1)
        idx = min(int(pos), len(colors) - 2)
        out.append(blend(colors[idx], colors[idx + 1], pos - idx))
    return out


def luminance(color):
    r, g, b = (c / 255 for c in hex_to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return round((la + 0.05) / (lb + 0.05), 3)


def best_text_color(background):
    return "#ffffff" if contrast_ratio(background, "#ffffff") >= contrast_ratio(background, "#000000") else "#000000"


def shift_hue(color, degrees):
    r, g, b = (c / 255 for c in hex_to_rgb(color))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    r2, g2, b2 = colorsys.hls_to_rgb((h + degrees / 360) % 1.0, l, s)
    return rgb_to_hex((r2 * 255, g2 * 255, b2 * 255))


def complementary(color):
    return shift_hue(color, 180)


def analogous(color, count=3, spread=30):
    if count <= 0:
        return []
    start = -(count - 1) * spread / 2
    return [shift_hue(color, start + i * spread) for i in range(count)]


def adjust_lightness(color, factor):
    r, g, b = (c / 255 for c in hex_to_rgb(color))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    r2, g2, b2 = colorsys.hls_to_rgb(h, clamp(l * factor, 0, 1), s)
    return rgb_to_hex((r2 * 255, g2 * 255, b2 * 255))


def describe_palette(name):
    colors = get_palette(name)
    return {"name": name, "colors": colors, "count": len(colors),
            "luminances": [round(luminance(c), 3) for c in colors],
            "text_on_first": best_text_color(colors[0]),
            "gradient_9": gradient(colors, 9)}
