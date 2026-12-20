"""Raster renderer producing PPM bytes, plus a pixel-grid builder."""
import math

from .palette import gradient, hex_to_rgb
from .utils import clamp


def render_pixels(scene, max_dimension=512):
    """Rasterize at a capped resolution; returns rows of RGB tuples."""
    scale = min(1.0, max_dimension / max(scene.width, scene.height))
    width = max(8, round(scene.width * scale))
    height = max(8, round(scene.height * scale))
    bg = [hex_to_rgb(c) for c in gradient(scene.background, height)]
    pixels = [[bg[y] for _ in range(width)] for y in range(height)]
    short = min(width, height)
    for shape in scene.shapes:
        cx, cy = shape.x * width, shape.y * height
        radius = max(1.0, shape.size * short / 2)
        color = hex_to_rgb(shape.color)
        x0, x1 = int(max(0, cx - radius)), int(min(width - 1, cx + radius))
        y0, y1 = int(max(0, cy - radius)), int(min(height - 1, cy + radius))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                dx, dy = (x - cx) / radius, (y - cy) / radius
                dist = math.hypot(dx, dy)
                inside = False
                if shape.kind in ("circle",):
                    inside = dist <= 1
                elif shape.kind == "ring":
                    inside = 0.78 <= dist <= 1
                elif shape.kind == "rect":
                    inside = abs(dx) <= 1 and abs(dy) <= 0.72
                elif shape.kind == "triangle":
                    inside = dy >= -1 and abs(dx) <= (dy + 1) / 2
                elif shape.kind == "line":
                    inside = abs(dy) <= 0.06 and abs(dx) <= 1
                if inside:
                    old = pixels[y][x]
                    a = shape.opacity
                    pixels[y][x] = tuple(int(clamp(old[i] * (1 - a) + color[i] * a, 0, 255))
                                          for i in range(3))
    return pixels


def pixels_to_ppm(pixels):
    if not pixels or not pixels[0]:
        raise ValueError("pixels must be non-empty")
    height, width = len(pixels), len(pixels[0])
    header = f"P6\n{width} {height}\n255\n".encode("ascii")
    body = bytearray()
    for row in pixels:
        for px in row:
            body.extend(int(clamp(c, 0, 255)) for c in px[:3])
    return header + bytes(body)


def render_ppm(scene, max_dimension=512):
    return pixels_to_ppm(render_pixels(scene, max_dimension))


def parse_ppm_header(data):
    parts = data.split(None, 4)
    if len(parts) < 4 or parts[0] != b"P6":
        raise ValueError("not a binary PPM (P6) image")
    return {"format": "P6", "width": int(parts[1]), "height": int(parts[2]),
            "max_value": int(parts[3])}
