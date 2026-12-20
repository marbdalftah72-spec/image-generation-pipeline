import unittest

from image_pipeline.composition import compose, scene_stats
from image_pipeline.filters import (apply_filter, box_blur, brightness,
                                    contrast, filter_names, grayscale, invert,
                                    posterize, sepia, threshold, tint)
from image_pipeline.palette import get_palette
from image_pipeline.renderer_ppm import (parse_ppm_header, pixels_to_ppm,
                                         render_pixels, render_ppm)
from image_pipeline.renderer_svg import render_svg
from image_pipeline.style import get_style

PIXELS = [[(255, 0, 0), (0, 255, 0)], [(0, 0, 255), (255, 255, 255)]]


def make_scene(style="abstract", seed=42):
    return compose(512, 512, get_palette("sunset"), get_style(style), seed,
                   title="A <calm> ocean & sky")


class TestComposition(unittest.TestCase):
    def test_deterministic(self):
        a, b = make_scene(), make_scene()
        self.assertEqual([s.to_dict() for s in a.shapes],
                         [s.to_dict() for s in b.shapes])

    def test_seed_changes_scene(self):
        a, b = make_scene(seed=1), make_scene(seed=2)
        self.assertNotEqual([s.x for s in a.shapes], [s.x for s in b.shapes])

    def test_scene_stats(self):
        stats = scene_stats(make_scene())
        self.assertGreater(stats["shape_count"], 10)
        self.assertTrue(stats["by_kind"])

    def test_pixel_style_snaps_to_grid(self):
        scene = make_scene(style="pixel")
        self.assertTrue(all(s.kind == "rect" for s in scene.shapes))

    def test_density_affects_count(self):
        sparse = make_scene(style="minimal")
        dense = make_scene(style="cosmic")
        self.assertLess(sparse.shape_count, dense.shape_count)


class TestSvg(unittest.TestCase):
    def test_svg_structure(self):
        svg = render_svg(make_scene(), get_style("abstract"), seed=42)
        self.assertIn("<svg", svg)
        self.assertIn("linearGradient", svg)
        self.assertIn('width="512"', svg)

    def test_svg_escapes_title(self):
        svg = render_svg(make_scene(), get_style("abstract"))
        self.assertIn("&lt;calm&gt;", svg)
        self.assertNotIn("<calm>", svg)

    def test_svg_deterministic(self):
        scene = make_scene()
        self.assertEqual(render_svg(scene, get_style("abstract"), seed=1),
                         render_svg(scene, get_style("abstract"), seed=1))

    def test_svg_without_title(self):
        svg = render_svg(make_scene(), get_style("minimal"), include_title=False)
        self.assertNotIn("<text", svg)


class TestPpm(unittest.TestCase):
    def test_render_ppm_header(self):
        data = render_ppm(make_scene())
        header = parse_ppm_header(data)
        self.assertEqual(header["format"], "P6")
        self.assertGreater(header["width"], 0)

    def test_pixels_dimensions(self):
        pixels = render_pixels(make_scene(), max_dimension=128)
        self.assertEqual(len(pixels), 128)
        self.assertEqual(len(pixels[0]), 128)

    def test_pixels_to_ppm_size(self):
        data = pixels_to_ppm(PIXELS)
        self.assertTrue(data.startswith(b"P6\n2 2\n255\n"))
        self.assertEqual(len(data), len(b"P6\n2 2\n255\n") + 12)

    def test_parse_bad_ppm(self):
        with self.assertRaises(ValueError):
            parse_ppm_header(b"not an image")


class TestFilters(unittest.TestCase):
    def test_grayscale(self):
        out = grayscale(PIXELS)
        self.assertEqual(out[0][0][0], out[0][0][1])

    def test_invert_twice(self):
        self.assertEqual(invert(invert(PIXELS)), PIXELS)

    def test_brightness_and_contrast(self):
        self.assertEqual(brightness([[(100, 100, 100)]], 2)[0][0], (200, 200, 200))
        self.assertEqual(contrast([[(128, 128, 128)]], 2)[0][0], (128, 128, 128))

    def test_sepia_and_tint(self):
        self.assertNotEqual(sepia(PIXELS), PIXELS)
        self.assertNotEqual(tint(PIXELS, "#0000ff", 1.0)[0][0], PIXELS[0][0])

    def test_posterize_and_threshold(self):
        self.assertEqual(threshold([[(200, 200, 200)]])[0][0], (255, 255, 255))
        with self.assertRaises(ValueError):
            posterize(PIXELS, levels=1)

    def test_blur_preserves_shape(self):
        out = box_blur(PIXELS)
        self.assertEqual((len(out), len(out[0])), (2, 2))

    def test_apply_filter_dispatch(self):
        self.assertIn("grayscale", filter_names())
        self.assertEqual(apply_filter(PIXELS, "invert"), invert(PIXELS))
        with self.assertRaises(ValueError):
            apply_filter(PIXELS, "nope")


if __name__ == "__main__":
    unittest.main()
