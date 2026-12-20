"""End-to-end demo: generate, queue, search, and report.

Run from the project root:  python3 examples/demo.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from image_pipeline import PipelineAPI, PipelineConfig  # noqa: E402


def main():
    api = PipelineAPI(PipelineConfig(output_dir="output",
                                     data_file="output/pipeline.json"))
    print("health:", api.health()[1]["status"])

    status, record = api.generate({
        "prompt": "a calm ocean at sunset, detailed, cinematic",
        "style": "landscape", "palette": "ocean",
        "width": 1024, "height": 576, "seed": 7, "count": 2,
        "tags": ["demo", "sea"],
    })
    print("generate:", status, [a["path"] for a in record["artifacts"]])

    status, job = api.enqueue({"prompt": "a queued mountain scene at dawn",
                               "priority": 9})
    print("queued:", status, job["id"])
    status, payload = api.process_queue()
    print("processed:", [j["status"] for j in payload["processed"]])

    status, payload = api.from_template(
        {"template": "cosmos", "variables": {"subject": "a ringed planet"}})
    print("template:", status, payload["request"]["prompt"])

    print("search 'ocean':", len(api.search("ocean")[1]["results"]), "result(s)")
    print(api.report("markdown")[1]["report"])


if __name__ == "__main__":
    main()
