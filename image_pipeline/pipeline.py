"""The generation pipeline: parse -> style -> compose -> render -> persist."""
import hashlib
import time
from pathlib import Path

from .composition import compose, scene_stats
from .config import PipelineConfig
from .metrics import Metrics
from .models import GenerationRequest, GenerationResult, ImageArtifact
from .palette import get_palette
from .prompt import expand_prompt, parse_prompt, prompt_warnings
from .renderer_ppm import render_ppm
from .renderer_svg import render_svg
from .style import get_style, recommend_style
from .utils import new_id
from .validation import ensure_valid


class ImagePipeline:
    """Deterministic procedural image generation.

    The same request (including seed) always produces byte-identical
    artifacts, which makes the whole system testable and reproducible.
    """

    STAGES = ("validate", "parse", "style", "compose", "render", "persist")

    def __init__(self, config=None, metrics=None):
        self.config = config or PipelineConfig()
        self.metrics = metrics or Metrics()
        self.history = []

    # -- request construction -------------------------------------------------
    def build_request(self, data):
        data = dict(data or {})
        data.setdefault("style", self.config.default_style)
        data.setdefault("palette", self.config.default_palette)
        data.setdefault("output_format", self.config.default_format)
        data.setdefault("width", self.config.default_width)
        data.setdefault("height", self.config.default_height)
        ensure_valid(data)
        return GenerationRequest.from_dict(data)

    # -- single generation ----------------------------------------------------
    def generate(self, data, save=None):
        started = time.perf_counter()
        stages, warnings = [], []
        request = data if isinstance(data, GenerationRequest) else self.build_request(data)
        if isinstance(data, GenerationRequest):
            ensure_valid(request.to_dict())
        stages.append("validate")

        parsed = parse_prompt(request.prompt, request.negative_prompt)
        warnings.extend(prompt_warnings(request.prompt, request.negative_prompt))
        expanded = expand_prompt(request.prompt, request.style)
        stages.append("parse")

        style = get_style(request.style)
        colors = get_palette(request.palette)
        recommended = recommend_style(parsed.category, parsed.mood_terms)
        if recommended != request.style:
            warnings.append(f"style hint: '{recommended}' suits category '{parsed.category}'")
        stages.append("style")

        save = self.config.save_artifacts if save is None else save
        artifacts = []
        for index in range(request.count):
            seed = request.resolved_seed() + index * 100003
            scene = compose(request.width, request.height, colors, style, seed,
                            title=parsed.clean if self.config.include_title else "",
                            steps=request.steps)
            if index == 0:
                stages.append("compose")
                scene_info = scene_stats(scene)
            if request.output_format == "svg":
                payload = render_svg(scene, style, seed=seed,
                                     include_title=self.config.include_title).encode("utf-8")
            else:
                payload = render_ppm(scene)
            if index == 0:
                stages.append("render")
            filename = f"{request.slug}-{seed}.{request.output_format}"
            path = ""
            if save:
                out_dir = Path(self.config.output_dir)
                out_dir.mkdir(parents=True, exist_ok=True)
                target = out_dir / filename
                target.write_bytes(payload)
                path = str(target)
            artifacts.append(ImageArtifact(
                id=new_id("art"), request_id=request.id, filename=filename,
                output_format=request.output_format, width=request.width,
                height=request.height, seed=seed, size_bytes=len(payload),
                checksum=hashlib.sha256(payload).hexdigest(), path=path))
        if save:
            stages.append("persist")

        duration = (time.perf_counter() - started) * 1000
        result = GenerationResult(request=request, artifacts=artifacts,
                                  duration_ms=duration, stages=stages,
                                  warnings=warnings)
        result.request.metadata = {**request.metadata,
                                   "expanded_prompt": expanded,
                                   "category": parsed.category,
                                   "scene": scene_info}
        self.history.append(result)
        self.metrics.increment("generations")
        self.metrics.increment("artifacts", len(artifacts))
        self.metrics.record_timing("generate_ms", duration)
        return result

    def generate_batch(self, items, save=None):
        results, failures = [], []
        for index, item in enumerate(items):
            try:
                results.append(self.generate(item, save=save))
            except Exception as exc:  # per-item isolation is the contract
                failures.append({"index": index, "error": str(exc)})
                self.metrics.increment("failures")
        return {"results": results, "failures": failures,
                "succeeded": len(results), "failed": len(failures)}

    def preview(self, data):
        """Compose without rendering: cheap planning/inspection step."""
        request = self.build_request(data)
        parsed = parse_prompt(request.prompt, request.negative_prompt)
        style = get_style(request.style)
        scene = compose(request.width, request.height, get_palette(request.palette),
                        style, request.resolved_seed(), title=parsed.clean,
                        steps=request.steps)
        return {"request": request.to_dict(), "parsed": parsed.to_dict(),
                "expanded_prompt": expand_prompt(request.prompt, request.style),
                "scene": scene_stats(scene),
                "warnings": prompt_warnings(request.prompt, request.negative_prompt)}
