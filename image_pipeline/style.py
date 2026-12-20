"""Style presets that steer composition and rendering parameters."""
from dataclasses import asdict, dataclass

from .errors import ValidationError


@dataclass(frozen=True)
class StylePreset:
    name: str
    description: str
    shape_bias: str          # circles | rects | mixed | lines | pixels
    density: float           # 0..1 element density
    saturation: float
    grain: float
    vignette: float
    line_width: float
    default_palette: str

    def to_dict(self):
        return asdict(self)


STYLES = {
    "abstract": StylePreset("abstract", "Layered geometry and gradients", "mixed", .65, .9, .05, .25, 2, "sunset"),
    "photorealistic": StylePreset("photorealistic", "Natural light, soft forms", "circles", .45, .75, .12, .35, 1, "ocean"),
    "illustration": StylePreset("illustration", "Flat colour storybook shapes", "mixed", .55, .95, .02, .1, 4, "pastel"),
    "minimal": StylePreset("minimal", "Restrained forms, negative space", "circles", .22, .6, 0, .08, 2, "mono"),
    "poster": StylePreset("poster", "Bold print shapes and hierarchy", "rects", .5, 1.0, .03, .15, 6, "ember"),
    "watercolor": StylePreset("watercolor", "Soft washes and gentle edges", "circles", .5, .7, .18, .2, 1, "pastel"),
    "pixel": StylePreset("pixel", "Crisp retro pixel blocks", "pixels", .8, .95, 0, .1, 1, "neon"),
    "geometric": StylePreset("geometric", "Precise symmetric geometry", "rects", .6, .85, 0, .12, 3, "arctic"),
    "landscape": StylePreset("landscape", "Horizon bands and distant forms", "lines", .5, .8, .06, .3, 2, "forest"),
    "cosmic": StylePreset("cosmic", "Stars, nebula blobs, deep space", "circles", .85, .9, .2, .5, 1, "neon"),
}


def style_names():
    return sorted(STYLES)


def get_style(name):
    key = str(name).strip().lower()
    if key not in STYLES:
        raise ValidationError(f"unknown style: {name}",
                              details={"available": style_names()})
    return STYLES[key]


def recommend_style(category, mood_terms=()):
    mapping = {"landscape": "landscape", "seascape": "landscape",
               "cosmos": "cosmic", "abstract": "abstract",
               "architecture": "geometric", "portrait": "illustration",
               "nature": "watercolor", "wildlife": "illustration",
               "cityscape": "poster"}
    style = mapping.get(category, "abstract")
    if "minimal" in mood_terms:
        return "minimal"
    if "dreamy" in mood_terms:
        return "watercolor"
    if "bold" in mood_terms and style == "abstract":
        return "poster"
    return style


def blend_styles(a, b, t=0.5):
    sa, sb = get_style(a), get_style(b)
    def mix(x, y):
        return round(x + (y - x) * t, 4)
    return StylePreset(
        name=f"{sa.name}+{sb.name}", description=f"Blend of {sa.name} and {sb.name}",
        shape_bias=sa.shape_bias if t < .5 else sb.shape_bias,
        density=mix(sa.density, sb.density), saturation=mix(sa.saturation, sb.saturation),
        grain=mix(sa.grain, sb.grain), vignette=mix(sa.vignette, sb.vignette),
        line_width=mix(sa.line_width, sb.line_width),
        default_palette=sa.default_palette)
