"""JSON persistence for results and jobs, with search and export."""
import csv
import io
import json
import threading
from pathlib import Path

from .errors import NotFoundError, StorageError
from .models import GenerationRequest, Job


class JsonStore:
    """Thread-safe JSON document store.

    Layout: {"results": [...], "jobs": [...]} where each result is the
    dict produced by GenerationResult.to_dict().
    """

    def __init__(self, path):
        self.path = Path(path)
        self._lock = threading.Lock()
        self._data = {"results": [], "jobs": []}
        if self.path.exists():
            self.load()

    # -- file handling --------------------------------------------------------
    def load(self):
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise StorageError(f"cannot read store {self.path}: {exc}") from exc
        if not isinstance(raw, dict):
            raise StorageError("store file must contain a JSON object")
        self._data = {"results": list(raw.get("results", [])),
                      "jobs": list(raw.get("jobs", []))}
        return self

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(self._data, indent=2, ensure_ascii=False),
                       encoding="utf-8")
        tmp.replace(self.path)
        return self

    # -- results --------------------------------------------------------------
    def add_result(self, result):
        record = result.to_dict() if hasattr(result, "to_dict") else dict(result)
        with self._lock:
            self._data["results"] = [r for r in self._data["results"]
                                     if r.get("id") != record["id"]]
            self._data["results"].append(record)
            self.save()
        return record

    def get_result(self, result_id):
        for record in self._data["results"]:
            if record.get("id") == result_id:
                return record
        raise NotFoundError(f"result not found: {result_id}")

    def list_results(self, limit=50, offset=0, style=None, palette=None):
        records = self._data["results"]
        if style:
            records = [r for r in records if r["request"].get("style") == style]
        if palette:
            records = [r for r in records if r["request"].get("palette") == palette]
        return records[offset:offset + limit]

    def search(self, query):
        needle = str(query).lower()
        return [r for r in self._data["results"]
                if needle in r["request"].get("prompt", "").lower()
                or needle in " ".join(r["request"].get("tags", [])).lower()]

    def delete_result(self, result_id):
        with self._lock:
            before = len(self._data["results"])
            self._data["results"] = [r for r in self._data["results"]
                                     if r.get("id") != result_id]
            if len(self._data["results"]) == before:
                raise NotFoundError(f"result not found: {result_id}")
            self.save()
        return True

    # -- jobs -----------------------------------------------------------------
    def save_job(self, job):
        record = job.to_dict() if hasattr(job, "to_dict") else dict(job)
        with self._lock:
            self._data["jobs"] = [j for j in self._data["jobs"]
                                  if j.get("id") != record["id"]]
            self._data["jobs"].append(record)
            self.save()
        return record

    def list_jobs(self, status=None):
        jobs = self._data["jobs"]
        if status:
            jobs = [j for j in jobs if j.get("status") == status]
        return [Job.from_dict(j) for j in jobs]

    # -- export / counts ------------------------------------------------------
    def counts(self):
        return {"results": len(self._data["results"]),
                "jobs": len(self._data["jobs"]),
                "artifacts": sum(len(r.get("artifacts", []))
                                 for r in self._data["results"])}

    def export_csv(self):
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["result_id", "prompt", "style", "palette", "format",
                         "width", "height", "seed", "artifacts", "duration_ms"])
        for r in self._data["results"]:
            req = r["request"]
            writer.writerow([r["id"], req.get("prompt", ""), req.get("style"),
                             req.get("palette"), req.get("output_format"),
                             req.get("width"), req.get("height"),
                             req.get("resolved_seed"), len(r.get("artifacts", [])),
                             r.get("duration_ms")])
        return buffer.getvalue()

    def clear(self):
        with self._lock:
            self._data = {"results": [], "jobs": []}
            self.save()
