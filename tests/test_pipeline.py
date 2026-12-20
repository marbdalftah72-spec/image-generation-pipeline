import json
import tempfile
import unittest
from pathlib import Path

from image_pipeline import ImagePipeline, PipelineAPI, PipelineConfig
from image_pipeline.config import PipelineConfig as Config
from image_pipeline.errors import ConfigurationError, NotFoundError, QueueError
from image_pipeline.job_queue import JobQueue
from image_pipeline.metrics import Metrics
from image_pipeline.models import GenerationRequest
from image_pipeline.reporting import markdown_report, summarize, top_prompts
from image_pipeline.storage import JsonStore


def make_api(tmp):
    config = PipelineConfig(output_dir=tmp, data_file=f"{tmp}/data.json")
    return PipelineAPI(config)


class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pipeline = ImagePipeline(PipelineConfig(output_dir=self.tmp.name))

    def test_generate_svg_writes_file(self):
        result = self.pipeline.generate(
            {"prompt": "a calm ocean at sunset", "seed": 5, "width": 512, "height": 512})
        self.assertTrue(result.ok)
        artifact = result.artifacts[0]
        self.assertTrue(Path(artifact.path).exists())
        self.assertGreater(artifact.size_bytes, 100)
        self.assertEqual(len(artifact.checksum), 64)

    def test_generate_deterministic_checksum(self):
        payload = {"prompt": "a calm ocean at sunset", "seed": 5,
                   "width": 256, "height": 256}
        first = self.pipeline.generate(payload, save=False)
        second = self.pipeline.generate(payload, save=False)
        self.assertEqual(first.artifacts[0].checksum, second.artifacts[0].checksum)

    def test_generate_count_and_ppm(self):
        result = self.pipeline.generate(
            {"prompt": "neon city skyline at night", "count": 3,
             "output_format": "ppm", "width": 256, "height": 256}, save=False)
        self.assertEqual(len(result.artifacts), 3)
        seeds = {a.seed for a in result.artifacts}
        self.assertEqual(len(seeds), 3)

    def test_generate_invalid_raises(self):
        with self.assertRaises(Exception):
            self.pipeline.generate({"prompt": ""})

    def test_batch_isolates_failures(self):
        outcome = self.pipeline.generate_batch(
            [{"prompt": "a forest path in mist", "width": 256, "height": 256},
             {"prompt": ""}], save=False)
        self.assertEqual(outcome["succeeded"], 1)
        self.assertEqual(outcome["failed"], 1)

    def test_preview(self):
        preview = self.pipeline.preview({"prompt": "a galaxy of stars"})
        self.assertEqual(preview["parsed"]["category"], "cosmos")
        self.assertGreater(preview["scene"]["shape_count"], 0)

    def test_stages_recorded(self):
        result = self.pipeline.generate(
            {"prompt": "a quiet desert dune", "width": 256, "height": 256})
        self.assertIn("render", result.stages)
        self.assertIn("persist", result.stages)

    def test_metrics_counted(self):
        self.pipeline.generate({"prompt": "a quiet desert dune",
                                "width": 256, "height": 256}, save=False)
        summary = self.pipeline.metrics.summary()
        self.assertEqual(summary["counters"]["generations"], 1)


class TestStorageQueueReporting(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.api = make_api(self.tmp.name)

    def test_store_round_trip_and_search(self):
        status, record = self.api.generate(
            {"prompt": "a calm ocean at sunset", "width": 256, "height": 256,
             "tags": ["sea"]})
        self.assertEqual(status, 201)
        store = JsonStore(f"{self.tmp.name}/data.json")
        self.assertEqual(store.get_result(record["id"])["id"], record["id"])
        self.assertEqual(len(store.search("ocean")), 1)
        self.assertEqual(len(store.search("sea")), 1)

    def test_store_delete_and_missing(self):
        _, record = self.api.generate({"prompt": "a red desert canyon",
                                       "width": 256, "height": 256})
        self.assertTrue(self.api.store.delete_result(record["id"]))
        with self.assertRaises(NotFoundError):
            self.api.store.get_result(record["id"])

    def test_export_csv(self):
        self.api.generate({"prompt": "a red desert canyon",
                           "width": 256, "height": 256})
        csv_text = self.api.store.export_csv()
        self.assertIn("result_id", csv_text)
        self.assertIn("desert", csv_text)

    def test_queue_priority_order(self):
        queue = JobQueue(self.api.pipeline, self.api.store)
        low = queue.enqueue(GenerationRequest(prompt="low priority scene",
                                              width=256, height=256), priority=1)
        high = queue.enqueue(GenerationRequest(prompt="high priority scene",
                                               width=256, height=256), priority=9)
        first = queue.process_next(save=False)
        self.assertEqual(first.id, high.id)
        self.assertEqual(first.status, "completed")
        queue.drain(save=False)
        self.assertEqual(queue.get(low.id).status, "completed")

    def test_queue_cancel(self):
        queue = JobQueue(self.api.pipeline)
        job = queue.enqueue(GenerationRequest(prompt="cancel me please"))
        queue.cancel(job.id)
        self.assertEqual(queue.stats()["by_status"]["cancelled"], 1)
        self.assertIsNone(queue.process_next(save=False))

    def test_queue_bad_priority(self):
        queue = JobQueue(self.api.pipeline)
        with self.assertRaises(QueueError):
            queue.enqueue(GenerationRequest(prompt="x y z"), priority=99)

    def test_reporting(self):
        self.api.generate({"prompt": "a calm ocean", "width": 256, "height": 256})
        self.api.generate({"prompt": "a calm ocean", "width": 256, "height": 256,
                           "seed": 9})
        records = self.api.store.list_results()
        summary = summarize(records)
        self.assertEqual(summary["results"], 2)
        self.assertEqual(summary["unique_prompts"], 1)
        self.assertIn("# Image Generation Report", markdown_report(records))
        self.assertEqual(top_prompts(records)[0]["count"], 2)


class TestConfigMetrics(unittest.TestCase):
    def test_config_defaults_and_merge(self):
        config = Config().merged({"default_style": "poster"})
        self.assertEqual(config.default_style, "poster")

    def test_config_unknown_key(self):
        with self.assertRaises(ConfigurationError):
            Config.from_dict({"nope": 1})

    def test_config_from_env(self):
        config = Config.from_env(environ={"IMAGE_PIPELINE_DEFAULT_WIDTH": "512",
                                          "IMAGE_PIPELINE_SAVE_ARTIFACTS": "false"})
        self.assertEqual(config.default_width, 512)
        self.assertFalse(config.save_artifacts)

    def test_config_from_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cfg.json"
            path.write_text(json.dumps({"default_palette": "ocean"}))
            self.assertEqual(Config.from_file(path).default_palette, "ocean")
            with self.assertRaises(ConfigurationError):
                Config.from_file(Path(tmp) / "missing.json")

    def test_metrics_timer(self):
        metrics = Metrics()
        with metrics.timer("work"):
            pass
        metrics.increment("jobs", 2)
        summary = metrics.summary()
        self.assertEqual(summary["counters"]["jobs"], 2)
        self.assertEqual(summary["timings"]["work"]["count"], 1)


if __name__ == "__main__":
    unittest.main()
