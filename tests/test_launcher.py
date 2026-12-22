"""Check the shipped artwork without requiring the SDK or macOS fonts."""

import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "source" / "SystemAssets"


class LauncherTests(unittest.TestCase):
    def load_image(self, name, size, mode="1"):
        with Image.open(ASSETS / name) as image:
            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.size, size)
            self.assertEqual(image.mode, mode)
            return image.copy()

    def test_metadata_and_icon(self):
        info = (ROOT / "source/pdxinfo").read_text().splitlines()
        self.assertIn("imagePath=SystemAssets", info)
        icon = self.load_image("icon.png", (32, 32), "RGBA")
        self.assertEqual(set(icon.getchannel("A").getdata()), {0, 255})

    def test_wind_up_and_hold(self):
        folder = ASSETS / "card-highlighted"
        intro, hold = (folder / "animation.txt").read_text().splitlines()
        steps = range(1, 11)
        self.assertEqual(intro, "introFrames = " + ", ".join(f"{i}x2" for i in steps))
        self.assertEqual(hold, "frames = 10")
        self.assertEqual(set(folder.glob("*.png")), {folder / f"{i}.png" for i in steps})
        frames = [self.load_image(folder / f"{i}.png", (350, 155)) for i in steps]
        ink = [frame.histogram()[0] for frame in frames]
        self.assertEqual(ink, sorted(set(ink)))
        card = self.load_image("card.png", (350, 155))
        self.assertEqual(frames[-1].tobytes(), card.tobytes())

    def test_launch_image_matches_ready_screen(self):
        launch = self.load_image("launchImage.png", (400, 240))
        with Image.open(ROOT / "docs/screenshot.png") as screen:
            expected = screen.convert("L").point(lambda x: 255 if x > 128 else 0).convert("1")
        self.assertEqual(launch.tobytes(), expected.tobytes())
