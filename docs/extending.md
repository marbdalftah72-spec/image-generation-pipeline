# Extending the pipeline

## Add a palette

Add an entry to `PALETTES` in `image_pipeline/palette.py` — a list of hex
colours from darkest/background to lightest/accent. It immediately appears
in validation, the catalog endpoint, and the CLI `--palette` choices.

## Add a style

Add a `StylePreset` to `STYLES` in `image_pipeline/style.py`. The fields
that matter most:

- `shape_bias`: `circles`, `rects`, `mixed`, `lines`, or `pixels`
- `density`: 0–1, controls scene element count
- `grain` / `vignette`: 0–1 render effects (SVG)
- `line_width`: stroke weight for rings and lines
- `default_palette`: a sensible pairing

Optionally teach `recommend_style` and `expand_prompt` about the new style.

## Add a template

Add a format string to `TEMPLATES` in `image_pipeline/templates.py`.
Variables without defaults (anything except `time_of_day`, `mood`,
`lighting`, `palette_hint`) become required inputs automatically.

## Add a filter

Write a function taking rows of `(r, g, b)` tuples and returning new rows,
then register it in `filters.py` (`FILTERS` for no-argument filters, or a
branch in `apply_filter` for parameterized ones). Filters compose:

```python
pixels = apply_filter(apply_filter(pixels, "sepia"), "contrast", factor=1.2)
```

## Add an output format

1. Write a renderer module exposing `render_<fmt>(scene, style, seed)`
   returning `bytes`.
2. Add the format name to `FORMATS` in `models.py`.
3. Branch on it in `ImagePipeline.generate`.
4. Add CLI/API choices and tests (determinism + header/structure checks).

## Add an endpoint

Add a method to `PipelineAPI` returning `(status, payload)`, register it in
the `dispatch` route table, and mirror it in the CLI if it is useful there.
Reuse `self._error(exc)` for consistent error payloads.

## Testing checklist for new pieces

- Determinism: same input twice, identical output.
- Validation: bad input raises a typed error, not a bare exception.
- Round trip: anything stored can be loaded back equal.
- Surface parity: CLI and API agree on behaviour.
