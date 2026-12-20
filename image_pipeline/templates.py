"""Reusable prompt templates with named variables."""
import re

from .errors import ValidationError

TEMPLATES = {
    "landscape": "{subject} landscape at {time_of_day}, {mood} atmosphere, detailed, cinematic",
    "portrait": "portrait of {subject}, {lighting} lighting, {mood} expression, sharp focus",
    "poster": "bold poster about {subject}, {palette_hint} colours, strong hierarchy, print ready",
    "product": "{subject} on a clean background, studio lighting, commercial photography style",
    "abstract": "abstract composition inspired by {subject}, layered geometry, {mood} mood",
    "city": "{subject} cityscape at {time_of_day}, dramatic sky, detailed architecture",
    "nature": "{subject} in a lush forest, morning mist, serene, intricate detail",
    "cosmos": "{subject} among stars and nebula clouds, deep space, vivid, cinematic",
}

_DEFAULTS = {"time_of_day": "golden hour", "mood": "calm",
             "lighting": "soft window", "palette_hint": "warm"}


def template_names():
    return sorted(TEMPLATES)


def template_variables(name):
    if name not in TEMPLATES:
        raise ValidationError(f"unknown template: {name}",
                              details={"available": template_names()})
    return sorted(set(re.findall(r"\{(\w+)\}", TEMPLATES[name])))


def render_template(name, variables=None):
    variables = dict(variables or {})
    required = template_variables(name)
    missing = [v for v in required if v not in variables and v not in _DEFAULTS]
    if missing:
        raise ValidationError(f"missing template variables: {', '.join(missing)}")
    values = {**_DEFAULTS, **variables}
    return TEMPLATES[name].format(**values)


def describe_templates():
    return [{"name": n, "template": TEMPLATES[n],
             "variables": template_variables(n)} for n in template_names()]
