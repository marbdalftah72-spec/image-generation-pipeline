import io
import json
import tempfile
import unittest
from pathlib import Path

from image_pipeline import PipelineAPI, PipelineConfig
from image_pipeline.cli import main


class ApiCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = PipelineConfig(output_dir=self.tmp.name,
                                data_file=f"{self.tmp.name}/data.json")
        self.api = PipelineAPI(config)


class TestAPI(ApiCase):
    def test_health(self):
        status, payload = self.api.health()
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")

    def test_generate_and_fetch(self):
        status, record = self.api.generate(
            {"prompt": "a calm ocean at sunset", "width": 256, "height": 256})
        self.assertEqual(status, 201)
        status, fetched = self.api.get_result(record["id"])
        self.assertEqual(status, 200)
        self.assertEqual(fetched["id"], record["id"])

    def test_generate_invalid_is_422(self):
        status, payload = self.api.generate({"prompt": ""})
        self.assertEqual(status, 422)
        self.assertIn("errors", payload["details"])

    def test_missing_result_is_404(self):
        status, _ = self.api.get_result("res_missing")
        self.assertEqual(status, 404)

    def test_batch_endpoint(self):
        status, payload = self.api.generate_batch({"items": [
            {"prompt": "a forest in mist", "width": 256, "height": 256},
            {"prompt": "a desert at dawn", "width": 256, "height": 256}]})
        self.assertEqual(status, 201)
        self.assertEqual(payload["succeeded"], 2)

    def test_validate_endpoint(self):
        status, payload = self.api.validate({"prompt": "a b c"})
        self.assertEqual((status, payload["valid"]), (200, True))
        status, payload = self.api.validate({"prompt": ""})
        self.assertEqual(status, 422)

    def test_catalog(self):
        status, payload = self.api.catalog()
        self.assertEqual(status, 200)
        self.assertTrue(payload["styles"])
        self.assertTrue(payload["palettes"])
        self.assertIn("grayscale", payload["filters"])

    def test_enqueue_and_process(self):
        status, job = self.api.enqueue({"prompt": "a queued mountain scene",
                                        "width": 256, "height": 256,
                                        "priority": 8})
        self.assertEqual(status, 202)
        status, payload = self.api.process_queue()
        self.assertEqual(status, 200)
        self.assertEqual(payload["processed"][0]["status"], "completed")

    def test_template_endpoint(self):
        status, record = self.api.from_template(
            {"template": "landscape", "variables": {"subject": "alpine"},
             "width": 256, "height": 256})
        self.assertEqual(status, 201)
        self.assertIn("alpine", record["request"]["prompt"])

    def test_report_formats(self):
        self.api.generate({"prompt": "a calm ocean", "width": 256, "height": 256})
        self.assertEqual(self.api.report("json")[1]["summary"]["results"], 1)
        self.assertIn("#", self.api.report("markdown")[1]["report"])
        self.assertIn("result_id", self.api.report("csv")[1]["report"])

    def test_dispatch_router(self):
        self.assertEqual(self.api.dispatch("GET", "/health")[0], 200)
        self.assertEqual(self.api.dispatch("GET", "/nope")[0], 404)
        status, record = self.api.dispatch(
            "POST", "/generate",
            {"prompt": "a routed city scene", "width": 256, "height": 256})
        self.assertEqual(status, 201)
        self.assertEqual(
            self.api.dispatch("GET", f"/results/{record['id']}")[0], 200)
        self.assertEqual(
            self.api.dispatch("DELETE", f"/results/{record['id']}")[0], 200)

    def test_search_and_list_filters(self):
        self.api.generate({"prompt": "a calm ocean", "style": "minimal",
                           "width": 256, "height": 256})
        self.assertEqual(len(self.api.search("ocean")[1]["results"]), 1)
        self.assertEqual(
            len(self.api.list_results(style="minimal")[1]["results"]), 1)
        self.assertEqual(
            len(self.api.list_results(style="poster")[1]["results"]), 0)


class TestCLI(unittest.TestCase):
    def run_cli(self, tmp, *argv):
        out = io.StringIO()
        code = main(["--output-dir", tmp, *argv], out=out)
        return code, out.getvalue()

    def test_cli_generate_list_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, text = self.run_cli(
                tmp, "generate", "a calm ocean at sunset",
                "--width", "256", "--height", "256", "--seed", "3")
            self.assertEqual(code, 0)
            record = json.loads(text)
            self.assertTrue(Path(record["artifacts"][0]["path"]).exists())
            code, text = self.run_cli(tmp, "list")
            self.assertEqual(len(json.loads(text)["results"]), 1)
            code, text = self.run_cli(tmp, "report", "--format", "markdown")
            self.assertIn("# Image Generation Report", text)

    def test_cli_catalog_health_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            for argv in (["catalog"], ["health"],
                         ["preview", "a galaxy of stars"]):
                code, text = self.run_cli(tmp, *argv)
                self.assertEqual(code, 0, argv)
                json.loads(text)

    def test_cli_batch_and_queue(self):
        with tempfile.TemporaryDirectory() as tmp:
            batch_file = Path(tmp) / "batch.json"
            batch_file.write_text(json.dumps(
                [{"prompt": "a forest path", "width": 256, "height": 256}]))
            code, text = self.run_cli(tmp, "batch", str(batch_file))
            self.assertEqual(json.loads(text)["succeeded"], 1)
            code, text = self.run_cli(tmp, "queue", "a queued scene here",
                                      "--process")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(text)["processed"][0]["status"],
                             "completed")

    def test_cli_template_and_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, text = self.run_cli(tmp, "template", "cosmos",
                                      "--subject", "a nebula")
            self.assertEqual(code, 0)
            code, text = self.run_cli(tmp, "search", "nebula")
            self.assertEqual(len(json.loads(text)["results"]), 1)


if __name__ == "__main__":
    unittest.main()
