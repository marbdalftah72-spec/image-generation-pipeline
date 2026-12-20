# Architecture

## Data flow

```
CLI / API payload
      |
      v
validation  (collected field errors, never fail-fast)
      |
      v
prompt parsing  (weights, tags, category, mood, quality, negatives)
      |
      v
style + palette resolution  (preset parameters, colour list)
      |
      v
composition  (seeded layered scene: background, distant/mid/foreground)
      |
      v
rendering  (SVG vector output or PPM raster output)
      |
      v
persistence  (artifact files + JSON store with SHA-256 checksums)
      |
      v
reporting / search / queue bookkeeping
```

## Principles

1. **Determinism.** A request plus its seed fully determines the output
   bytes. Variation `count` increments the seed by a fixed stride, grain
   uses its own seeded generator, and no wall-clock or global random state
   leaks into rendering. Timestamps and IDs live in metadata only.
2. **Thin adapters.** The CLI (`cli.py`) and API (`api.py`) contain no
   generation logic. Both translate input into pipeline calls and format
   the result, so a fix in the pipeline fixes every surface.
3. **Collected validation.** `validation.py` returns every problem at once
   so callers can fix a request in one round trip. The API maps that to
   HTTP 422 with the full error list.
4. **Per-item batch isolation.** One bad item in a batch never discards the
   good ones; failures are reported with their index.
5. **Standard library only.** JSON, CSV, hashing, argument parsing, and
   colour math all come from the stdlib, keeping the project runnable
   anywhere Python 3.10+ exists.

## Subsystems

- **Models** are plain dataclasses with `to_dict`/`from_dict` round trips.
  `GenerationRequest.fingerprint` hashes the creative inputs; identical
  fingerprints mean identical artifacts.
- **Prompt engine** extracts structure (category, mood, quality terms,
  weighted terms, tags) that drives style recommendation, warnings, and
  prompt expansion. It never mutates the stored original prompt.
- **Composition** plans a scene independent of output format: shapes carry
  normalized coordinates, so SVG and PPM render the same scene at any size.
- **Renderers** are pure functions of `(scene, style, seed)`. The PPM
  rasterizer caps resolution at 512px on the long edge for speed while the
  artifact records the requested dimensions.
- **Queue** is a priority heap (higher first, FIFO within priority) with
  retry attempts, cancellation, and optional persistence of every state
  transition through the store.
- **Storage** is a thread-safe JSON document with atomic replace-on-save,
  result/job collections, substring search over prompts and tags, filtered
  listing, and CSV export.
- **Metrics** counts generations/artifacts/failures and records timing
  distributions, surfaced through the health endpoint.

## Failure model

Typed errors (`errors.py`) carry stable codes: `validation_error`,
`not_found`, `conflict`, `render_error`, `storage_error`, `queue_error`,
`configuration_error`. The API maps them to 422/404/400; the CLI exits
non-zero and prints the same JSON payload.
