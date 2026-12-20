# Usage guide

## Generate

```bash
python3 -m image_pipeline generate "a calm ocean at sunset" \
  --style landscape --palette ocean --width 1600 --height 896 --seed 7

python3 -m image_pipeline generate "(red fox:1.4) in snow #wildlife" \
  --style illustration --palette arctic --count 4

python3 -m image_pipeline generate "neon city skyline" \
  --format ppm --negative "blurry, noisy" --tag city --tag night
```

Artifacts land in `output/` (override with `--output-dir`); every result is
recorded in `output/pipeline.json` (override with `--data-file`).

## Batch

`examples/requests.json` shows the format: a JSON list of request objects.

```bash
python3 -m image_pipeline batch examples/requests.json
```

Invalid items are reported by index; valid items still generate.

## Inspect

```bash
python3 -m image_pipeline list
python3 -m image_pipeline search ocean
python3 -m image_pipeline show <result-id>
python3 -m image_pipeline delete <result-id>
python3 -m image_pipeline report --format markdown
python3 -m image_pipeline report --format csv
python3 -m image_pipeline catalog
python3 -m image_pipeline health
```

## Preview before rendering

```bash
python3 -m image_pipeline preview "a galaxy of stars, dreamy"
```

Preview parses the prompt, expands it, plans the scene, and reports
warnings (short prompt, missing mood/quality terms, prompt/negative
overlap, a better-fitting style) without writing files.

## Queue

```bash
python3 -m image_pipeline queue "a mountain scene at dawn" --priority 9
python3 -m image_pipeline queue "a mountain scene at dawn" --priority 9 --process
```

Through the API you can enqueue many jobs and drain them in priority order.

## Templates

```bash
python3 -m image_pipeline template landscape --subject "alpine valley" --mood serene
python3 -m image_pipeline template cosmos --subject "a ringed planet"
```

## Python recipes

```python
from image_pipeline import ImagePipeline, PipelineConfig
from image_pipeline.filters import apply_filter
from image_pipeline.renderer_ppm import render_pixels
from image_pipeline.composition import compose
from image_pipeline.palette import get_palette
from image_pipeline.style import get_style

pipeline = ImagePipeline(PipelineConfig(output_dir="output"))
outcome = pipeline.generate_batch([
    {"prompt": "a forest path in mist", "palette": "forest"},
    {"prompt": "a desert dune at dawn", "palette": "desert"},
])
print(outcome["succeeded"], outcome["failed"])

scene = compose(512, 512, get_palette("neon"), get_style("cosmic"), seed=1)
pixels = apply_filter(render_pixels(scene), "sepia")
```

## Configuration

Precedence: CLI flags, then `--config` JSON file, then environment
variables (`IMAGE_PIPELINE_*`), then defaults. See `examples/config.json`.
