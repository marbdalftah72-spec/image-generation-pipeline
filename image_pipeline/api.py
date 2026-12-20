"""API-like interface: dict-in/dict-out operations mirroring a REST API.

Every method returns ``(status_code, payload)`` so it can be mounted
behind any HTTP framework later without changing business logic.
"""
from .config import PipelineConfig
from .errors import NotFoundError, PipelineError, ValidationError
from .filters import filter_names
from .job_queue import JobQueue
from .palette import describe_palette, palette_names
from .pipeline import ImagePipeline
from .reporting import markdown_report, summarize, top_prompts
from .storage import JsonStore
from .style import get_style, style_names
from .templates import describe_templates, render_template
from .validation import validate_batch, validate_request_data

VERSION = "1.0.0"


class PipelineAPI:
    def __init__(self, config=None, store=None, pipeline=None):
        self.config = config or PipelineConfig()
        self.pipeline = pipeline or ImagePipeline(self.config)
        self.store = store or JsonStore(self.config.data_file)
        self.queue = JobQueue(self.pipeline, self.store)

    # -- helpers --------------------------------------------------------------
    @staticmethod
    def _error(exc):
        if isinstance(exc, NotFoundError):
            return 404, exc.to_dict()
        if isinstance(exc, ValidationError):
            return 422, exc.to_dict()
        if isinstance(exc, PipelineError):
            return 400, exc.to_dict()
        return 500, {"error": "internal_error", "message": str(exc)}

    # -- endpoints ------------------------------------------------------------
    def health(self):
        return 200, {"status": "ok", "version": VERSION,
                     "counts": self.store.counts(),
                     "queue": self.queue.stats(),
                     "metrics": self.pipeline.metrics.summary()}

    def generate(self, payload):
        try:
            result = self.pipeline.generate(payload or {})
            record = self.store.add_result(result)
            return 201, record
        except Exception as exc:
            return self._error(exc)

    def generate_batch(self, payload):
        try:
            items = (payload or {}).get("items", [])
            validate_batch(items, self.config.max_batch)
            outcome = self.pipeline.generate_batch(items)
            for result in outcome["results"]:
                self.store.add_result(result)
            return 201, {"succeeded": outcome["succeeded"],
                         "failed": outcome["failed"],
                         "failures": outcome["failures"],
                         "results": [r.to_dict() for r in outcome["results"]]}
        except Exception as exc:
            return self._error(exc)

    def preview(self, payload):
        try:
            return 200, self.pipeline.preview(payload or {})
        except Exception as exc:
            return self._error(exc)

    def validate(self, payload):
        errors = validate_request_data(payload or {})
        return (200 if not errors else 422), {"valid": not errors, "errors": errors}

    def list_results(self, style=None, palette=None, limit=50, offset=0):
        return 200, {"results": self.store.list_results(limit, offset, style, palette),
                     "counts": self.store.counts()}

    def get_result(self, result_id):
        try:
            return 200, self.store.get_result(result_id)
        except Exception as exc:
            return self._error(exc)

    def delete_result(self, result_id):
        try:
            self.store.delete_result(result_id)
            return 200, {"deleted": result_id}
        except Exception as exc:
            return self._error(exc)

    def search(self, query):
        return 200, {"query": query, "results": self.store.search(query)}

    def enqueue(self, payload):
        try:
            payload = dict(payload or {})
            priority = payload.pop("priority", 5)
            request = self.pipeline.build_request(payload)
            job = self.queue.enqueue(request, priority=priority)
            return 202, job.to_dict()
        except Exception as exc:
            return self._error(exc)

    def process_queue(self, payload=None):
        max_jobs = (payload or {}).get("max_jobs")
        jobs = self.queue.drain(max_jobs=max_jobs)
        return 200, {"processed": [j.to_dict() for j in jobs],
                     "queue": self.queue.stats()}

    def catalog(self):
        return 200, {
            "styles": [get_style(n).to_dict() for n in style_names()],
            "palettes": [describe_palette(n) for n in palette_names()],
            "templates": describe_templates(),
            "filters": filter_names(),
            "formats": ["svg", "ppm"],
        }

    def from_template(self, payload):
        try:
            payload = dict(payload or {})
            prompt = render_template(payload.pop("template", ""),
                                     payload.pop("variables", {}))
            payload["prompt"] = prompt
            return self.generate(payload)
        except Exception as exc:
            return self._error(exc)

    def report(self, fmt="json"):
        records = self.store.list_results(limit=100000)
        if fmt == "markdown":
            return 200, {"format": "markdown", "report": markdown_report(records)}
        if fmt == "csv":
            return 200, {"format": "csv", "report": self.store.export_csv()}
        return 200, {"summary": summarize(records),
                     "top_prompts": top_prompts(records)}

    # -- tiny router ------------------------------------------------------------
    def dispatch(self, method, path, payload=None):
        method, path = method.upper(), path.rstrip("/") or "/"
        routes = {
            ("GET", "/health"): lambda: self.health(),
            ("POST", "/generate"): lambda: self.generate(payload),
            ("POST", "/generate/batch"): lambda: self.generate_batch(payload),
            ("POST", "/preview"): lambda: self.preview(payload),
            ("POST", "/validate"): lambda: self.validate(payload),
            ("GET", "/results"): lambda: self.list_results(),
            ("POST", "/jobs"): lambda: self.enqueue(payload),
            ("POST", "/jobs/process"): lambda: self.process_queue(payload),
            ("GET", "/catalog"): lambda: self.catalog(),
            ("POST", "/templates/generate"): lambda: self.from_template(payload),
            ("GET", "/report"): lambda: self.report(),
        }
        if (method, path) in routes:
            return routes[(method, path)]()
        if path.startswith("/results/"):
            result_id = path.split("/", 2)[2]
            if method == "GET":
                return self.get_result(result_id)
            if method == "DELETE":
                return self.delete_result(result_id)
        return 404, {"error": "not_found", "message": f"no route {method} {path}"}
