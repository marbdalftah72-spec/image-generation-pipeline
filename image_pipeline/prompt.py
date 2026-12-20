"""Prompt parsing: weights, tags, negatives, quality hints, expansion."""
import re
from dataclasses import dataclass, field

from .utils import dedupe_preserve_order

STOPWORDS = {"a", "an", "the", "of", "in", "on", "with", "and", "at", "to", "for"}
QUALITY_TERMS = {"detailed", "cinematic", "sharp", "vivid", "masterpiece",
                 "photorealistic", "high", "quality", "intricate", "dramatic"}
MOOD_TERMS = {"calm", "dark", "bright", "moody", "serene", "chaotic", "warm",
              "cold", "dreamy", "bold", "minimal", "lush"}
SUBJECT_HINTS = {"landscape": "landscape", "mountain": "landscape",
                 "ocean": "seascape", "sea": "seascape", "city": "cityscape",
                 "portrait": "portrait", "face": "portrait",
                 "forest": "nature", "flower": "nature", "animal": "wildlife",
                 "cat": "wildlife", "dog": "wildlife", "space": "cosmos",
                 "galaxy": "cosmos", "building": "architecture",
                 "abstract": "abstract", "pattern": "abstract"}


@dataclass
class ParsedPrompt:
    raw: str
    clean: str
    tokens: list = field(default_factory=list)
    keywords: list = field(default_factory=list)
    weights: dict = field(default_factory=dict)
    tags: list = field(default_factory=list)
    quality_terms: list = field(default_factory=list)
    mood_terms: list = field(default_factory=list)
    category: str = "general"
    negative_terms: list = field(default_factory=list)

    @property
    def token_count(self):
        return len(self.tokens)

    @property
    def richness(self):
        score = len(self.keywords) + 2 * len(self.quality_terms) + len(self.mood_terms)
        return min(100, score * 5)

    def to_dict(self):
        return {"raw": self.raw, "clean": self.clean, "tokens": self.tokens,
                "keywords": self.keywords, "weights": self.weights,
                "tags": self.tags, "quality_terms": self.quality_terms,
                "mood_terms": self.mood_terms, "category": self.category,
                "negative_terms": self.negative_terms,
                "token_count": self.token_count, "richness": self.richness}


def parse_prompt(prompt, negative_prompt=""):
    raw = str(prompt or "")
    tags = re.findall(r"#([A-Za-z0-9_-]+)", raw)
    weights = {}
    for term, weight in re.findall(r"\(([A-Za-z][A-Za-z -]*?):([0-9.]+)\)", raw):
        try:
            weights[term.strip().lower()] = float(weight)
        except ValueError:
            continue
    clean = re.sub(r"\(([^:()]+):[0-9.]+\)", r"\1", raw)
    clean = re.sub(r"#[A-Za-z0-9_-]+", "", clean)
    clean = re.sub(r"\s+", " ", clean).strip(" ,")
    tokens = re.findall(r"[A-Za-z][A-Za-z'-]*", clean.lower())
    keywords = dedupe_preserve_order([t for t in tokens if t not in STOPWORDS])
    category = "general"
    for token in tokens:
        if token in SUBJECT_HINTS:
            category = SUBJECT_HINTS[token]
            break
    negative = dedupe_preserve_order(
        re.findall(r"[A-Za-z][A-Za-z'-]*", str(negative_prompt or "").lower()))
    return ParsedPrompt(
        raw=raw, clean=clean, tokens=tokens, keywords=keywords,
        weights=weights, tags=dedupe_preserve_order([t.lower() for t in tags]),
        quality_terms=[t for t in keywords if t in QUALITY_TERMS],
        mood_terms=[t for t in keywords if t in MOOD_TERMS],
        category=category, negative_terms=negative)


def expand_prompt(prompt, style="abstract"):
    parsed = parse_prompt(prompt)
    additions = {
        "photorealistic": "natural light, sharp focus, realistic texture",
        "illustration": "clean line work, flat colour, storybook composition",
        "abstract": "layered geometry, flowing gradients, balanced negative space",
        "minimal": "generous negative space, restrained palette, simple forms",
        "poster": "bold shapes, strong hierarchy, print-ready contrast",
        "watercolor": "soft washes, paper texture, gentle edges",
        "pixel": "crisp pixels, limited palette, retro game composition",
        "geometric": "precise shapes, symmetry, mathematical rhythm",
    }
    extra = additions.get(str(style).lower(), additions["abstract"])
    if extra.split(",")[0] in parsed.clean.lower():
        return parsed.clean
    return f"{parsed.clean}, {extra}" if parsed.clean else extra


def prompt_warnings(prompt, negative_prompt=""):
    parsed = parse_prompt(prompt, negative_prompt)
    warnings = []
    if parsed.token_count < 3:
        warnings.append("prompt is very short; add subject, setting, and mood")
    if parsed.token_count > 120:
        warnings.append("prompt is long; later terms may be diluted")
    overlap = sorted(set(parsed.keywords) & set(parsed.negative_terms))
    if overlap:
        warnings.append(f"terms appear in both prompt and negative prompt: {', '.join(overlap)}")
    if not parsed.quality_terms:
        warnings.append("no quality terms detected")
    if not parsed.mood_terms:
        warnings.append("no mood terms detected")
    return warnings


def merge_prompts(*prompts):
    parts = []
    for prompt in prompts:
        clean = parse_prompt(prompt).clean
        if clean:
            parts.append(clean)
    return ", ".join(dedupe_preserve_order(parts))
