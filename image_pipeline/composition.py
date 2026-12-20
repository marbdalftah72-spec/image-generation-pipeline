"""Deterministic scene composition from a seed, style, and palette."""
import math
import random
from dataclasses import asdict, dataclass, field


@dataclass
class Shape:
    kind: str            # circle | rect | triangle | line | ring
    x: float
    y: float
    size: float
    color: str
    opacity: float = 0.85
    rotation: float = 0.0
    layer: int = 0

    def to_dict(self):
        return asdict(self)


@dataclass
class Scene:
    width: int
    height: int
    background: list
    shapes: list = field(default_factory=list)
    focal: tuple = (0.5, 0.5)
    horizon: float = 0.62
    title: str = ""

    def to_dict(self):
        return {"width": self.width, "height": self.height,
                "background": self.background, "focal": list(self.focal),
                "horizon": self.horizon, "title": self.title,
                "shapes": [s.to_dict() for s in self.shapes]}

    @property
    def shape_count(self):
        return len(self.shapes)

    def by_kind(self):
        counts = {}
        for shape in self.shapes:
            counts[shape.kind] = counts.get(shape.kind, 0) + 1
        return counts


def _kinds_for_bias(bias):
    return {"circles": ["circle", "circle", "ring"],
            "rects": ["rect", "rect", "triangle"],
            "lines": ["line", "circle", "triangle"],
            "pixels": ["rect"],
            "mixed": ["circle", "rect", "triangle", "ring"]}.get(bias, ["circle", "rect"])


def compose(width, height, colors, style, seed, title="", steps=30):
    """Build a scene. Same inputs always produce the same scene."""
    rng = random.Random(seed)
    base_count = int(14 + style.density * 46 + min(steps, 60) * 0.35)
    kinds = _kinds_for_bias(style.shape_bias)
    focal = (rng.uniform(0.32, 0.68), rng.uniform(0.3, 0.62))
    shapes = []
    # Distant layer: large soft forms.
    for i in range(max(3, base_count // 4)):
        shapes.append(Shape(
            kind=rng.choice(kinds), x=rng.random(), y=rng.random() * 0.75,
            size=rng.uniform(0.16, 0.42), color=colors[i % len(colors)],
            opacity=rng.uniform(0.18, 0.4), rotation=rng.uniform(0, 360), layer=0))
    # Mid layer.
    for i in range(base_count // 2):
        angle = rng.uniform(0, math.tau)
        radius = rng.gauss(0.22, 0.14)
        x = min(0.97, max(0.03, focal[0] + math.cos(angle) * radius))
        y = min(0.95, max(0.05, focal[1] + math.sin(angle) * radius * 0.8))
        shapes.append(Shape(
            kind=rng.choice(kinds), x=x, y=y, size=rng.uniform(0.04, 0.18),
            color=colors[rng.randrange(len(colors))],
            opacity=rng.uniform(0.45, 0.9), rotation=rng.uniform(0, 360), layer=1))
    # Foreground accents near the focal point.
    for i in range(max(3, base_count // 5)):
        shapes.append(Shape(
            kind=rng.choice(kinds),
            x=min(.96, max(.04, focal[0] + rng.gauss(0, .1))),
            y=min(.94, max(.06, focal[1] + rng.gauss(0, .1))),
            size=rng.uniform(0.02, 0.09),
            color=colors[(i + 2) % len(colors)],
            opacity=rng.uniform(0.8, 1.0), rotation=rng.uniform(0, 360), layer=2))
    if style.shape_bias == "pixels":
        shapes = [Shape("rect", round(s.x * 24) / 24, round(s.y * 24) / 24,
                        max(1 / 24, round(s.size * 24) / 24), s.color,
                        s.opacity, 0, s.layer) for s in shapes]
    shapes.sort(key=lambda s: (s.layer, -s.size))
    return Scene(width=width, height=height, background=list(colors),
                 shapes=shapes, focal=focal,
                 horizon=round(rng.uniform(0.52, 0.72), 3), title=title)


def scene_stats(scene):
    return {"shape_count": scene.shape_count, "by_kind": scene.by_kind(),
            "layers": sorted({s.layer for s in scene.shapes}),
            "focal": [round(v, 3) for v in scene.focal],
            "horizon": scene.horizon,
            "mean_opacity": round(sum(s.opacity for s in scene.shapes) /
                                  max(1, scene.shape_count), 3)}
