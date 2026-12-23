<p align="center"><img src="assets/logo.svg" alt="Image Generation Pipeline logo" width="120"></p>

# Contributing

Thanks for improving Image Generation Pipeline.

## Ground rules

- **Standard library only.** No new runtime dependencies; the project
  must keep running offline with a plain Python 3.10+ install.
- **Determinism is a feature.** Any change that alters output bytes for
  an existing seed must be called out explicitly in the pull request,
  with before/after checksums from `examples/determinism_check.py`.
- **Additive changes preferred.** Extend styles, palettes, templates,
  and renderers through the registries described in
  [`docs/extending.md`](docs/extending.md) instead of rewriting modules.
- Keep the CLI and the dict-in/dict-out API behaviourally identical:
  both are adapters over the same pipeline.

## Before opening a pull request

```bash
python3 -m unittest discover -s tests
python3 examples/determinism_check.py
python3 examples/demo.py
```

All 94 tests must pass, and new behaviour needs a test in `tests/`
next to the module it covers.
