<p align="center"><img src="../assets/logo.svg" alt="Image Generation Pipeline logo" width="160"></p>

# Reproducibility guide

![Pipeline stages](../assets/pipeline-diagram.svg)

This project is deterministic by construction: the same request with the
same seed produces byte-identical artifacts, on any machine, with no
network and no installs (Python 3.10+ standard library only).

## Verify it yourself

```bash
python3 examples/determinism_check.py
python3 -m unittest discover -s tests
```

`examples/determinism_check.py` generates the same seeded request twice
into two temporary directories and compares the SHA-256 of both artifacts.
It exits non-zero if the bytes differ.

## Measured reference (2026-12-23)

| Check | Result |
|---|---|
| Request | prompt `a calm ocean at sunset`, style `landscape`, palette `ocean`, seed `7` |
| Artifact size | 9,768 bytes (SVG) |
| SHA-256 | `9328f8cc062eb12750b4d071d6f81a15ddfbaf54209448c8242cb3edba0b78d4` |
| Second run | identical hash and size |
| Test suite | 94 tests, all passing (`python3 -m unittest discover -s tests`) |

## Why it holds

- Seeds drive composition, grain, and variation offsets (`composition.py`).
- Every artifact is stored with its SHA-256 checksum (`storage.py`).
- Batch jobs isolate failures, so one bad request cannot change the
  output of its neighbours (`pipeline.py`, `job_queue.py`).
- The CLI and the dict-in/dict-out API are thin adapters over the same
  pipeline, so both entry points replay identically (`cli.py`, `api.py`).

## Visual identity

| Asset | Use |
|---|---|
| [`assets/logo.svg`](../assets/logo.svg) | Project logo (profile, docs, social preview source) |
| [`assets/banner.svg`](../assets/banner.svg) | 1280×320 repository banner |
| [`assets/pipeline-diagram.svg`](../assets/pipeline-diagram.svg) | Stage-flow diagram: validate → parse → style → compose → render → persist |
