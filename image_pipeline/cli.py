"""Command-line interface: python -m image_pipeline <command> ..."""
import argparse
import json
import sys
from pathlib import Path

from .api import PipelineAPI, VERSION
from .config import PipelineConfig
from .palette import palette_names
from .style import style_names


def build_parser():
    parser = argparse.ArgumentParser(
        prog="image-pipeline",
        description="Deterministic procedural image generation pipeline")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    parser.add_argument("--output-dir", default="output")
    parser.add_argument("--data-file", default=None)
    parser.add_argument("--config", default=None, help="JSON config file")
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="generate one image set")
    gen.add_argument("prompt")
    gen.add_argument("--style", default="abstract", choices=style_names())
    gen.add_argument("--palette", default="sunset", choices=palette_names())
    gen.add_argument("--width", type=int, default=1024)
    gen.add_argument("--height", type=int, default=1024)
    gen.add_argument("--seed", type=int, default=None)
    gen.add_argument("--steps", type=int, default=30)
    gen.add_argument("--count", type=int, default=1)
    gen.add_argument("--format", dest="output_format", default="svg",
                     choices=["svg", "ppm"])
    gen.add_argument("--negative", dest="negative_prompt", default="")
    gen.add_argument("--tag", action="append", dest="tags", default=[])

    batch = sub.add_parser("batch", help="generate from a JSON file of requests")
    batch.add_argument("file")

    sub.add_parser("list", help="list stored results")
    search = sub.add_parser("search", help="search stored results")
    search.add_argument("query")
    show = sub.add_parser("show", help="show one result by id")
    show.add_argument("result_id")
    delete = sub.add_parser("delete", help="delete one result by id")
    delete.add_argument("result_id")

    report = sub.add_parser("report", help="summary report")
    report.add_argument("--format", default="json",
                        choices=["json", "markdown", "csv"])

    sub.add_parser("catalog", help="styles, palettes, templates, filters")
    sub.add_parser("health", help="health and metrics")

    preview = sub.add_parser("preview", help="plan a generation without rendering")
    preview.add_argument("prompt")
    preview.add_argument("--style", default="abstract", choices=style_names())
    preview.add_argument("--palette", default="sunset", choices=palette_names())

    queue = sub.add_parser("queue", help="enqueue a job, optionally process it")
    queue.add_argument("prompt")
    queue.add_argument("--priority", type=int, default=5)
    queue.add_argument("--process", action="store_true")

    template = sub.add_parser("template", help="generate from a prompt template")
    template.add_argument("name")
    template.add_argument("--subject", required=True)
    template.add_argument("--mood", default="calm")
    return parser


def _api(args):
    if args.config:
        config = PipelineConfig.from_file(args.config)
    else:
        config = PipelineConfig(output_dir=args.output_dir)
    if args.data_file:
        config = config.merged({"data_file": args.data_file})
    elif not args.config:
        config = config.merged({"data_file": f"{args.output_dir}/pipeline.json"})
    return PipelineAPI(config)


def main(argv=None, out=None):
    out = out or sys.stdout
    args = build_parser().parse_args(argv)
    api = _api(args)
    cmd = args.command
    if cmd == "generate":
        status, payload = api.generate({
            "prompt": args.prompt, "style": args.style, "palette": args.palette,
            "width": args.width, "height": args.height, "seed": args.seed,
            "steps": args.steps, "count": args.count,
            "output_format": args.output_format,
            "negative_prompt": args.negative_prompt, "tags": args.tags})
    elif cmd == "batch":
        items = json.loads(Path(args.file).read_text(encoding="utf-8"))
        if isinstance(items, dict):
            items = items.get("items", [])
        status, payload = api.generate_batch({"items": items})
    elif cmd == "list":
        status, payload = api.list_results()
    elif cmd == "search":
        status, payload = api.search(args.query)
    elif cmd == "show":
        status, payload = api.get_result(args.result_id)
    elif cmd == "delete":
        status, payload = api.delete_result(args.result_id)
    elif cmd == "report":
        status, payload = api.report(args.format)
        if args.format in ("markdown", "csv") and status == 200:
            print(payload["report"], file=out)
            return 0
    elif cmd == "catalog":
        status, payload = api.catalog()
    elif cmd == "health":
        status, payload = api.health()
    elif cmd == "preview":
        status, payload = api.preview({"prompt": args.prompt, "style": args.style,
                                       "palette": args.palette})
    elif cmd == "queue":
        status, payload = api.enqueue({"prompt": args.prompt,
                                       "priority": args.priority})
        if status == 202 and args.process:
            status, payload = api.process_queue()
    elif cmd == "template":
        status, payload = api.from_template({
            "template": args.name,
            "variables": {"subject": args.subject, "mood": args.mood}})
    else:  # pragma: no cover - argparse prevents this
        status, payload = 400, {"error": "unknown command"}
    print(json.dumps(payload, indent=2, ensure_ascii=False), file=out)
    return 0 if status < 400 else 1


if __name__ == "__main__":
    raise SystemExit(main())
