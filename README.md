# Image Generation Pipeline

A deterministic, procedural image generation system written in
pure Python (standard library only — no installs, no network, no API keys).

Give it a prompt, a style, and a palette; it parses the prompt, plans a
layered scene from a seed, renders SVG or PPM artifacts, stores every
result with checksums, queues jobs by priority, and reports on the whole
catalogue. The same request always produces byte-identical output, so
generations are reproducible and testable.

## Quick start

```bash
cd project20-image-generation-pipeline

# Generate one image (writes output/<slug>-<seed>.svg + output/pipeline.json)
python3 -m image_pipeline generate "a calm ocean at sunset" --style landscape --palette ocean

# Several variations, raster output
python3 -m image_pipeline generate "neon city skyline" --count 4 --format ppm --seed 42

# Batch from JSON, then inspect and report
python3 -m image_pipeline batch examples/requests.json
python3 -m image_pipeline list
python3 -m image_pipeline search ocean
python3 -m image_pipeline report --format markdown

# Explore the catalogue and plan without rendering
python3 -m image_pipeline catalog
python3 -m image_pipeline preview "a galaxy of stars"
python3 -m image_pipeline health
```

## Python API

```python
from image_pipeline import PipelineAPI, PipelineConfig

api = PipelineAPI(PipelineConfig(output_dir="output",
                                 data_file="output/pipeline.json"))

status, record = api.generate({
    "prompt": "a calm ocean at sunset, detailed, cinematic",
    "negative_prompt": "blurry, noisy",
    "style": "landscape", "palette": "ocean",
    "width": 1024, "height": 576, "seed": 7, "count": 2,
})
print(status, record["artifacts"][0]["path"])

# Or dispatch like a REST API: (status, payload) in and out
status, payload = api.dispatch("GET", "/health")
status, payload = api.dispatch("POST", "/jobs",
                               {"prompt": "a queued mountain scene", "priority": 8})
status, payload = api.dispatch("POST", "/jobs/process")
```

Lower-level pieces are importable too: `ImagePipeline`, `parse_prompt`,
`expand_prompt`, `get_palette`, `get_style`, `JsonStore`, `JobQueue`,
plus composition, both renderers, and pixel filters.

## What is inside

| Subsystem | Module | Responsibility |
|---|---|---|
| Models | `models.py` | Requests, artifacts, results, jobs, dimensions, fingerprints |
| Prompt engine | `prompt.py` | Weights `(term:1.4)`, `#tags`, negatives, category/mood/quality detection, expansion, warnings |
| Palettes | `palette.py` | 10 named palettes, gradients, blending, harmony, contrast |
| Styles | `style.py` | 10 presets (abstract, poster, pixel, cosmic, …), recommendation, blending |
| Composition | `composition.py` | Seeded layered scene planning with focal point and horizon |
| Renderers | `renderer_svg.py`, `renderer_ppm.py` | SVG with gradients/grain/vignette/title; PPM rasterizer |
| Filters | `filters.py` | Grayscale, invert, sepia, blur, posterize, tint, … |
| Pipeline | `pipeline.py` | validate → parse → style → compose → render → persist, batch isolation, preview |
| Queue | `job_queue.py` | Priority jobs, retries, cancellation, draining |
| Storage | `storage.py` | Thread-safe JSON store, search, filters, CSV export |
| Reporting | `reporting.py` | Summaries, Markdown reports, top prompts |
| Templates | `templates.py` | Named prompt templates with variables and defaults |
| Validation | `validation.py` | Collected field-level errors for requests and batches |
| Config | `config.py` | Defaults, JSON file, environment variables |
| Metrics | `metrics.py` | Counters and timing summaries |
| API | `api.py` | Dict-in/dict-out endpoints + tiny router, HTTP status codes |
| CLI | `cli.py` | `generate`, `batch`, `list`, `search`, `show`, `delete`, `report`, `catalog`, `health`, `preview`, `queue`, `template` |

## Request fields

| Field | Default | Notes |
|---|---|---|
| `prompt` | required | Up to 2000 characters; supports `(term:weight)` and `#tags` |
| `negative_prompt` | `""` | Terms to avoid; overlap with prompt warns |
| `style` | `abstract` | See `catalog` |
| `palette` | `sunset` | See `catalog` |
| `width` / `height` | `1024` | 64–4096, multiples of 8 |
| `seed` | derived | Same seed + request = identical bytes |
| `steps` | `30` | 1–150; more steps, denser scene |
| `guidance` | `7.5` | 0–30, recorded with the request |
| `output_format` | `svg` | `svg` or `ppm` |
| `count` | `1` | 1–16 variations (seed increments deterministically) |
| `tags`, `metadata` | `[]`, `{}` | Stored and searchable |

## Configuration

```bash
IMAGE_PIPELINE_OUTPUT_DIR=artifacts IMAGE_PIPELINE_DEFAULT_STYLE=poster \
  python3 -m image_pipeline generate "a bold announcement"
python3 -m image_pipeline --config examples/config.json generate "a quiet forest"
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The suite covers prompt parsing, palettes, styles, templates, validation,
composition determinism, both renderers, filters, the full pipeline,
storage, the queue, reporting, config, metrics, the API, and the CLI.

## Docs

- [Architecture](docs/architecture.md) — subsystems and data flow
- [Usage guide](docs/usage.md) — CLI and API recipes
- [API reference](docs/api.md) — every endpoint and status code
- [Extending](docs/extending.md) — adding styles, palettes, templates, renderers

## Design notes

- **Deterministic by construction.** Seeds drive composition, grain, and
  variation offsets; checksums (SHA-256) are stored per artifact.
- **No external dependencies.** Everything is Python 3.10+ standard library.
- **Layered.** Models and validation know nothing about rendering; the API
  and CLI are thin adapters over the same pipeline, so behaviour cannot drift.
- **Honest scope.** This is a procedural generation engine (geometry,
  gradients, layered shapes), not a diffusion model — it runs anywhere,
  instantly, offline, and its output is fully reproducible.

## License

MIT — see [LICENSE](LICENSE).


---

## 🖼️ Project Snapshot

![Image Generation Pipeline cover](https://capsule-render.vercel.app/api?type=waving&color=0:42275a,100:734b6d&height=160&section=header&text=Image%20Generation%20Pipeline&fontSize=38&fontColor=ffffff&animation=fadeIn)

![Image Generation Pipeline repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=image-generation-pipeline&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)

---

<p align="center"><img src="assets/logo.svg" alt="Image Generation Pipeline logo" width="180"></p>

![Image Generation Pipeline banner](assets/banner.svg)

![Pipeline stages](assets/pipeline-diagram.svg)

## Reproducibility, verified

Same seed + same request = byte-identical output. Measured 2026-12-23:
seed `7`, style `landscape`, palette `ocean` produced a 9,768-byte SVG
with SHA-256 `9328f8cc062eb12750b4d071d6f81a15ddfbaf54209448c8242cb3edba0b78d4`
on both runs, and the full suite passes (94 tests).

- [Reproducibility guide](docs/reproducibility.md) — method, measured
  reference values, and the visual-identity assets
- [`examples/determinism_check.py`](examples/determinism_check.py) —
  runnable proof, exits non-zero on any byte difference
- [Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md)

| Asset | File |
|---|---|
| ![Logo](assets/logo.svg) | `assets/logo.svg` |
| Banner 1280×320 | `assets/banner.svg` |
| Stage diagram | `assets/pipeline-diagram.svg` |

Author: Ammar Abdel Fattah — [GitHub](https://github.com/marbdalftah72-spec) · [Portfolio](https://marbdalftah72-spec.github.io/portfolio/)
