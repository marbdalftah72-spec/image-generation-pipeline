import unittest

from image_pipeline import Dimensions, GenerationRequest, parse_prompt
from image_pipeline.palette import (analogous, best_text_color, blend,
                                    complementary, contrast_ratio,
                                    describe_palette, get_palette, gradient,
                                    hex_to_rgb, rgb_to_hex, shift_hue)
from image_pipeline.prompt import expand_prompt, merge_prompts, prompt_warnings
from image_pipeline.style import blend_styles, get_style, recommend_style, style_names
from image_pipeline.templates import render_template, template_names, template_variables
from image_pipeline.utils import (chunked, clamp, dedupe_preserve_order,
                                  deterministic_seed, escape_xml, human_bytes,
                                  slugify, stable_hash)
from image_pipeline.validation import validate_batch, validate_request_data
from image_pipeline.errors import ValidationError


class TestUtils(unittest.TestCase):
    def test_clamp(self):
        self.assertEqual(clamp(5, 0, 3), 3)
        self.assertEqual(clamp(-1, 0, 3), 0)

    def test_slugify(self):
        self.assertEqual(slugify("A Calm Ocean!"), "a-calm-ocean")
        self.assertEqual(slugify("!!!"), "untitled")

    def test_stable_hash_deterministic(self):
        self.assertEqual(stable_hash("x"), stable_hash("x"))
        self.assertNotEqual(stable_hash("x"), stable_hash("y"))

    def test_deterministic_seed(self):
        self.assertEqual(deterministic_seed("a", 1), deterministic_seed("a", 1))

    def test_chunked(self):
        self.assertEqual(chunked([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])
        with self.assertRaises(ValueError):
            chunked([1], 0)

    def test_dedupe(self):
        self.assertEqual(dedupe_preserve_order(["A", "a", "b"]), ["A", "b"])

    def test_human_bytes(self):
        self.assertEqual(human_bytes(512), "512 B")
        self.assertIn("KiB", human_bytes(2048))

    def test_escape_xml(self):
        self.assertEqual(escape_xml('<a & "b">'), "&lt;a &amp; &quot;b&quot;&gt;")


class TestPalette(unittest.TestCase):
    def test_get_palette(self):
        self.assertGreaterEqual(len(get_palette("ocean")), 4)

    def test_unknown_palette(self):
        with self.assertRaises(ValidationError):
            get_palette("nope")

    def test_hex_round_trip(self):
        self.assertEqual(rgb_to_hex(hex_to_rgb("#ff8800")), "#ff8800")
        self.assertEqual(hex_to_rgb("#f80"), (255, 136, 0))

    def test_invalid_hex(self):
        with self.assertRaises(ValidationError):
            hex_to_rgb("zzzzzz")

    def test_blend_endpoints(self):
        self.assertEqual(blend("#000000", "#ffffff", 0), "#000000")
        self.assertEqual(blend("#000000", "#ffffff", 1), "#ffffff")

    def test_gradient_length(self):
        self.assertEqual(len(gradient(get_palette("sunset"), 9)), 9)
        self.assertEqual(gradient(["#111111"], 3), ["#111111"] * 3)
        self.assertEqual(gradient(["#111111"], 0), [])

    def test_contrast(self):
        self.assertGreater(contrast_ratio("#000000", "#ffffff"), 20)
        self.assertEqual(best_text_color("#000000"), "#ffffff")
        self.assertEqual(best_text_color("#ffffff"), "#000000")

    def test_hue_tools(self):
        self.assertNotEqual(shift_hue("#ff0000", 120), "#ff0000")
        self.assertEqual(len(analogous("#ff0000", 3)), 3)
        self.assertTrue(complementary("#ff0000").startswith("#"))

    def test_describe(self):
        info = describe_palette("forest")
        self.assertEqual(info["name"], "forest")
        self.assertEqual(len(info["gradient_9"]), 9)


class TestPrompt(unittest.TestCase):
    def test_parse_basics(self):
        parsed = parse_prompt("a calm ocean at sunset #seascape")
        self.assertIn("ocean", parsed.keywords)
        self.assertEqual(parsed.tags, ["seascape"])
        self.assertEqual(parsed.category, "seascape")
        self.assertIn("calm", parsed.mood_terms)

    def test_weights(self):
        parsed = parse_prompt("(red fox:1.4) in snow")
        self.assertEqual(parsed.weights["red fox"], 1.4)
        self.assertIn("red fox", parsed.clean)

    def test_negative_terms(self):
        parsed = parse_prompt("a city", "blurry, dark")
        self.assertEqual(parsed.negative_terms, ["blurry", "dark"])

    def test_expand_adds_detail(self):
        expanded = expand_prompt("a mountain", "photorealistic")
        self.assertIn("natural light", expanded)

    def test_warnings_short_and_overlap(self):
        warnings = prompt_warnings("cat", "cat")
        self.assertTrue(any("short" in w for w in warnings))
        self.assertTrue(any("both" in w for w in warnings))

    def test_merge_prompts(self):
        self.assertEqual(merge_prompts("a cat", "a cat", "in snow"),
                         "a cat, in snow")

    def test_richness_bounds(self):
        parsed = parse_prompt("detailed cinematic vivid dramatic mountain landscape")
        self.assertLessEqual(parsed.richness, 100)
        self.assertGreater(parsed.richness, 0)


class TestStyleAndTemplates(unittest.TestCase):
    def test_styles_exist(self):
        self.assertIn("abstract", style_names())
        self.assertEqual(get_style("poster").shape_bias, "rects")

    def test_unknown_style(self):
        with self.assertRaises(ValidationError):
            get_style("nope")

    def test_recommend(self):
        self.assertEqual(recommend_style("cosmos"), "cosmic")
        self.assertEqual(recommend_style("general", ["minimal"]), "minimal")

    def test_blend_styles(self):
        blended = blend_styles("minimal", "poster", 0.5)
        self.assertIn("+", blended.name)
        self.assertGreater(blended.density, get_style("minimal").density)

    def test_templates(self):
        self.assertIn("landscape", template_names())
        self.assertIn("subject", template_variables("landscape"))
        text = render_template("landscape", {"subject": "alpine"})
        self.assertIn("alpine", text)

    def test_template_missing_variable(self):
        with self.assertRaises(ValidationError):
            render_template("landscape", {})


class TestModelsValidation(unittest.TestCase):
    def test_dimensions_aspect(self):
        dims = Dimensions.from_aspect("wide", 1600)
        self.assertEqual(dims.width, 1600)
        self.assertEqual(dims.height, 900)
        self.assertAlmostEqual(dims.aspect_ratio, 16 / 9, places=3)

    def test_dimensions_scaled(self):
        self.assertEqual(Dimensions(100, 50).scaled(2).width, 200)

    def test_request_seed_and_fingerprint(self):
        req = GenerationRequest(prompt="a calm ocean")
        self.assertEqual(req.resolved_seed(), req.resolved_seed())
        self.assertEqual(len(req.fingerprint), 16)
        self.assertEqual(req.slug, "a-calm-ocean")

    def test_request_round_trip(self):
        req = GenerationRequest(prompt="x y z", seed=7, tags=["a"])
        clone = GenerationRequest.from_dict(req.to_dict())
        self.assertEqual(clone.seed, 7)
        self.assertEqual(clone.tags, ["a"])

    def test_validation_ok(self):
        self.assertEqual(validate_request_data({"prompt": "a calm ocean scene"}), [])

    def test_validation_errors_collected(self):
        errors = validate_request_data({"prompt": "", "width": 63, "style": "nope",
                                        "count": 99, "output_format": "png"})
        self.assertGreaterEqual(len(errors), 5)

    def test_validation_multiple_of_eight(self):
        errors = validate_request_data({"prompt": "ok prompt here", "width": 100})
        self.assertTrue(any("multiple of 8" in e for e in errors))

    def test_validate_batch(self):
        self.assertTrue(validate_batch([{"prompt": "a b c"}]))
        with self.assertRaises(ValidationError):
            validate_batch([{"prompt": ""}])


if __name__ == "__main__":
    unittest.main()
