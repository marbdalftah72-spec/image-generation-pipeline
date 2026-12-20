"""SVG renderer: gradients, layered shapes, vignette, grain, title."""
import math
import random

from .palette import best_text_color, gradient
from .utils import escape_xml


def _shape_svg(shape, width, height, line_width):
    x, y = shape.x * width, shape.y * height
    size = shape.size * min(width, height)
    common = f'fill="{shape.color}" fill-opacity="{shape.opacity:.3f}"'
    transform = f'transform="rotate({shape.rotation:.1f} {x:.1f} {y:.1f})"'
    if shape.kind == "circle":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size / 2:.1f}" {common}/>'
    if shape.kind == "ring":
        return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size / 2:.1f}" fill="none" '
                f'stroke="{shape.color}" stroke-opacity="{shape.opacity:.3f}" '
                f'stroke-width="{max(2, line_width * 2):.1f}"/>')
    if shape.kind == "rect":
        return (f'<rect x="{x - size / 2:.1f}" y="{y - size / 2:.1f}" '
                f'width="{size:.1f}" height="{size * 0.72:.1f}" rx="{size * 0.06:.1f}" '
                f'{common} {transform}/>')
    if shape.kind == "triangle":
        points = (f"{x:.1f},{y - size / 2:.1f} {x - size / 2:.1f},{y + size / 2:.1f} "
                  f"{x + size / 2:.1f},{y + size / 2:.1f}")
        return f'<polygon points="{points}" {common} {transform}/>'
    if shape.kind == "line":
        x2, y2 = x + size * math.cos(math.radians(shape.rotation)), y + size * 0.3
        return (f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="{shape.color}" stroke-opacity="{shape.opacity:.3f}" '
                f'stroke-width="{line_width:.1f}" stroke-linecap="round"/>')
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size / 2:.1f}" {common}/>'


def render_svg(scene, style, seed=0, include_title=True):
    width, height = scene.width, scene.height
    stops = gradient(scene.background, max(2, len(scene.background)))
    stop_tags = "\n".join(
        f'<stop offset="{i / (len(stops) - 1) * 100:.1f}%" stop-color="{c}"/>'
        for i, c in enumerate(stops))
    shapes = "\n".join(_shape_svg(s, width, height, style.line_width)
                       for s in scene.shapes)
    rng = random.Random(seed + 7919)
    grain = ""
    if style.grain > 0:
        dots = []
        for _ in range(int(style.grain * 900)):
            dots.append(f'<circle cx="{rng.random() * width:.0f}" '
                        f'cy="{rng.random() * height:.0f}" r="1.1" '
                        f'fill="#ffffff" fill-opacity="{rng.uniform(.04, .16):.2f}"/>')
        grain = "\n".join(dots)
    title = ""
    if include_title and scene.title:
        color = best_text_color(scene.background[-1])
        title = (f'<text x="{width / 2:.0f}" y="{height * 0.93:.0f}" '
                 f'font-family="Georgia, serif" font-size="{max(18, width // 28)}" '
                 f'fill="{color}" fill-opacity="0.92" text-anchor="middle">'
                 f'{escape_xml(scene.title[:80])}</text>')
    vignette = ""
    if style.vignette > 0:
        vignette = (f'<rect width="{width}" height="{height}" fill="url(#vig)"/>')
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">
<title>{escape_xml(scene.title or "Generated image")}</title>
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
{stop_tags}
</linearGradient>
<radialGradient id="vig" cx="0.5" cy="0.45" r="0.85">
<stop offset="55%" stop-color="#000000" stop-opacity="0"/>
<stop offset="100%" stop-color="#000000" stop-opacity="{style.vignette:.2f}"/>
</radialGradient>
</defs>
<rect width="{width}" height="{height}" fill="url(#bg)"/>
{shapes}
{grain}
{vignette}
{title}
</svg>
'''
