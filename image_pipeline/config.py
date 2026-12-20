"""Configuration from defaults, JSON files, and environment variables."""
import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from .errors import ConfigurationError
from .utils import parse_bool


@dataclass
class PipelineConfig:
    output_dir: str = "output"
    data_file: str = "output/pipeline.json"
    default_style: str = "abstract"
    default_palette: str = "sunset"
    default_format: str = "svg"
    default_width: int = 1024
    default_height: int = 1024
    max_count: int = 16
    max_batch: int = 100
    save_artifacts: bool = True
    include_title: bool = True
    worker_name: str = "local"

    def validate(self):
        problems = []
        if self.default_format not in ("svg", "ppm"):
            problems.append("default_format must be svg or ppm")
        if not 64 <= self.default_width <= 4096:
            problems.append("default_width out of range")
        if not 64 <= self.default_height <= 4096:
            problems.append("default_height out of range")
        if self.max_count < 1 or self.max_batch < 1:
            problems.append("limits must be positive")
        if problems:
            raise ConfigurationError("; ".join(problems))
        return self

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        allowed = {f.name for f in fields(cls)}
        unknown = set(data) - allowed
        if unknown:
            raise ConfigurationError(f"unknown config keys: {sorted(unknown)}")
        return cls(**dict(data)).validate()

    @classmethod
    def from_file(cls, path):
        path = Path(path)
        if not path.exists():
            raise ConfigurationError(f"config file not found: {path}")
        try:
            return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))
        except json.JSONDecodeError as exc:
            raise ConfigurationError(f"invalid JSON in {path}: {exc}") from exc

    @classmethod
    def from_env(cls, prefix="IMAGE_PIPELINE_", environ=None):
        environ = os.environ if environ is None else environ
        data = {}
        for f in fields(cls):
            raw = environ.get(prefix + f.name.upper())
            if raw is None:
                continue
            if f.type in ("int", int):
                try:
                    data[f.name] = int(raw)
                except ValueError as exc:
                    raise ConfigurationError(f"{f.name} must be an integer") from exc
            elif f.type in ("bool", bool):
                data[f.name] = parse_bool(raw)
            else:
                data[f.name] = raw
        return cls.from_dict(data)

    def merged(self, overrides):
        data = self.to_dict()
        data.update({k: v for k, v in dict(overrides).items() if v is not None})
        return PipelineConfig.from_dict(data)
