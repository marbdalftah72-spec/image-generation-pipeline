"""Domain models: requests, artifacts, jobs, and results."""
from dataclasses import asdict, dataclass, field

from .utils import deterministic_seed, new_id, now_iso, slugify, stable_hash

FORMATS = ("svg", "ppm")
ASPECTS = {"square": (1, 1), "wide": (16, 9), "portrait": (3, 4),
           "landscape": (4, 3), "banner": (21, 9), "story": (9, 16)}


@dataclass
class Dimensions:
    width: int = 1024
    height: int = 1024

    @property
    def aspect_ratio(self):
        return self.width / self.height if self.height else 0

    @property
    def megapixels(self):
        return round(self.width * self.height / 1_000_000, 3)

    @classmethod
    def from_aspect(cls, aspect, base=1024):
        if aspect not in ASPECTS:
            raise ValueError(f"unknown aspect: {aspect}")
        rw, rh = ASPECTS[aspect]
        if rw >= rh:
            return cls(base, max(64, round(base * rh / rw)))
        return cls(max(64, round(base * rw / rh)), base)

    def scaled(self, factor):
        return Dimensions(max(1, round(self.width * factor)),
                          max(1, round(self.height * factor)))

    def to_dict(self):
        return {"width": self.width, "height": self.height,
                "aspect_ratio": round(self.aspect_ratio, 4),
                "megapixels": self.megapixels}


@dataclass
class GenerationRequest:
    prompt: str
    negative_prompt: str = ""
    style: str = "abstract"
    palette: str = "sunset"
    width: int = 1024
    height: int = 1024
    seed: int | None = None
    steps: int = 30
    guidance: float = 7.5
    output_format: str = "svg"
    count: int = 1
    tags: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    id: str = field(default_factory=lambda: new_id("req"))
    created_at: str = field(default_factory=now_iso)

    def resolved_seed(self):
        if self.seed is not None:
            return int(self.seed)
        return deterministic_seed(self.prompt, self.style, self.palette,
                                  self.width, self.height)

    @property
    def dimensions(self):
        return Dimensions(self.width, self.height)

    @property
    def slug(self):
        return slugify(self.prompt)

    @property
    def fingerprint(self):
        return stable_hash(f"{self.prompt}|{self.negative_prompt}|{self.style}|"
                           f"{self.palette}|{self.width}x{self.height}|"
                           f"{self.resolved_seed()}|{self.output_format}")

    def to_dict(self):
        data = asdict(self)
        data["resolved_seed"] = self.resolved_seed()
        data["fingerprint"] = self.fingerprint
        data["slug"] = self.slug
        return data

    @classmethod
    def from_dict(cls, data):
        allowed = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in dict(data).items() if k in allowed})


@dataclass
class ImageArtifact:
    id: str
    request_id: str
    filename: str
    output_format: str
    width: int
    height: int
    seed: int
    size_bytes: int = 0
    checksum: str = ""
    path: str = ""
    created_at: str = field(default_factory=now_iso)

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        allowed = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in dict(data).items() if k in allowed})


@dataclass
class GenerationResult:
    request: GenerationRequest
    artifacts: list = field(default_factory=list)
    status: str = "completed"
    duration_ms: float = 0.0
    stages: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    id: str = field(default_factory=lambda: new_id("res"))
    created_at: str = field(default_factory=now_iso)

    @property
    def ok(self):
        return self.status == "completed" and bool(self.artifacts)

    def to_dict(self):
        return {"id": self.id, "status": self.status, "ok": self.ok,
                "duration_ms": round(self.duration_ms, 3),
                "stages": self.stages, "warnings": self.warnings,
                "created_at": self.created_at,
                "request": self.request.to_dict(),
                "artifacts": [a.to_dict() for a in self.artifacts]}


@dataclass
class Job:
    request: GenerationRequest
    priority: int = 5
    status: str = "queued"  # queued|running|completed|failed|cancelled
    attempts: int = 0
    max_attempts: int = 3
    error: str = ""
    result_id: str = ""
    id: str = field(default_factory=lambda: new_id("job"))
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def touch(self):
        self.updated_at = now_iso()

    def to_dict(self):
        data = asdict(self)
        data["request"] = self.request.to_dict()
        return data

    @classmethod
    def from_dict(cls, data):
        data = dict(data)
        request = GenerationRequest.from_dict(data.pop("request", {}))
        allowed = {f for f in cls.__dataclass_fields__} - {"request"}
        return cls(request=request,
                   **{k: v for k, v in data.items() if k in allowed})
