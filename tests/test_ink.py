"""Synthetic pixel fixtures only. The report CLI does not require Pillow."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/ux-spine/scripts'))
import ink


@unittest.skipIf(Image is None, "optional Pillow dependency")
class InkTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("RGBA", (20, 24), (10, 30, 40, 255))
        self.image.paste((10, 80, 40, 255), (7, 11, 12, 17))
        self.image.putpixel((5, 10), (59, 30, 40, 255))
        self.box = (4, 6, 16, 22)
        self.bg = (10, 30, 40)

    def test_original_space_and_inclusive_threshold(self):
        m = ink.measure(self.image, self.box, self.bg, 50)
        self.assertEqual(m["bounds_px"], [7, 11, 12, 17])
        self.assertEqual(m["center_px"], [9.5, 14])
        self.assertFalse(m["touches_edge"])
        self.assertEqual(ink.measure(self.image, self.box, self.bg, 49)["bounds_px"][0], 5)
        self.assertTrue(ink.measure(self.image, (7, 8, 15, 16), self.bg, 50)["touches_edge"])

    def test_invalid_measurements(self):
        for box, bg, threshold in [
            ((-1, 2, 9, 12), self.bg, 3), ((1, 1, 2, 25), self.bg, 3),
            ((1, 3, 1, 4), self.bg, 3), (self.box, (-1, 20, 10), 3),
            (self.box, self.bg, 0), (self.box, self.bg, 256), (self.box, self.bg, 51)
        ]:
            with self.subTest(box=box, bg=bg, threshold=threshold), self.assertRaises(ValueError):
                ink.measure(self.image, box, bg, threshold)

    def test_transparency(self):
        self.image.putpixel((1, 2), (10, 30, 40, 0))
        ink.measure(self.image, self.box, self.bg, 50)
        self.image.putpixel((8, 12), (10, 80, 40, 127))
        with self.assertRaisesRegex(ValueError, "透明"):
            ink.measure(self.image, self.box, self.bg, 50)

    def test_cli_no_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "sample.png"
            self.image.save(f)
            original = f.read_bytes()
            cmd = [sys.executable, '-B', ink.__file__, str(f), '--box', *map(str, self.box),
                   '--bg', *map(str, self.bg), '--delta', '50']
            self.assertEqual(json.loads(subprocess.check_output(cmd))["bounds_px"], [7, 11, 12, 17])
            self.assertEqual(f.read_bytes(), original)
            self.assertEqual(list(f.parent.iterdir()), [f])
