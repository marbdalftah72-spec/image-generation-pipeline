# API reference

`PipelineAPI` is dict-in/dict-out. Every method returns
`(status_code, payload)`, mirroring REST semantics so it can sit behind any
HTTP framework unchanged. `dispatch(method, path, payload)` routes the same
operations by path.

| Method | Path | Python call | Success | Notes |
|---|---|---|---|---|
| GET | `/health` | `health()` | 200 | Version, counts, queue, metrics |
| POST | `/generate` | `generate(payload)` | 201 | One request; stores the result |
| POST | `/generate/batch` | `generate_batch({"items": [...]})` | 201 | Per-item failure isolation |
| POST | `/preview` | `preview(payload)` | 200 | Parse + plan, no files written |
| POST | `/validate` | `validate(payload)` | 200/422 | All field errors at once |
| GET | `/results` | `list_results(style, palette, limit, offset)` | 200 | Filterable listing |
| GET | `/results/{id}` | `get_result(id)` | 200/404 | |
| DELETE | `/results/{id}` | `delete_result(id)` | 200/404 | |
| — | — | `search(query)` | 200 | Prompt and tag substring search |
| POST | `/jobs` | `enqueue(payload)` | 202 | Payload may include `priority` 0–10 |
| POST | `/jobs/process` | `process_queue({"max_jobs": n})` | 200 | Drains in priority order |
| GET | `/catalog` | `catalog()` | 200 | Styles, palettes, templates, filters, formats |
| POST | `/templates/generate` | `from_template(payload)` | 201 | `template` + `variables` + request fields |
| GET | `/report` | `report(fmt)` | 200 | `json`, `markdown`, or `csv` |

## Errors

Error payloads share one shape:

```json
{
  "error": "validation_error",
  "message": "invalid generation request",
  "details": {"errors": ["prompt is required and must be non-empty text"]}
}
```

Status mapping: validation → 422, not found → 404, other pipeline errors →
400, unexpected errors → 500.

## Result record

```json
{
  "id": "res_…",
  "status": "completed",
  "ok": true,
  "duration_ms": 12.3,
  "stages": ["validate", "parse", "style", "compose", "render", "persist"],
  "warnings": ["no mood terms detected"],
  "request": {"prompt": "…", "style": "abstract", "palette": "sunset",
              "resolved_seed": 123, "fingerprint": "…", "slug": "…"},
  "artifacts": [{"id": "art_…", "filename": "….svg", "path": "output/….svg",
                 "size_bytes": 12345, "checksum": "<sha256>", "seed": 123}]
}
```
