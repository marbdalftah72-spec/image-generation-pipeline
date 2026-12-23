"""Prove byte-identical output: generate the same seeded request twice.

Run from the repository root:

    python3 examples/determinism_check.py

Exits 0 only when both artifacts hash identically.
"""

import hashlib
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from image_pipeline import PipelineAPI, PipelineConfig

REQUEST = {
    "prompt": "a calm ocean at sunset",
    "style": "landscape",
    "palette": "ocean",
    "seed": 7,
}


def generate_once() -> tuple[int, str, int]:
    with tempfile.TemporaryDirectory() as tmp:
        api = PipelineAPI(
            PipelineConfig(output_dir=tmp, data_file=os.path.join(tmp, "pipeline.json"))
        )
        status, record = api.generate(dict(REQUEST))
        path = record["artifacts"][0]["path"]
        with open(path, "rb") as fh:
            data = fh.read()
        return status, hashlib.sha256(data).hexdigest(), len(data)


def main() -> int:
    first = generate_once()
    second = generate_once()
    print("run 1:", first)
    print("run 2:", second)
    if first == second:
        print("IDENTICAL: same seed + same request = byte-identical output")
        return 0
    print("MISMATCH: outputs differ")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
