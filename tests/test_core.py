"""Core and exporter tests for ascii-animation-tools.

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import converter as c  # noqa: E402
from exporters import EXPORT_FORMATS, FORMAT_EXTENSIONS, export_media, ensure_output_path  # noqa: E402
from exporters.python_script import estimate_script_size  # noqa: E402
from exporters.shell import _encode_printf_b, _row_argument, _sh_single_quote  # noqa: E402


SPECIAL_CHARSET = "@'\"\\$`;%&|<>(){}[]*?!#~^+=:-. /_,"
TRICKY_TEXT = "a'b\"c\\d$e`f;g%h&i|j<k>l(m)n{o}p[q]r*s?t!u#v~w^x+y=z:-. /_,"


class _FrameSource:
    """Minimal FrameSequence stand-in that yields one hand-built ASCIIFrame.

    Ink-coverage calibrated ramps map glyphs of equal density onto the same
    character, so a luminance ramp can no longer force every tricky charset
    character to appear; the escaping tests build the frame directly instead.
    """

    def __init__(self, frame: c.ASCIIFrame, path: Path):
        self.frame = frame
        self.kind = "image"
        self.cols = frame.cols
        self.rows = frame.rows
        self.total_frames = 1
        self.truncated = False
        self.notes: list[str] = []
        self.fps = 0.0
        self.info = c.MediaInfo(path=str(path), kind="image", width=frame.cols, height=frame.rows)

    def iter_frames(self, progress=None, cancel_event=None):
        yield self.frame

    def first_frame(self, progress=None, cancel_event=None):
        return self.frame


def _find_bash() -> str | None:
    """Find a POSIX bash (Git Bash on Windows), never the WSL stub."""
    candidates: list[str] = []
    env_bash = os.environ.get("ASCII_ANIMATION_TEST_BASH")
    if env_bash:
        candidates.append(env_bash)
    if os.name == "nt":
        candidates += [
            r"C:\Program Files\Git\bin\bash.exe",
            r"C:\Program Files\Git\usr\bin\bash.exe",
        ]
        portable = Path.home() / ".workbuddy-ai" / "binaries" / "PortableGit"
        candidates += [str(p) for p in sorted(portable.glob("versions/*/bin/bash.exe"), reverse=True)]
    which = shutil.which("bash")
    if which and "system32" not in which.lower() and "windowsapps" not in which.lower():
        candidates.append(which)
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    return None


class ConverterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory(prefix="ascii_tools_test_")
        cls.dir = Path(cls._tmp.name)

        # Colourful gradient image (96x54)
        width, height = 96, 54
        xs = np.linspace(0, 1, width)[None, :]
        ys = np.linspace(0, 1, height)[:, None]
        arr = np.zeros((height, width, 3), dtype=np.uint8)
        arr[..., 0] = ((np.sin(xs * 6.28) * 0.5 + 0.5) * 255).astype(np.uint8)
        arr[..., 1] = (ys * 255).astype(np.uint8)
        arr[..., 2] = ((1 - xs) * 200 + 40).astype(np.uint8)
        cls.gradient = cls.dir / "gradient.png"
        Image.fromarray(arr, "RGB").save(cls.gradient)
        for suffix, fmt in ((".jpg", "JPEG"), (".webp", "WEBP"), (".bmp", "BMP")):
            Image.fromarray(arr, "RGB").save(cls.dir / f"gradient{suffix}", format=fmt)

        # Transparent PNG
        rgba = Image.new("RGBA", (48, 27), (0, 0, 0, 0))
        ImageDraw.Draw(rgba).ellipse([12, 4, 36, 23], fill=(255, 80, 80, 255))
        cls.alpha = cls.dir / "alpha.png"
        rgba.save(cls.alpha)

        # Animated GIF input
        frames = []
        for i in range(3):
            frame = Image.new("RGB", (48, 27), (10, 20, 40))
            ImageDraw.Draw(frame).rectangle([4 + i * 10, 5, 18 + i * 10, 20], fill=(255, 180 - i * 30, 40 + i * 50))
            frames.append(frame)
        cls.anim_gif = cls.dir / "anim.gif"
        frames[0].save(cls.anim_gif, save_all=True, append_images=frames[1:], duration=100, loop=0)

        # One frame that uses every tricky charset character (quotes, backslash,
        # $, backtick, ...), wrapped in a minimal FrameSequence stand-in.
        n = len(SPECIAL_CHARSET)
        chars = np.array([list(SPECIAL_CHARSET)], dtype="<U1")
        colours = np.tile(np.linspace(48, 232, n, dtype=np.uint8)[:, None], (1, 3))[None, :, :]
        cls.allchars_frame = c.ASCIIFrame(
            chars=chars,
            colors=colours,
            char_indices=np.arange(n, dtype=np.int32)[None, :],
            background=None,
        )
        cls.allchars = cls.dir / "allchars.png"
        cls.allchars_source = _FrameSource(cls.allchars_frame, cls.allchars)

        # Generated test videos (optional if FFmpeg is unavailable)
        cls.ffmpeg = c.find_ffmpeg()
        cls.moving = cls.dir / "moving.mp4"
        cls.noaudio = cls.dir / "noaudio.mp4"
        cls.vfr = cls.dir / "vfr.mp4"
        cls.still = cls.dir / "still.mp4"
        if cls.ffmpeg:
            cls._make_video(
                [
                    "-f", "lavfi", "-i", "testsrc2=size=96x54:rate=12:duration=1",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(cls.moving),
                ]
            )
            cls._make_video(
                [
                    "-f", "lavfi", "-i", "testsrc2=size=96x54:rate=12:duration=1",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(cls.noaudio),
                ]
            )
            # 20 frames at 10 fps, then 30 fps -> average fps != base fps (VFR)
            cls._make_video(
                [
                    "-f", "lavfi", "-i", "testsrc2=size=64x36:rate=30:duration=3",
                    "-vf", "setpts='if(lt(N,20), N/10/TB, 2+(N-20)/30/TB)'",
                    "-fps_mode", "vfr", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    str(cls.vfr),
                ]
            )
            # 6 identical frames at 12 fps: every frame is a duplicate of frame 0.
            # Lossless x264 (-crf 0) guarantees the decoded frames are byte-identical.
            cls._make_video(
                [
                    "-loop", "1", "-framerate", "12", "-t", "0.5", "-i", str(cls.gradient),
                    "-c:v", "libx264", "-crf", "0", "-pix_fmt", "yuv420p", str(cls.still),
                ]
            )

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    @classmethod
    def _make_video(cls, args: list[str]) -> bool:
        try:
            proc = subprocess.run(
                [cls.ffmpeg, "-y", "-hide_banner", "-loglevel", "error", *args],
                capture_output=True,
                timeout=60,
            )
            return proc.returncode == 0
        except Exception:
            return False

    def setUp(self) -> None:
        self._env_backup = {k: os.environ.get(k) for k in ("ASCII_ANIMATION_GIF_WRITER", "ASCII_ANIMATION_BACKEND")}
        for key in self._env_backup:
            os.environ.pop(key, None)

    def tearDown(self) -> None:
        for key, value in self._env_backup.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def _require_video(self) -> None:
        if not self.ffmpeg or not self.moving.exists():
            self.skipTest("FFmpeg 不可用，跳过视频测试")

    # ------------------------------------------------------------------
    # Core mapping / rendering
    # ------------------------------------------------------------------

    def test_charset_validation(self) -> None:
        self.assertEqual(c.normalize_charset(" .:-"), " .:-")  # leading space is valid
        for bad in ("", "   ", "@%\n#", "abc\tdef", "x" * 97):
            with self.assertRaises(ValueError):
                c.normalize_charset(bad)
        self.assertEqual(c.normalize_charset("ab" * 48), "ab" * 48)

    def test_compute_grid(self) -> None:
        self.assertEqual(c.compute_grid(640, 360, 100), (100, 28))
        self.assertEqual(c.compute_grid(1000, 1000, 100), (100, 50))
        self.assertEqual(c.compute_grid(100, 10000, 100)[1], c.MAX_ROWS)
        with self.assertRaises(ValueError):
            c.compute_grid(0, 10, 100)

    def test_frame_to_ascii_mapping_and_adjustments(self) -> None:
        gray = np.array([[[0, 0, 0], [128, 128, 128], [255, 255, 255]]], dtype=np.uint8)
        frame = c.frame_to_ascii(gray, c.DEFAULT_CHARSET)
        self.assertEqual(frame.chars.shape, (1, 3))
        self.assertEqual(frame.chars[0, 0], c.DEFAULT_CHARSET[-1])  # dark -> sparse '.'
        self.assertEqual(frame.chars[0, 2], c.DEFAULT_CHARSET[0])  # bright -> dense '@'
        self.assertEqual(frame.char_indices[0, 0], len(c.DEFAULT_CHARSET) - 1)
        self.assertEqual(frame.char_indices[0, 2], 0)
        np.testing.assert_array_equal(frame.colors, gray)

        # Glyphs are picked by measured ink coverage, so brightness is compared
        # through the density of the chosen glyph rather than its ramp index.
        cov = c.glyph_coverages(c.DEFAULT_CHARSET)

        def density(f: c.ASCIIFrame) -> np.ndarray:
            return cov[f.char_indices]

        brighter = c.frame_to_ascii(gray, c.DEFAULT_CHARSET, brightness=0.3)
        self.assertTrue(np.all(density(brighter) >= density(frame) - 1e-6))
        self.assertTrue(np.any(density(brighter) > density(frame) + 1e-6))

        ramp = np.array([[[50, 50, 50], [128, 128, 128], [200, 200, 200]]], dtype=np.uint8)
        base = c.frame_to_ascii(ramp, c.DEFAULT_CHARSET)
        higher_contrast = c.frame_to_ascii(ramp, c.DEFAULT_CHARSET, contrast=2.0)
        # More contrast pushes the dark cell darker (sparser); the bright cell is
        # already on the densest glyph '@' and stays there.
        self.assertLess(density(higher_contrast)[0, 0], density(base)[0, 0])
        self.assertEqual(base.chars[0, 2], c.DEFAULT_CHARSET[0])
        self.assertEqual(higher_contrast.chars[0, 2], c.DEFAULT_CHARSET[0])

        with self.assertRaises(ValueError):
            c.frame_to_ascii(np.zeros((2, 2), dtype=np.uint8))

    def test_glyph_choice_follows_measured_ink_coverage(self) -> None:
        cov = c.glyph_coverages(c.DEFAULT_CHARSET)
        self.assertEqual(cov.shape, (len(c.DEFAULT_CHARSET),))
        # '@' inks a large part of its cell, '.' only a sliver: a ramp index is
        # far from linear in ink, which is exactly why it is measured.
        self.assertGreater(cov[0], 0.35)
        self.assertLess(cov[-1], 0.08)
        self.assertLess(float(np.mean(cov)), 0.2)

        # A luminance ramp picks monotonically denser glyphs.
        ramp = np.tile(np.arange(0, 256, 4, dtype=np.uint8)[None, :, None], (3, 1, 3))
        frame = c.frame_to_ascii(ramp, c.DEFAULT_CHARSET)
        chosen = cov[frame.char_indices[1]]
        self.assertTrue(np.all(np.diff(chosen) >= -1e-6))
        self.assertGreater(chosen[-1] - chosen[0], 0.3)

        # Mid-tones must land on a dense glyph (the old linear index mapping
        # sent 50% grey to '+', which only inks ~16% of its cell).
        grey = np.full((1, 3, 3), 128, dtype=np.uint8)
        mid = c.frame_to_ascii(grey, c.DEFAULT_CHARSET, remove_background=False)
        self.assertGreaterEqual(float(cov[mid.char_indices[0, 0]]), 0.4)
        self.assertEqual(mid.chars[0, 0], "@")

        # The ramp order does not matter: a sparse-to-dense ramp picks the same
        # glyph for the same tone because matching uses measured coverage.
        reversed_ramp = c.frame_to_ascii(
            grey, " .:-=+*#%@", remove_background=False
        )
        self.assertEqual(reversed_ramp.chars[0, 0], "@")

        # A single-character ramp paints every cell with that character.
        single = c.frame_to_ascii(ramp, "#")
        self.assertTrue(np.all(single.chars == "#"))

    def test_monochrome_mode_paints_white_glyphs_only(self) -> None:
        rgb = np.array([[[200, 40, 40], [10, 200, 90], [30, 60, 220]]], dtype=np.uint8)
        colour = c.frame_to_ascii(rgb, c.DEFAULT_CHARSET)
        mono = c.frame_to_ascii(rgb, c.DEFAULT_CHARSET, monochrome=True)
        # Same glyphs, but every glyph is white and the colours are dropped.
        np.testing.assert_array_equal(mono.chars, colour.chars)
        self.assertTrue(np.all(mono.colors == 255))
        np.testing.assert_array_equal(colour.colors, rgb)

        image = np.asarray(c.render_ascii_frame(mono, c.DEFAULT_CHARSET, c.HD_STYLE))
        self.assertTrue(np.array_equal(image[..., 0], image[..., 1]))
        self.assertTrue(np.array_equal(image[..., 1], image[..., 2]))
        self.assertEqual(int(image.max()), 255)

        # Settings carry the flag through the whole export pipeline.
        settings = c.ConversionSettings(width=20, monochrome=True).validated()
        self.assertTrue(settings.monochrome)
        self.assertFalse(c.ConversionSettings().validated().monochrome)
        mono_frame = c.prepare_source(self.gradient, settings).first_frame()
        colour_frame = c.prepare_source(self.gradient, c.ConversionSettings(width=20)).first_frame()
        self.assertTrue(np.all(mono_frame.colors == 255))
        self.assertFalse(np.array_equal(mono_frame.colors, colour_frame.colors))

        # A detected background stays black (spaces carry no ink).
        bordered = np.full((6, 6, 3), 250, dtype=np.uint8)
        bordered[2:4, 2:4] = (20, 120, 220)
        mono_bg = c.frame_to_ascii(bordered, c.DEFAULT_CHARSET, monochrome=True)
        self.assertEqual(mono_bg.chars[0, 0], " ")
        self.assertTrue(np.all(mono_bg.colors[0, 0] == 0))
        self.assertTrue(np.all(mono_bg.colors[2, 2] == 255))

    def test_color_runs_roundtrip(self) -> None:
        rgb = np.zeros((6, 20, 3), dtype=np.uint8)
        rgb[..., 0] = np.arange(20, dtype=np.uint8)[None, :] * 10
        rgb[..., 1] = 80
        frame = c.frame_to_ascii(rgb, " .:-=+*#%@")
        runs = c.frame_color_runs(frame, levels=16)
        self.assertEqual(len(runs), frame.rows)
        for row_index, row_runs in enumerate(runs):
            joined = "".join(run[-1] for run in row_runs)
            self.assertEqual(joined, "".join(frame.chars[row_index].tolist()))
            for run in row_runs:
                self.assertEqual(len(run), 4)
                self.assertTrue(all(0 <= value <= 255 for value in run[:3]))

    def test_render_ascii_frame_uses_glyph_atlas(self) -> None:
        rgb = np.tile(np.linspace(0, 255, 24, dtype=np.uint8)[None, :, None], (10, 1, 3))
        frame = c.frame_to_ascii(rgb, c.DEFAULT_CHARSET)
        atlas = c.get_glyph_atlas(c.DEFAULT_CHARSET, c.HD_STYLE)
        self.assertIs(atlas, c.get_glyph_atlas(c.DEFAULT_CHARSET, c.HD_STYLE))
        self.assertEqual(atlas.masks.shape, (len(set(c.DEFAULT_CHARSET)), c.HD_STYLE.cell_height, c.HD_STYLE.cell_width))
        image = c.render_ascii_frame(frame, c.DEFAULT_CHARSET, c.HD_STYLE)
        self.assertEqual(image.mode, "RGB")
        self.assertEqual(image.size, (24 * c.HD_STYLE.cell_width, 10 * c.HD_STYLE.cell_height))
        pixels = np.asarray(image)
        self.assertGreater(len(np.unique(pixels.reshape(-1, 3), axis=0)), 20)
        # GIF style has smaller cells
        gif_image = c.render_ascii_frame(frame, c.DEFAULT_CHARSET, c.GIF_STYLE)
        self.assertEqual(gif_image.size, (24 * c.GIF_STYLE.cell_width, 10 * c.GIF_STYLE.cell_height))

    def test_background_is_removed_to_black_spaces(self) -> None:
        import json

        # White background with a red block in the centre (the "chick on white"
        # case): the whole background must become black spaces.
        rgb = np.full((12, 24, 3), 255, dtype=np.uint8)
        rgb[4:8, 8:16] = (220, 40, 40)
        self.assertEqual(c.detect_background_color(rgb), (255, 255, 255))

        frame = c.frame_to_ascii(rgb, c.DEFAULT_CHARSET)
        self.assertIsNotNone(frame.background)
        self.assertEqual(frame.background.shape, (12, 24))
        for cell in ((0, 0), (0, 23), (11, 0), (11, 23)):
            self.assertEqual(frame.chars[cell], " ")
            np.testing.assert_array_equal(frame.colors[cell], (0, 0, 0))
            self.assertTrue(frame.background[cell])
        self.assertEqual(int(frame.background.sum()), 12 * 24 - 4 * 8)
        # the subject keeps its glyph and its source colour
        self.assertNotEqual(frame.chars[5, 10], " ")
        np.testing.assert_array_equal(frame.colors[5, 10], (220, 40, 40))
        self.assertFalse(frame.background[5, 10])

        # rendered bitmap: background cells are pure black, subject cells have ink
        image = c.render_ascii_frame(frame, c.DEFAULT_CHARSET, c.GIF_STYLE)
        pixels = np.asarray(image)
        cw, ch = c.GIF_STYLE.cell_width, c.GIF_STYLE.cell_height
        self.assertEqual(int(pixels[:ch, :cw].max()), 0)
        self.assertEqual(int(pixels[-ch:, -cw:].max()), 0)
        self.assertGreater(int(pixels[4 * ch:8 * ch, 8 * cw:16 * cw].max()), 0)

        # runs used by the preview / HTML / Shell: background rows are spaces in black
        runs = c.frame_color_runs(frame, levels=32)
        self.assertEqual(runs[0], [(0, 0, 0, " " * 24)])
        self.assertEqual(runs[11], [(0, 0, 0, " " * 24)])
        self.assertEqual(runs[5][0], (0, 0, 0, " " * 8))
        self.assertEqual(runs[5][-1], (0, 0, 0, " " * 8))
        self.assertEqual(
            "".join(run[3] for run in runs[5]),
            " " * 8 + "".join(frame.chars[5, 8:16].tolist()) + " " * 8,
        )

        # remove_background=False restores the old glyph-everywhere mapping
        kept = c.frame_to_ascii(rgb, c.DEFAULT_CHARSET, remove_background=False)
        self.assertIsNone(kept.background)
        self.assertEqual(kept.chars[0, 0], c.DEFAULT_CHARSET[0])
        np.testing.assert_array_equal(kept.colors[0, 0], (255, 255, 255))

        # Dark-background ASCII-like source (flower_example.gif style): the dark
        # canvas becomes spaces, glyph cells that deviate from it survive.
        dark = np.empty((10, 20, 3), dtype=np.uint8)
        dark[...] = (12, 15, 22)
        dark[4, 5] = (12, 18, 26)       # within BG_TOLERANCE -> background
        dark[4, 6] = (90, 200, 150)     # glyph cell -> kept
        self.assertEqual(c.detect_background_color(dark), (12, 15, 22))
        dark_frame = c.frame_to_ascii(dark, c.DEFAULT_CHARSET)
        self.assertEqual(dark_frame.chars[4, 5], " ")
        np.testing.assert_array_equal(dark_frame.colors[4, 5], (0, 0, 0))
        self.assertNotEqual(dark_frame.chars[4, 6], " ")
        np.testing.assert_array_equal(dark_frame.colors[4, 6], (90, 200, 150))
        self.assertEqual(int(dark_frame.background.sum()), 10 * 20 - 1)

        # Non-uniform borders (gradients, photos, full-bleed scenes) are untouched
        gradient = np.tile(np.linspace(0, 255, 24, dtype=np.uint8)[None, :, None], (10, 1, 3))
        self.assertIsNone(c.detect_background_color(gradient))
        gradient_frame = c.frame_to_ascii(gradient, c.DEFAULT_CHARSET)
        self.assertIsNone(gradient_frame.background)
        self.assertTrue(np.all(gradient_frame.chars != " "))

        mixed = np.zeros((12, 20, 3), dtype=np.uint8)
        mixed[:4, :] = 255  # bright title bar: only 26/60 border cells match
        self.assertIsNone(c.detect_background_color(mixed))
        self.assertIsNone(c.frame_to_ascii(mixed, c.DEFAULT_CHARSET).background)

        # End to end: PNG corner is pure black and HTML background rows are spaces
        white_bg = Image.new("RGB", (96, 54), (255, 255, 255))
        ImageDraw.Draw(white_bg).rectangle([32, 18, 64, 40], fill=(20, 60, 200))
        white_path = self.dir / "white_bg.png"
        white_bg.save(white_path)
        settings = c.ConversionSettings(width=32)
        source = c.prepare_source(white_path, settings)

        png_out = self.dir / "white_bg.png"
        export_media("PNG", png_out, source, settings)
        with Image.open(png_out) as exported:
            out_pixels = np.asarray(exported.convert("RGB"))
        hd = c.HD_STYLE
        self.assertEqual(int(out_pixels[:hd.cell_height, :hd.cell_width].max()), 0)
        self.assertGreater(int(out_pixels[2 * hd.cell_height:7 * hd.cell_height, 11 * hd.cell_width:21 * hd.cell_width].max()), 0)

        html_out = self.dir / "white_bg.html"
        export_media("HTML", html_out, source, settings)
        text = html_out.read_text(encoding="utf-8")
        self.assertIn("background: #000000;", text)
        section = text.split("const FRAMES = [", 1)[1].split("\n  ];", 1)[0].strip().rstrip(",")
        rows = json.loads(section)
        self.assertEqual(len(rows), source.rows)
        self.assertEqual(rows[0], [[0, " " * source.cols]])

    def test_textured_background_is_detected_and_can_be_switched_off(self) -> None:
        # Softly lit, textured table (meme.gif style): the border drifts by
        # roughly +-18/255 around a bluish grey, so no single colour matches
        # it within BG_TOLERANCE, but the whole border is one colour family.
        rng = np.random.default_rng(7)
        rows, cols = 20, 40
        ys = np.linspace(0, 1, rows)[:, None]
        xs = np.linspace(0, 1, cols)[None, :]
        drift = 12.0 * np.sin(xs * 2 * np.pi * 1.3 + 0.4) + 10.0 * (ys - 0.5) * 2
        rgb = np.empty((rows, cols, 3), dtype=np.float32)
        rgb[..., 0] = 90 + drift + rng.integers(-5, 6, (rows, cols))
        rgb[..., 1] = 98 + drift * 0.8 + rng.integers(-5, 6, (rows, cols))
        rgb[..., 2] = 102 - drift * 0.5 + rng.integers(-5, 6, (rows, cols))
        rgb = np.clip(rgb, 0, 255).astype(np.uint8)
        rgb[5:15, 12:28] = (230, 160, 60)  # warm subject block
        rgb[8:11, 18:22] = (92, 99, 101)  # background-coloured patch inside the subject
        rgb[15:20, 8:14] = (40, 44, 48)  # dark shadow: touches the subject and the border

        info = c.detect_background(rgb)
        self.assertIsNotNone(info)
        assert info is not None
        self.assertTrue(info.textured)
        self.assertEqual(info.kind_text, "渐变/纹理背景")
        self.assertEqual(info.tolerance, c.BG_SOFT_TOLERANCE)
        self.assertGreaterEqual(info.border_fraction, 0.85)
        self.assertLessEqual(max(abs(a - b) for a, b in zip(info.color, (94, 100, 102))), 8)
        self.assertEqual(c.detect_background_color(rgb), info.color)  # wrapper stays compatible
        # Solid borders keep using the solid tier (tolerance 6).
        solid_probe = np.full((10, 20, 3), 90, dtype=np.uint8)
        solid_probe[3:7, 6:14] = (230, 160, 60)
        solid_info = c.detect_background(solid_probe)
        self.assertIsNotNone(solid_info)
        assert solid_info is not None
        self.assertFalse(solid_info.textured)
        self.assertEqual(solid_info.kind_text, "纯色背景")
        self.assertEqual((solid_info.color, solid_info.tolerance), ((90, 90, 90), c.BG_TOLERANCE))

        # Textured mask = colour-family cells connected to the border only.
        mask = c.background_mask(rgb, info)
        self.assertEqual(mask.shape, (rows, cols))
        self.assertEqual(int(mask.sum()), 610)
        for cell in ((0, 0), (0, cols - 1), (rows - 1, cols - 1), (rows - 1, 0)):
            self.assertTrue(mask[cell])
        self.assertFalse(mask[5:15, 12:28].all())  # the subject block survives
        self.assertFalse(mask[8:11, 18:22].any())  # same colour inside the subject survives
        self.assertFalse(mask[15:20, 8:14].any())  # the dark shadow survives
        # _border_connected keeps islands of the same mask value
        island = np.zeros((5, 5), dtype=bool)
        island[0, :] = True
        island[2:4, 2:4] = True
        connected = c._border_connected(island)
        self.assertTrue(connected[0].all())
        self.assertFalse(connected[2:4, 2:4].any())

        # frame_to_ascii removes the textured background to black spaces ...
        frame = c.frame_to_ascii(rgb, c.DEFAULT_CHARSET)
        self.assertEqual(frame.background_info, info)
        self.assertIsNotNone(frame.background)
        assert frame.background is not None
        self.assertTrue(np.array_equal(frame.background, mask))
        for cell in ((0, 0), (0, cols - 1), (rows - 1, cols - 1)):
            self.assertEqual(frame.chars[cell], " ")
            np.testing.assert_array_equal(frame.colors[cell], (0, 0, 0))
        for cell in ((6, 14), (9, 19), (17, 10)):
            self.assertNotEqual(frame.chars[cell], " ")
            self.assertFalse(frame.background[cell])
        np.testing.assert_array_equal(frame.colors[6, 14], (230, 160, 60))
        np.testing.assert_array_equal(frame.colors[17, 10], (40, 44, 48))

        # ... and remove_background=False keeps every cell, still reporting the
        # detection result so a UI can offer the option.
        kept = c.frame_to_ascii(rgb, c.DEFAULT_CHARSET, remove_background=False)
        self.assertIsNone(kept.background)
        self.assertEqual(kept.background_info, info)
        self.assertTrue(np.all(kept.chars != " "))
        self.assertTrue(np.array_equal(kept.colors, rgb))

        # The setting is validated and plumbed through settings_to_ascii.
        self.assertTrue(c.ConversionSettings().remove_background)
        self.assertFalse(c.ConversionSettings(remove_background=0).validated().remove_background)
        removed_frame = c.settings_to_ascii(rgb, c.ConversionSettings(width=cols))
        self.assertIsNotNone(removed_frame.background)
        kept_frame = c.settings_to_ascii(rgb, c.ConversionSettings(width=cols, remove_background=False))
        self.assertIsNone(kept_frame.background)
        self.assertEqual(kept_frame.background_info, info)
        # Only background cells differ between the two renderings.
        outside = ~mask
        self.assertTrue(np.array_equal(kept_frame.chars[outside], removed_frame.chars[outside]))
        self.assertTrue(np.array_equal(kept_frame.colors[outside], removed_frame.colors[outside]))

        # Border that is not one colour family stays untouched (strong gradient,
        # half-and-half split, two competing clusters).
        gradient = np.tile(np.linspace(0, 255, 24, dtype=np.uint8)[None, :, None], (10, 1, 3))
        self.assertIsNone(c.detect_background(gradient))
        split = np.zeros((12, 20, 3), dtype=np.uint8)
        split[:6, :] = (90, 98, 102)
        split[6:, :] = (200, 180, 60)
        self.assertIsNone(c.detect_background(split))
        self.assertIsNone(c.frame_to_ascii(split, c.DEFAULT_CHARSET).background)
        competing = np.empty((12, 24, 3), dtype=np.uint8)
        competing[...] = (90, 98, 102)
        competing[:, ::2] = (200, 180, 60)  # every other column differs -> no dominant family
        self.assertIsNone(c.detect_background(competing))
        # Textured tier still needs a dominant border cluster: a noisy border
        # spread over the whole range is not a background.
        noise = rng.integers(0, 256, (16, 24, 3)).astype(np.uint8)
        self.assertIsNone(c.detect_background(noise))

        # End to end with a GIF: textured background removed by default, kept
        # when the setting is off.
        sample = Image.fromarray(rgb, "RGB")
        gif_path = self.dir / "textured_bg.gif"
        sample.save(gif_path)
        source = c.prepare_source(gif_path, c.ConversionSettings(width=cols))
        removed = source.first_frame()
        self.assertIsNotNone(removed.background_info)
        self.assertEqual(removed.background_info.kind_text, "渐变/纹理背景")
        self.assertIsNotNone(removed.background)
        self.assertEqual(removed.chars[0, 0], " ")
        kept_source = c.prepare_source(gif_path, c.ConversionSettings(width=cols, remove_background=False))
        kept_first = kept_source.first_frame()
        self.assertIsNone(kept_first.background)
        self.assertIsNotNone(kept_first.background_info)

    def test_manual_erase_rectangles_and_colours(self) -> None:
        rows, cols = 20, 40
        red = (210, 40, 40)
        rgb = np.empty((rows, cols, 3), dtype=np.uint8)
        rgb[...] = (40, 90, 140)  # base colour A
        rgb[2:6, 3:10] = red  # red block 1 (rows 2-5, cols 3-9)
        rgb[12:16, 25:34] = red  # red block 2 (rows 12-15, cols 25-33)
        rgb[8:10, 18:22] = (240, 240, 240)  # white block
        rgb[16, 5] = (222, 50, 48)  # near-red cell (within ERASE_COLOR_TOLERANCE)
        rgb[17, 5] = (250, 40, 40)  # 40/255 away from red -> must survive

        base = c.frame_to_ascii(rgb, c.DEFAULT_CHARSET, remove_background=False)
        self.assertIsNone(base.background)
        np.testing.assert_array_equal(base.source_rgb, rgb)

        # 1) Rectangle erase: only cells inside the normalised rect are cleared.
        rect = (3 / cols, 2 / rows, 10 / cols, 6 / rows)  # rows 2-5, cols 3-9
        erased = c.frame_to_ascii(rgb, c.DEFAULT_CHARSET, remove_background=False, erase_rects=[rect])
        inside = np.zeros((rows, cols), dtype=bool)
        inside[2:6, 3:10] = True
        self.assertTrue(np.all(erased.chars[inside] == " "))
        self.assertTrue(np.all(erased.colors[inside] == 0))
        self.assertTrue(np.all(erased.background[inside]))
        outside = ~inside
        np.testing.assert_array_equal(erased.chars[outside], base.chars[outside])
        np.testing.assert_array_equal(erased.colors[outside], base.colors[outside])
        np.testing.assert_array_equal(erased.char_indices[outside], base.char_indices[outside])
        self.assertFalse(np.any(erased.background[outside]))
        np.testing.assert_array_equal(erased.source_rgb, rgb)  # picker keeps source colours
        # The same normalised rect covers the same relative region on a smaller grid.
        small = c.erase_rect_mask((10, 20), [rect])
        expected_small = np.zeros((10, 20), dtype=bool)
        expected_small[1:3, 1:5] = True
        np.testing.assert_array_equal(small, expected_small)
        # Erase rects also work on a flat frame that has no auto background.
        self.assertFalse(c.erase_mask(rgb).any())

        # 2) Colour erase: every cell of that colour family, wherever it is.
        by_color = c.frame_to_ascii(rgb, c.DEFAULT_CHARSET, remove_background=False, erase_colors=[red])
        expected = np.zeros((rows, cols), dtype=bool)
        expected[2:6, 3:10] = True
        expected[12:16, 25:34] = True
        expected[16, 5] = True
        np.testing.assert_array_equal(c.erase_color_mask(rgb, [red]), expected)
        self.assertTrue(np.all(by_color.chars[expected] == " "))
        self.assertTrue(np.all(by_color.colors[expected] == 0))
        self.assertFalse(np.any(by_color.background[~expected]))
        np.testing.assert_array_equal(by_color.chars[~expected], base.chars[~expected])
        np.testing.assert_array_equal(by_color.colors[~expected], base.colors[~expected])
        self.assertNotEqual(by_color.chars[17, 5], " ")  # too far from red
        self.assertNotEqual(by_color.chars[8, 18], " ")  # white block untouched

        # 3) Validation clamps / reorders / de-duplicates, settings_to_ascii applies both.
        settings = c.ConversionSettings(
            remove_background=False,
            erase_rects=[rect, (0.9, 0.9, 0.1, 0.1), (0.5, 0.5, 0.5, 0.5), ("bad",)],
            erase_colors=[red, (999, -5, 40), red],
        ).validated()
        self.assertEqual(len(settings.erase_rects), 2)
        self.assertEqual(settings.erase_rects[1], (0.1, 0.1, 0.9, 0.9))
        self.assertEqual(settings.erase_colors, (red, (255, 0, 40)))
        combined = c.settings_to_ascii(rgb, settings)
        self.assertTrue(np.all(combined.chars[expected] == " "))
        # The clamped rect covers rows 2-17 and cols 4-35 on this grid.
        self.assertEqual(combined.chars[10, 20], " ")
        self.assertEqual(combined.chars[1, 10], base.chars[1, 10])
        self.assertEqual(combined.chars[10, 2], base.chars[10, 2])

        # 4) Auto background removal + manual erase coexist on a white-bordered frame.
        white = np.full((12, 24, 3), 255, dtype=np.uint8)
        white[4:8, 8:16] = (220, 40, 40)
        auto = c.frame_to_ascii(white, c.DEFAULT_CHARSET)
        manual = c.frame_to_ascii(
            white,
            c.DEFAULT_CHARSET,
            erase_rects=[(8 / 24, 4 / 12, 12 / 24, 8 / 12)],  # left half of the subject
        )
        self.assertIsNotNone(manual.background_info)
        self.assertIsNotNone(auto.background)
        self.assertTrue(np.all(manual.chars[auto.background] == " "))
        self.assertTrue(np.all(manual.chars[4:8, 8:12] == " "))
        self.assertTrue(np.all(manual.colors[4:8, 8:12] == 0))
        self.assertFalse(np.any(manual.background[4:8, 12:16]))
        np.testing.assert_array_equal(manual.chars[4:8, 12:16], auto.chars[4:8, 12:16])
        np.testing.assert_array_equal(manual.colors[4:8, 12:16], auto.colors[4:8, 12:16])
        self.assertEqual(int(manual.background.sum()), int(auto.background.sum()) + 4 * 4)
        # Manual erase works even when automatic background removal is off.
        kept = c.frame_to_ascii(white, c.DEFAULT_CHARSET, remove_background=False, erase_colors=[(255, 255, 255)])
        self.assertIsNotNone(kept.background)
        self.assertEqual(kept.chars[0, 0], " ")
        self.assertNotEqual(kept.chars[5, 10], " ")

        # 5) Monochrome: erased cells stay black, the rest stays white.
        mono = c.frame_to_ascii(rgb, c.DEFAULT_CHARSET, remove_background=False, monochrome=True, erase_colors=[red])
        self.assertTrue(np.all(mono.colors[expected] == 0))
        self.assertTrue(np.all(mono.colors[~expected] == 255))

    def test_manual_erase_is_shared_by_preview_and_exports(self) -> None:
        image = Image.new("RGB", (160, 90), (255, 255, 255))
        draw = ImageDraw.Draw(image)
        draw.rectangle([20, 20, 70, 70], fill=(30, 80, 220))  # blue block 1
        draw.rectangle([90, 20, 140, 70], fill=(30, 80, 220))  # blue block 2 (same colour)
        draw.rectangle([72, 30, 86, 60], fill=(220, 40, 40))  # red block between them
        path = self.dir / "erase_source.png"
        image.save(path)

        cols, rows = c.compute_grid(160, 90, 40)
        blue = (30, 80, 220)
        settings = c.ConversionSettings(width=40, erase_colors=[blue]).validated()

        # Preview path (PreviewData.make_frame) applies the same erase.
        preview = c.load_preview(path, settings)
        frame = preview.make_frame(settings)
        self.assertEqual((frame.cols, frame.rows), (cols, rows))
        blue_cell = (5, 10)
        red_cell = (5, 19)
        self.assertEqual(frame.chars[blue_cell], " ")
        self.assertTrue(frame.background[blue_cell])
        self.assertNotEqual(frame.chars[red_cell], " ")
        self.assertFalse(frame.background[red_cell])
        self.assertGreater(int(frame.source_rgb[red_cell][0]), 180)  # source colour kept for picking
        # The second blue block is erased as well: the whole colour family goes.
        right_blue = (5, 28)
        self.assertEqual(frame.chars[right_blue], " ")
        self.assertTrue(frame.background[right_blue])

        # PNG export: the blue cells are pure black, the red cell still has ink.
        source = c.prepare_source(path, settings)
        png_out = self.dir / "erase_out.png"
        export_media("PNG", png_out, source, settings)
        hd = c.HD_STYLE
        with Image.open(png_out) as exported:
            pixels = np.asarray(exported.convert("RGB"))
        r, col = blue_cell
        blue_tile = pixels[r * hd.cell_height : (r + 1) * hd.cell_height, col * hd.cell_width : (col + 1) * hd.cell_width]
        self.assertEqual(int(blue_tile.max()), 0)
        r, col = right_blue
        right_tile = pixels[r * hd.cell_height : (r + 1) * hd.cell_height, col * hd.cell_width : (col + 1) * hd.cell_width]
        self.assertEqual(int(right_tile.max()), 0)
        r, col = red_cell
        red_tile = pixels[r * hd.cell_height : (r + 1) * hd.cell_height, col * hd.cell_width : (col + 1) * hd.cell_width]
        self.assertGreater(int(red_tile.max()), 0)

        # Without the erase rule the same blue cell carries ink (nothing else changed).
        plain = c.ConversionSettings(width=40).validated()
        plain_source = c.prepare_source(path, plain)
        plain_png = self.dir / "erase_plain.png"
        export_media("PNG", plain_png, plain_source, plain)
        with Image.open(plain_png) as exported:
            plain_pixels = np.asarray(exported.convert("RGB"))
        r, col = blue_cell
        plain_tile = plain_pixels[r * hd.cell_height : (r + 1) * hd.cell_height, col * hd.cell_width : (col + 1) * hd.cell_width]
        self.assertGreater(int(plain_tile.max()), 0)
        # Cells outside the erased colour are identical with and without the rule.
        r, col = red_cell
        np.testing.assert_array_equal(
            pixels[r * hd.cell_height : (r + 1) * hd.cell_height, col * hd.cell_width : (col + 1) * hd.cell_width],
            plain_pixels[r * hd.cell_height : (r + 1) * hd.cell_height, col * hd.cell_width : (col + 1) * hd.cell_width],
        )

        # Animated GIF: a normalised rect erases the same region on every frame.
        frames = []
        for colour in ((220, 40, 40), (40, 200, 90)):
            gif_frame = Image.new("RGB", (64, 32), (20, 20, 20))
            ImageDraw.Draw(gif_frame).rectangle([0, 0, 31, 31], fill=colour)
            ImageDraw.Draw(gif_frame).rectangle([32, 0, 63, 31], fill=(250, 250, 250))
            frames.append(gif_frame)
        anim_path = self.dir / "erase_anim.gif"
        frames[0].save(anim_path, save_all=True, append_images=frames[1:], duration=100, loop=0)
        anim_settings = c.ConversionSettings(
            width=16, remove_background=False, erase_rects=[(0.0, 0.0, 0.5, 1.0)]
        ).validated()
        anim_source = c.prepare_source(anim_path, anim_settings)
        rendered = list(anim_source.iter_frames())
        self.assertGreaterEqual(len(rendered), 2)
        for anim_frame in rendered:
            cols_left = anim_frame.cols // 2
            self.assertTrue(np.all(anim_frame.chars[:, :cols_left] == " "))
            self.assertFalse(np.any(anim_frame.background[:, cols_left:]))
            self.assertTrue(np.all(anim_frame.chars[:, cols_left:] != " "))

    # ------------------------------------------------------------------
    # Inputs / backends
    # ------------------------------------------------------------------

    def test_image_formats_load_with_pillow(self) -> None:
        for name in ("gradient.png", "gradient.jpg", "gradient.webp", "gradient.bmp"):
            preview = c.load_preview(self.dir / name, c.ConversionSettings(width=32))
            self.assertEqual(preview.info.kind, "image")
            self.assertEqual((preview.info.width, preview.info.height), (96, 54))
            self.assertEqual(preview.info.backend, "Pillow")
            frame = preview.make_frame(c.ConversionSettings(width=32))
            self.assertEqual((frame.cols, frame.rows), (32, 9))
            self.assertEqual(preview.total_frames, 1)

        animated = c.load_preview(self.anim_gif, c.ConversionSettings(width=24))
        # More than one frame is always an animation, never a static first frame.
        self.assertEqual(animated.info.kind, "video")
        self.assertEqual(animated.info.backend, "Pillow 动画")
        self.assertEqual(animated.info.frame_count, 3)
        self.assertEqual(animated.total_frames, 3)
        self.assertAlmostEqual(animated.info.fps, 10.0, places=2)
        self.assertAlmostEqual(animated.info.duration, 0.3, places=3)
        self.assertFalse(animated.info.has_audio)
        self.assertEqual((animated.info.width, animated.info.height), (48, 27))
        first = animated.make_frame(c.ConversionSettings(width=24))
        last = animated.make_frame(c.ConversionSettings(width=24), 2)
        self.assertNotEqual(first.to_text(), last.to_text())
        self.assertIsNotNone(animated.grabber)
        animated.grabber.close()

        # A single-frame GIF stays a static image.
        still_gif = self.dir / "still.gif"
        Image.new("RGB", (24, 12), (30, 90, 150)).save(still_gif)
        still = c.load_preview(still_gif, c.ConversionSettings(width=24))
        self.assertEqual(still.info.kind, "image")
        self.assertEqual(still.info.backend, "Pillow")
        self.assertEqual(still.total_frames, 1)
        still.grabber.close()

        alpha = c.load_preview(self.alpha, c.ConversionSettings(width=24))
        self.assertEqual(alpha.info.kind, "image")
        # Transparent pixels are composited over black; that uniform black border
        # is detected as background and becomes a black space.
        self.assertEqual(tuple(int(v) for v in alpha.rgb[0, 0]), (0, 0, 0))
        corner_frame = c.frame_to_ascii(alpha.rgb[:1, :1, :], c.DEFAULT_CHARSET)
        self.assertEqual(corner_frame.chars[0, 0], " ")
        np.testing.assert_array_equal(corner_frame.colors[0, 0], (0, 0, 0))
        # With background removal disabled the black cell maps to the sparsest glyph.
        kept = c.frame_to_ascii(alpha.rgb[:1, :1, :], c.DEFAULT_CHARSET, remove_background=False)
        self.assertEqual(kept.chars[0, 0], c.DEFAULT_CHARSET[-1])
        np.testing.assert_array_equal(kept.colors[0, 0], (0, 0, 0))
        # the whole transparent-border image: corners are black spaces, the ellipse keeps glyphs
        alpha_frame = alpha.make_frame(c.ConversionSettings(width=24))
        self.assertEqual(alpha_frame.chars[0, 0], " ")
        self.assertEqual(alpha_frame.chars[-1, -1], " ")
        self.assertTrue(np.any(alpha_frame.chars != " "))

    def test_video_backends_and_audio_detection(self) -> None:
        self._require_video()
        backends = ["ffmpeg"]
        for optional in ("opencv", "imageio"):
            try:
                __import__("cv2" if optional == "opencv" else "imageio")
                backends.append(optional)
            except Exception:
                pass

        for backend in backends:
            with self.subTest(backend=backend):
                preview = c.load_preview(self.moving, c.ConversionSettings(width=32), backend=backend)
                info = preview.info
                self.assertEqual(info.kind, "video")
                self.assertEqual((info.width, info.height), (96, 54))
                self.assertAlmostEqual(info.fps, 12.0, places=2)
                self.assertEqual(info.backend, {"ffmpeg": "FFmpeg", "opencv": "OpenCV", "imageio": "imageio"}[backend])
                self.assertEqual(preview.total_frames, 12)
                preview_frame = preview.make_frame(c.ConversionSettings(width=32))
                self.assertEqual((preview_frame.cols, preview_frame.rows), c.compute_grid(info.width, info.height, 32))
                source = c.prepare_source(self.moving, c.ConversionSettings(width=32), backend=backend)
                frames = list(source.iter_frames())
                self.assertEqual(len(frames), 12)
                self.assertEqual((frames[0].cols, frames[0].rows), (32, 9))

        ffmpeg_preview = c.load_preview(self.moving, c.ConversionSettings(width=32), backend="ffmpeg")
        self.assertTrue(ffmpeg_preview.info.has_audio)

        no_audio = c.load_preview(self.noaudio, c.ConversionSettings(width=32), backend="ffmpeg")
        self.assertFalse(no_audio.info.has_audio)
        self.assertTrue(any("没有音轨" in note for note in no_audio.notes))

    def test_vfr_is_detected_and_normalised(self) -> None:
        self._require_video()
        if not self.vfr.exists():
            self.skipTest("当前 FFmpeg 不支持生成 VFR 测试视频")
        preview = c.load_preview(self.vfr, c.ConversionSettings(width=32), backend="ffmpeg")
        self.assertTrue(preview.info.is_vfr)
        self.assertTrue(any("可变帧率" in note for note in preview.notes))
        self.assertGreater(preview.info.fps, 1.0)

    def test_frame_limit_truncates_long_video(self) -> None:
        self._require_video()
        settings = c.ConversionSettings(width=32, max_frames=5)
        preview = c.load_preview(self.moving, settings, backend="ffmpeg")
        self.assertTrue(preview.truncated)
        self.assertEqual(preview.total_frames, 5)
        self.assertTrue(any("帧数上限" in note for note in preview.notes))
        source = c.prepare_source(self.moving, settings, backend="ffmpeg")
        self.assertEqual(source.total_frames, 5)
        self.assertTrue(source.truncated)
        self.assertEqual(len(list(source.iter_frames())), 5)

    # ------------------------------------------------------------------
    # Animated images, random access and trimming
    # ------------------------------------------------------------------

    def test_animated_images_are_detected_in_gif_webp_and_apng(self) -> None:
        frames = []
        for i in range(4):
            frame = Image.new("RGB", (40, 24), (8, 12, 20))
            ImageDraw.Draw(frame).rectangle([2 + i * 9, 3, 12 + i * 9, 21], fill=(250, 200 - i * 40, 30 + i * 50))
            frames.append(frame)

        cases = (
            ("anim.webp", "WEBP", dict(save_all=True, append_images=frames[1:], duration=80, loop=0)),
            ("anim.png", "PNG", dict(save_all=True, append_images=frames[1:], duration=[100, 100, 200, 100], loop=0)),
        )
        for name, fmt, kwargs in cases:
            path = self.dir / name
            frames[0].save(path, format=fmt, **kwargs)
            with self.subTest(name=name):
                preview = c.load_preview(path, c.ConversionSettings(width=24))
                self.assertEqual(preview.info.kind, "video")
                self.assertEqual(preview.info.backend, "Pillow 动画")
                self.assertEqual(preview.info.frame_count, 4)
                self.assertEqual(preview.total_frames, 4)
                self.assertFalse(preview.info.has_audio)
                self.assertEqual((preview.info.width, preview.info.height), (40, 24))
                texts = {preview.make_frame(c.ConversionSettings(width=24), i).to_text() for i in range(4)}
                self.assertGreater(len(texts), 1)
                source = c.prepare_source(path, c.ConversionSettings(width=24))
                self.assertEqual(source.kind, "video")
                self.assertEqual(len(list(source.iter_frames())), 4)
                preview.grabber.close()

        # APNG with uneven delays: average fps + VFR note (0.1 + 0.1 + 0.2 + 0.1 = 0.5 s)
        apng = c.load_preview(self.dir / "anim.png", c.ConversionSettings(width=24))
        self.assertAlmostEqual(apng.info.fps, 8.0, places=2)
        self.assertAlmostEqual(apng.info.duration, 0.5, places=3)
        self.assertTrue(apng.info.is_vfr)
        self.assertTrue(any("可变帧率" in note for note in apng.notes))
        apng.grabber.close()

        # Zero-delay GIF frames follow the browser rule (0 ms -> 100 ms).
        zero_gif = self.dir / "zero_delay.gif"
        frames[0].save(zero_gif, save_all=True, append_images=frames[1:], duration=0, loop=0)
        zero = c.load_preview(zero_gif, c.ConversionSettings(width=24))
        self.assertEqual(zero.info.kind, "video")
        self.assertAlmostEqual(zero.info.fps, 10.0, places=2)
        self.assertTrue(any("100 ms" in note for note in zero.notes))
        zero.grabber.close()

    def test_frame_grabber_random_access_matches_sequential_decode(self) -> None:
        anim = c.open_image_animation(self.anim_gif)
        self.assertIsNotNone(anim)
        sequential = [np.asarray(rgb) for rgb in anim.iter_rgb(48, 27)]
        grabber = c.FrameGrabber(self.anim_gif, width=48)
        self.assertEqual((grabber.cols, grabber.rows), (48, 27))
        self.assertEqual(grabber.total_frames, 3)
        for index in (2, 0, 1, 2):  # backwards and forwards random access
            self.assertTrue(np.array_equal(grabber.rgb(index), sequential[index]), f"index {index}")
        self.assertTrue(np.array_equal(grabber.rgb(99), sequential[2]))  # clamped
        ranges = list(grabber.iter_range(1, 2))
        self.assertEqual(len(ranges), 2)
        self.assertTrue(np.array_equal(ranges[0], sequential[1]))
        self.assertEqual(len(list(grabber.iter_range(2, 5))), 1)  # stops at the last frame
        grabber.close()

        static = c.FrameGrabber(self.gradient, width=48)
        self.assertEqual(static.kind, "image")
        self.assertEqual(static.total_frames, 1)
        self.assertTrue(np.array_equal(static.rgb(0), static.rgb(7)))
        static.close()

        self._require_video()
        video = c.FrameGrabber(self.moving, backend="ffmpeg", width=48)
        full = list(video.iter_range(0, None))
        self.assertEqual(len(full), 12)
        for index in (0, 5, 11, 3):
            self.assertTrue(np.array_equal(video.rgb(index), full[index]), f"video frame {index}")
        video.close()

    @staticmethod
    def _pillow_gif_metadata(path: Path) -> dict | None:
        """Reference metadata via Pillow's per-frame seek loop (the slow way)."""
        with Image.open(path) as image:
            n_frames = int(getattr(image, "n_frames", 1) or 1)
            if n_frames <= 1:
                return None
            width, height = image.size
            raw_delays: list[int] = []
            for index in range(n_frames):
                image.seek(index)
                raw_delays.append(int(image.info.get("duration", 0) or 0))
            loop = image.info.get("loop")
        delays = [d if d >= 20 else c.ANIMATED_DEFAULT_DELAY_MS for d in raw_delays]
        duration = sum(delays) / 1000.0
        fps = (n_frames / duration) if duration > 0 else 10.0
        return {
            "width": int(width),
            "height": int(height),
            "n_frames": n_frames,
            "delays": delays,
            "raw_delays": raw_delays,
            "duration": duration,
            "fps": fps,
            "loop": loop if isinstance(loop, int) else None,
        }

    def test_fast_gif_probe_matches_pillow(self) -> None:
        # The block-level GIF probe must report exactly what Pillow's
        # per-frame seek loop reports (frame count, delays including the
        # 0 ms -> 100 ms browser rule, loop count) for varied GIF layouts.
        frames = []
        for i in range(5):
            frame = Image.new("RGB", (36, 20), (12 + i * 20, 30, 60))
            ImageDraw.Draw(frame).rectangle([2 + i * 6, 3, 10 + i * 6, 17], fill=(240, 180 - i * 20, 40))
            frames.append(frame)
        cases = {
            "probe_uniform.gif": dict(duration=[100, 100, 100, 100, 100], loop=0),
            "probe_mixed.gif": dict(duration=[0, 50, 10, 200, 30], loop=3),
            "probe_disposal.gif": dict(duration=[40, 40, 40, 40, 40], loop=0, disposal=2),
            "probe_noloop.gif": dict(duration=80),
        }
        for name, kwargs in cases.items():
            path = self.dir / name
            frames[0].save(path, save_all=True, append_images=frames[1:], **kwargs)
            with self.subTest(name=name):
                expected = self._pillow_gif_metadata(path)
                self.assertIsNotNone(expected)
                self.assertEqual(c._probe_gif_fast(path), expected)
                self.assertEqual(c.probe_animated_image(path), expected)
        # A static GIF is not an animation.
        static = self.dir / "probe_static.gif"
        frames[0].save(static)
        self.assertIsNone(c._probe_gif_fast(static))
        self.assertIsNone(c.probe_animated_image(static))

    def test_grid_decode_matches_full_size_compositing(self) -> None:
        # Decoding an animation frame straight to the preview grid (resize in
        # one pass) must match the reference pipeline (composite full size,
        # then area-resize): opaque frames exactly, transparent ones without
        # colour bleeding from transparent pixels.
        rgba = Image.new("RGBA", (120, 80), (0, 0, 0, 0))
        ImageDraw.Draw(rgba).ellipse([10, 5, 110, 75], fill=(220, 90, 40, 200))
        ImageDraw.Draw(rgba).rectangle([40, 20, 80, 60], fill=(30, 200, 240, 90))
        rgb_image = Image.new("RGB", (120, 80), (15, 25, 35))
        ImageDraw.Draw(rgb_image).ellipse([20, 10, 100, 70], fill=(250, 210, 60))
        palette = rgb_image.convert("P", palette=Image.Palette.ADAPTIVE, colors=32)
        palette_t = palette.copy()
        palette_t.info["transparency"] = 0
        for name, image in (("rgba", rgba), ("rgb", rgb_image), ("palette", palette), ("palette_t", palette_t)):
            for cols, rows in ((24, 16), (60, 40), (120, 80), (150, 100)):
                with self.subTest(name=name, size=(cols, rows)):
                    got = c._pil_to_grid_rgb(image, cols, rows)
                    ref = c.fit_array_to_grid(c._pil_to_rgb(image), cols, rows)
                    self.assertEqual(got.shape, (rows, cols, 3))
                    self.assertEqual(got.dtype, np.uint8)
                    diff = np.abs(got.astype(np.int16) - ref.astype(np.int16))
                    self.assertLessEqual(int(diff.max()), 1)

    def test_input_file_size_limit(self) -> None:
        self.assertEqual(c.MAX_INPUT_FILE_MB, 5)
        self.assertEqual(c.max_input_file_label(), "5")
        self.assertEqual(c.max_input_file_bytes(), c.MAX_INPUT_FILE_MB * 1024 * 1024)
        self.assertIsNone(c.check_input_file_size(self.gradient))
        self.assertEqual(c.media_kind(self.gradient), "image")

        previous = os.environ.get("ASCII_ANIMATION_MAX_INPUT_MB")
        try:
            os.environ["ASCII_ANIMATION_MAX_INPUT_MB"] = "1.5"
            self.assertEqual(c.max_input_file_label(), "1.5")
            self.assertEqual(c.max_input_file_bytes(), int(1.5 * 1024 * 1024))
            os.environ["ASCII_ANIMATION_MAX_INPUT_MB"] = "0.00001"  # ~10 bytes
            with self.assertRaises(c.AsciiAnimationError) as ctx:
                c.media_kind(self.gradient)
            message = str(ctx.exception)
            self.assertIn("文件过大", message)
            self.assertIn(self.gradient.name, message)
            self.assertIn("超过最大允许的", message)
            with self.assertRaises(c.AsciiAnimationError):
                c.load_preview(self.gradient)
            with self.assertRaises(c.AsciiAnimationError):
                c.prepare_source(self.gradient)
            # Invalid overrides fall back to the built-in limit.
            os.environ["ASCII_ANIMATION_MAX_INPUT_MB"] = "not-a-number"
            self.assertEqual(c.max_input_file_label(), "5")
        finally:
            if previous is None:
                os.environ.pop("ASCII_ANIMATION_MAX_INPUT_MB", None)
            else:
                os.environ["ASCII_ANIMATION_MAX_INPUT_MB"] = previous

    def test_trim_range_selection_and_validation(self) -> None:
        self.assertEqual(c.resolve_frame_range(0, None, 10), (0, 9, 10))
        self.assertEqual(c.resolve_frame_range(3, 6, 10), (3, 6, 4))
        self.assertEqual(c.resolve_frame_range(8, 50, 10), (8, 9, 2))
        self.assertEqual(c.resolve_frame_range(99, None, 10), (9, 9, 1))
        self.assertEqual(c.resolve_frame_range(5, 2, 10), (5, 5, 1))
        self.assertEqual(c.resolve_frame_range(2, None, 0), (2, None, None))
        self.assertEqual(c.resolve_frame_range(2, 6, 0), (2, 6, 5))

        s = c.ConversionSettings(trim_start=-4, trim_end=-9).validated()
        self.assertEqual((s.trim_start, s.trim_end), (0, 0))
        s = c.ConversionSettings(trim_start=5, trim_end=2).validated()
        self.assertEqual((s.trim_start, s.trim_end), (5, 5))
        s = c.ConversionSettings().validated()
        self.assertEqual((s.trim_start, s.trim_end), (0, None))
        with self.assertRaises(ValueError):
            c.ConversionSettings(trim_start="abc").validated()
        with self.assertRaises(ValueError):
            c.ConversionSettings(trim_end="abc").validated()

    def test_trim_animated_gif_exports_only_selected_frames(self) -> None:
        full = c.prepare_source(self.anim_gif, c.ConversionSettings(width=24))
        full_frames = list(full.iter_frames())
        self.assertEqual(len(full_frames), 3)

        settings = c.ConversionSettings(width=24, trim_start=1, trim_end=2)
        source = c.prepare_source(self.anim_gif, settings)
        self.assertEqual((source.kind, source.start_frame, source.total_frames), ("video", 1, 2))
        self.assertTrue(any("已裁剪" in note and "第 2–3 帧" in note for note in source.notes))
        trimmed = list(source.iter_frames())
        self.assertEqual(len(trimmed), 2)
        self.assertEqual(trimmed[0].to_text(), full_frames[1].to_text())
        self.assertEqual(trimmed[1].to_text(), full_frames[2].to_text())
        self.assertEqual(source.first_frame().to_text(), full_frames[1].to_text())

        gif_out = self.dir / "trim.gif"
        result = export_media("GIF", gif_out, source, settings)
        self.assertEqual(result.frames, 2)
        self.assertTrue(any("已裁剪" in note for note in result.notes))
        with Image.open(gif_out) as image:
            self.assertEqual(image.n_frames, 2)

        html_out = self.dir / "trim.html"
        export_media("HTML", html_out, source, settings)
        html = html_out.read_text(encoding="utf-8")
        section = html.split("const FRAMES = [", 1)[1].split("\n  ];", 1)[0]
        self.assertEqual(sum(1 for line in section.splitlines() if line.startswith("[[[")), 2)

        py_out = self.dir / "trim.py"
        py_result = export_media("Python Script", py_out, source, settings)
        self.assertEqual(py_result.frames, 2)
        self.assertIn("2 帧", py_result.message)

        # Single-frame selection: PNG/JPEG give that frame, animation formats 1 frame.
        single = c.ConversionSettings(width=24, trim_start=2, trim_end=2)
        single_source = c.prepare_source(self.anim_gif, single)
        self.assertEqual(single_source.total_frames, 1)
        self.assertEqual(single_source.first_frame().to_text(), full_frames[2].to_text())
        single_gif = self.dir / "trim_single.gif"
        single_result = export_media("GIF", single_gif, single_source, single)
        self.assertEqual(single_result.frames, 1)
        with Image.open(single_gif) as image:
            self.assertEqual(image.n_frames, 1)

    def test_trim_video_is_frame_exact_and_mp4_audio_follows(self) -> None:
        self._require_video()
        width = 32
        full = list(c.prepare_source(self.moving, c.ConversionSettings(width=width), backend="ffmpeg").iter_frames())
        self.assertEqual(len(full), 12)

        settings = c.ConversionSettings(width=width, trim_start=6, trim_end=11, crf=30)
        source = c.prepare_source(self.moving, settings, backend="ffmpeg")
        self.assertEqual((source.start_frame, source.total_frames), (6, 6))
        trimmed = list(source.iter_frames())
        self.assertEqual(len(trimmed), 6)
        for offset, frame in enumerate(trimmed):
            self.assertEqual(frame.to_text(), full[6 + offset].to_text(), f"frame {6 + offset}")

        # PNG export of a trimmed range renders the frame at trim_start.
        png_out = self.dir / "trim_video.png"
        export_media("PNG", png_out, source, settings)
        png_single = self.dir / "trim_video_single.png"
        single_source = c.prepare_source(
            self.moving, c.ConversionSettings(width=width, trim_start=6, trim_end=6), backend="ffmpeg"
        )
        export_media("PNG", png_single, single_source, settings)
        self.assertEqual(png_out.read_bytes(), png_single.read_bytes())

        # 6 frames at 12 fps = 0.5 s video; the muxed audio must cover 0.5 s too.
        mp4_out = self.dir / "trim_video.mp4"
        result = export_media("MP4", mp4_out, source, settings)
        self.assertEqual(result.frames, 6)
        self.assertTrue(any("已裁剪" in note for note in result.notes))
        self.assertIn("0.50 秒", result.message)
        streams = c.probe_streams(mp4_out, self.ffmpeg)
        self.assertTrue(streams.has_audio)
        self.assertAlmostEqual(streams.video_duration, 0.5, delta=0.1)
        self.assertAlmostEqual(streams.audio_duration, 0.5, delta=0.15)

    def test_trimmed_mp4_takes_audio_from_the_trimmed_offset(self) -> None:
        self._require_video()
        # 2 s video: 440 Hz tone for the first second, 880 Hz for the second.
        source_video = self.dir / "tone_split.mp4"
        built = self._make_video(
            [
                "-f", "lavfi", "-i", "testsrc2=size=96x54:rate=12:duration=2",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                "-f", "lavfi", "-i", "sine=frequency=880:duration=1",
                "-filter_complex", "[1:a][2:a]concat=n=2:v=0:a=1[a]",
                "-map", "0:v", "-map", "[a]",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", str(source_video),
            ]
        )
        if not built or not source_video.exists():
            self.skipTest("当前 FFmpeg 不支持生成双频测试音频")
        settings = c.ConversionSettings(width=32, trim_start=12, trim_end=17, crf=30)
        source = c.prepare_source(source_video, settings, backend="ffmpeg")
        self.assertEqual((source.start_frame, source.total_frames), (12, 6))
        out = self.dir / "tone_trim.mp4"
        result = export_media("MP4", out, source, settings)
        self.assertTrue(any("已裁剪" in note for note in result.notes))

        wav = self.dir / "tone_trim.wav"
        proc = subprocess.run(
            [self.ffmpeg, "-y", "-v", "error", "-i", str(out), "-ac", "1", "-ar", "8000", str(wav)],
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        import wave

        with wave.open(str(wav), "rb") as handle:
            samples = np.frombuffer(handle.readframes(handle.getnframes()), dtype=np.int16).astype(np.float64)
        spectrum = np.abs(np.fft.rfft(samples * np.hanning(len(samples))))
        freqs = np.fft.rfftfreq(len(samples), 1.0 / 8000.0)
        dominant = float(freqs[int(spectrum.argmax())])
        self.assertAlmostEqual(dominant, 880.0, delta=25.0)

    # ------------------------------------------------------------------
    # Exporters
    # ------------------------------------------------------------------

    def test_export_registry_and_path_normalisation(self) -> None:
        self.assertEqual(EXPORT_FORMATS, ["PNG", "JPEG", "GIF", "HTML", "Shell", "MP4", "Python Script"])
        self.assertEqual(FORMAT_EXTENSIONS["Python Script"], ".py")
        self.assertEqual(ensure_output_path("out", ".py").name, "out.py")
        self.assertEqual(ensure_output_path("out.html", ".py").name, "out.py")
        self.assertEqual(ensure_output_path("out", ".png").name, "out.png")
        self.assertEqual(ensure_output_path("out.jpg", ".png").name, "out.png")
        self.assertEqual(ensure_output_path("out.tar", ".png").name, "out.tar.png")
        self.assertEqual(ensure_output_path("out", ".mp4").name, "out.mp4")
        self.assertEqual(ensure_output_path("out.gif", ".mp4").name, "out.mp4")
        with self.assertRaises(c.AsciiAnimationError):
            ensure_output_path("  ", ".png")

    def test_png_and_jpeg_exporters(self) -> None:
        settings = c.ConversionSettings(width=40, jpeg_quality=90)
        source = c.prepare_source(self.gradient, settings)

        png_path = self.dir / "out_png"
        png_result = export_media("PNG", png_path, source, settings)
        png_file = Path(png_result.path)
        self.assertEqual(png_file.suffix, ".png")
        with Image.open(png_file) as image:
            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.size, (40 * c.HD_STYLE.cell_width, 11 * c.HD_STYLE.cell_height))

        low = export_media("JPEG", self.dir / "low.jpg", source, c.ConversionSettings(width=40, jpeg_quality=20))
        high = export_media("JPEG", self.dir / "high.jpg", source, c.ConversionSettings(width=40, jpeg_quality=95))
        with Image.open(low.path) as image:
            self.assertEqual(image.format, "JPEG")
            self.assertEqual(image.size, (40 * c.HD_STYLE.cell_width, 11 * c.HD_STYLE.cell_height))
        self.assertGreater(high.bytes_written, low.bytes_written)

    def test_gif_exporter_ffmpeg_and_pillow(self) -> None:
        self._require_video()
        settings = c.ConversionSettings(width=32)
        source = c.prepare_source(self.moving, settings, backend="ffmpeg")
        expected_delay = c.gif_frame_rate(12.0)[1]

        ffmpeg_out = self.dir / "ffmpeg.gif"
        result = export_media("GIF", ffmpeg_out, source, settings)
        with Image.open(ffmpeg_out) as image:
            self.assertEqual(image.n_frames, 12)
            self.assertEqual(image.size, (32 * c.GIF_STYLE.cell_width, 9 * c.GIF_STYLE.cell_height))
            self.assertEqual(image.info.get("loop"), 0)
            image.seek(0)
            self.assertEqual(image.info.get("duration"), expected_delay)
        self.assertEqual(result.frames, 12)
        self.assertTrue(any("10 ms" in note for note in result.notes))

        os.environ["ASCII_ANIMATION_GIF_WRITER"] = "pillow"
        pillow_out = self.dir / "pillow.gif"
        result2 = export_media("GIF", pillow_out, source, settings)
        with Image.open(pillow_out) as image:
            self.assertEqual(image.n_frames, 12)
            image.seek(0)
            self.assertEqual(image.info.get("duration"), expected_delay)
        self.assertEqual(result2.frames, 12)

    def test_html_exporter_is_standalone_and_escapable(self) -> None:
        self._require_video()
        settings = c.ConversionSettings(width=32)
        source = c.prepare_source(self.moving, settings, backend="ffmpeg")
        out = self.dir / "animation.html"
        result = export_media("HTML", out, source, settings)
        text = out.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("<!DOCTYPE html>"))
        self.assertIn('<span style="color:rgb(', text)
        self.assertNotIn("background:rgb(", text)
        self.assertNotRegex(text, r"https?://")
        self.assertNotIn("<link", text)
        self.assertNotIn("src=", text)
        self.assertIn('"fps":12.0', text)
        section = text.split("const FRAMES = [", 1)[1].split("\n  ];", 1)[0]
        self.assertEqual(sum(1 for line in section.splitlines() if line.startswith("[[[")), 12)
        self.assertEqual(result.frames, 12)

        node = shutil.which("node")
        if node:
            script = re.search(r"<script>(.*)</script>", text, re.S).group(1)
            js_path = self.dir / "animation_check.js"
            js_path.write_text(script, encoding="utf-8")
            proc = subprocess.run([node, "--check", str(js_path)], capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)

        # Special characters must not break the <script> element.
        special_settings = c.ConversionSettings(width=len(SPECIAL_CHARSET), charset=SPECIAL_CHARSET)
        special_source = self.allchars_source
        special_out = self.dir / "special.html"
        export_media("HTML", special_out, special_source, special_settings)
        special_text = special_out.read_text(encoding="utf-8")
        self.assertEqual(special_text.lower().count("</script>"), 1)
        self.assertIn("\\u003c", special_text)

    def test_shell_helpers_and_full_escaping(self) -> None:
        self.assertEqual(_sh_single_quote("a'b"), "'a'\\''b'")
        self.assertEqual(_encode_printf_b("\\033\x1b[0m"), "\\\\033\\033[0m")
        arg = _row_argument([(1, 2, 3, "a'b\\c$`")])
        self.assertTrue(arg.startswith("'") and arg.endswith("'"))
        self.assertIn("'\\''", arg)
        self.assertIn("\\\\", arg)

        settings = c.ConversionSettings(width=len(SPECIAL_CHARSET), charset=SPECIAL_CHARSET)
        source = self.allchars_source
        frame = source.first_frame()
        self.assertEqual(frame.to_text(), SPECIAL_CHARSET)
        runs = c.frame_color_runs(frame, levels=32)
        expected = b"".join(
            f"\x1b[38;2;{red};{green};{blue}m".encode() + text.encode("utf-8")
            for red, green, blue, text in runs[0]
        ) + b"\x1b[0m\n"

        out = self.dir / "special.sh"
        result = export_media("Shell", out, source, settings)
        script = out.read_text(encoding="utf-8")
        self.assertTrue(script.startswith("#!/usr/bin/env bash\n"))
        self.assertIn("clear 2>/dev/null", script)
        self.assertIn("printf '%b\\n'", script)
        self.assertIn('sleep "$FRAME_DELAY"', script)
        self.assertIn("'\\''", script)
        self.assertEqual(result.frames, 1)

        bash = _find_bash()
        if not bash:
            self.skipTest("未找到可用的 POSIX bash，已跳过脚本执行校验")
        env = dict(os.environ, TERM="xterm")
        proc = subprocess.run([bash, str(out), "--once"], capture_output=True, env=env, timeout=20)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        self.assertIn(expected, proc.stdout)
        self.assertNotIn(b"PWNED", proc.stdout)

    def test_cancel_leaves_existing_output_untouched(self) -> None:
        settings = c.ConversionSettings(width=24)
        source = c.prepare_source(self.gradient, settings)
        for fmt, ext in (
            ("PNG", ".png"),
            ("JPEG", ".jpg"),
            ("GIF", ".gif"),
            ("HTML", ".html"),
            ("Shell", ".sh"),
            ("MP4", ".mp4"),
            ("Python Script", ".py"),
        ):
            with self.subTest(fmt=fmt):
                target = self.dir / f"keep{ext}"
                target.write_bytes(b"KEEP")
                cancel = threading.Event()
                cancel.set()
                with self.assertRaises(c.ConversionCancelled):
                    export_media(fmt, target, source, settings, cancel_event=cancel)
                self.assertEqual(target.read_bytes(), b"KEEP")

    def test_progress_callbacks_report_frames(self) -> None:
        self._require_video()
        settings = c.ConversionSettings(width=24)
        source = c.prepare_source(self.moving, settings, backend="ffmpeg")
        seen: list[tuple[int, int]] = []
        export_media(
            "HTML",
            self.dir / "progress.html",
            source,
            settings,
            progress_cb=lambda current, total, stage: seen.append((current, total)),
        )
        self.assertEqual(seen[-1], (12, 12))
        self.assertEqual([item[0] for item in seen], list(range(1, 13)))

    # ------------------------------------------------------------------
    # MP4 exporter (H.264 + AAC, two-step)
    # ------------------------------------------------------------------

    def _require_mp4(self) -> None:
        if not self.ffmpeg or not self.moving.exists():
            self.skipTest("FFmpeg 不可用，跳过 MP4 测试")

    def test_mp4_settings_validation(self) -> None:
        defaults = c.ConversionSettings()
        self.assertEqual(defaults.crf, c.DEFAULT_MP4_CRF)
        self.assertEqual(c.DEFAULT_MP4_CRF, 23)
        self.assertTrue(defaults.keep_audio)
        self.assertEqual(c.ConversionSettings(crf=18).validated().crf, 18)
        self.assertFalse(c.ConversionSettings(keep_audio=False).validated().keep_audio)
        for bad in (-1, 52, "abc"):
            with self.subTest(crf=bad):
                with self.assertRaises(ValueError):
                    c.ConversionSettings(crf=bad).validated()

    def test_mp4_export_with_audio_is_two_step_and_synced(self) -> None:
        self._require_mp4()
        settings = c.ConversionSettings(width=24)
        source = c.prepare_source(self.moving, settings, backend="ffmpeg")
        out = self.dir / "ascii_audio.mp4"
        events: list[tuple[int, int, str]] = []
        result = export_media(
            "MP4",
            out,
            source,
            settings,
            progress_cb=lambda current, total, stage: events.append((current, total, stage)),
        )
        self.assertEqual(result.format, "MP4")
        self.assertEqual(Path(result.path), out)
        self.assertEqual(result.frames, 12)
        self.assertGreater(result.bytes_written, 0)
        self.assertIn("原声", result.message)

        streams = c.probe_streams(out, self.ffmpeg)
        self.assertTrue(streams.has_video)
        self.assertTrue(streams.has_audio)
        self.assertEqual(streams.video_codec, "h264")
        self.assertEqual(streams.audio_codec, "aac")
        self.assertEqual(streams.pix_fmt, "yuv420p")
        self.assertEqual(
            (streams.width, streams.height),
            (24 * c.HD_STYLE.cell_width, source.rows * c.HD_STYLE.cell_height),
        )
        self.assertAlmostEqual(streams.video_fps, 12.0, delta=0.05)
        self.assertAlmostEqual(streams.video_duration, 1.0, delta=0.1)
        self.assertAlmostEqual(streams.audio_duration, streams.video_duration, delta=c.MP4_AV_TOLERANCE)

        # Stage 1 reports every rendered frame, then stage 2 is the audio mux.
        render_events = [event for event in events if "渲染" in event[2]]
        mux_events = [event for event in events if "mux" in event[2].lower()]
        self.assertEqual([event[0] for event in render_events], list(range(1, 13)))
        self.assertTrue(all(event[1] == 12 for event in events))
        self.assertEqual(len(mux_events), 1)
        self.assertEqual(events[-1][2], mux_events[0][2])
        self.assertTrue(any("mux" in event[2] for event in events))

        # The muxed MP4 must decode end-to-end without errors.
        proc = subprocess.run(
            [self.ffmpeg, "-v", "error", "-i", str(out), "-f", "null", "-"],
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))

        # Truncated video: audio is trimmed/padded to the rendered length.
        short_settings = c.ConversionSettings(width=24, max_frames=6)
        short_source = c.prepare_source(self.moving, short_settings, backend="ffmpeg")
        short_out = self.dir / "ascii_audio_short.mp4"
        short_result = export_media("MP4", short_out, short_source, short_settings)
        self.assertEqual(short_result.frames, 6)
        short_streams = c.probe_streams(short_out, self.ffmpeg)
        self.assertTrue(short_streams.has_audio)
        self.assertAlmostEqual(short_streams.video_duration, 0.5, delta=0.1)
        self.assertAlmostEqual(
            short_streams.audio_duration, short_streams.video_duration, delta=c.MP4_AV_TOLERANCE
        )

    def test_mp4_without_audio_and_keep_audio_off_are_silent(self) -> None:
        self._require_mp4()
        settings = c.ConversionSettings(width=24)

        noaudio_source = c.prepare_source(self.noaudio, settings, backend="ffmpeg")
        noaudio_out = self.dir / "ascii_noaudio.mp4"
        stages: list[str] = []
        result = export_media(
            "MP4",
            noaudio_out,
            noaudio_source,
            settings,
            progress_cb=lambda current, total, stage: stages.append(stage),
        )
        streams = c.probe_streams(noaudio_out, self.ffmpeg)
        self.assertTrue(streams.has_video)
        self.assertFalse(streams.has_audio)
        self.assertEqual(streams.video_codec, "h264")
        self.assertEqual(streams.pix_fmt, "yuv420p")
        self.assertAlmostEqual(streams.video_duration, 1.0, delta=0.1)
        self.assertIn("无声", result.message)
        self.assertTrue(all("mux" not in stage.lower() for stage in stages))
        self.assertTrue(any("没有音轨" in note for note in result.notes))

        # Source has audio, but the user turned "保留原声" off -> silent MP4.
        muted_settings = c.ConversionSettings(width=24, keep_audio=False)
        muted_source = c.prepare_source(self.moving, muted_settings, backend="ffmpeg")
        muted_out = self.dir / "ascii_muted.mp4"
        muted = export_media("MP4", muted_out, muted_source, muted_settings)
        muted_streams = c.probe_streams(muted_out, self.ffmpeg)
        self.assertTrue(muted_streams.has_video)
        self.assertFalse(muted_streams.has_audio)
        self.assertEqual(muted.frames, 12)
        self.assertIn("无声", muted.message)
        self.assertTrue(any("保留原声" in note for note in muted.notes))

    def test_mp4_detects_audio_when_backend_does_not(self) -> None:
        self._require_mp4()
        try:
            import cv2  # noqa: F401
        except Exception:
            self.skipTest("未安装 OpenCV，跳过音轨补检测试")
        settings = c.ConversionSettings(width=24)
        source = c.prepare_source(self.moving, settings, backend="opencv")
        self.assertIsNone(source.info.has_audio)
        out = self.dir / "ascii_opencv_source.mp4"
        result = export_media("MP4", out, source, settings)
        self.assertEqual(result.frames, 12)
        streams = c.probe_streams(out, self.ffmpeg)
        self.assertTrue(streams.has_audio)
        self.assertEqual(streams.audio_codec, "aac")
        self.assertAlmostEqual(streams.video_duration, 1.0, delta=0.1)
        self.assertAlmostEqual(streams.audio_duration, streams.video_duration, delta=c.MP4_AV_TOLERANCE)
        self.assertTrue(any("检测到音轨" in note for note in result.notes))

    def test_mp4_vfr_input_is_normalised(self) -> None:
        self._require_mp4()
        if not self.vfr.exists():
            self.skipTest("当前 FFmpeg 不支持生成 VFR 测试视频")
        settings = c.ConversionSettings(width=24)
        source = c.prepare_source(self.vfr, settings, backend="ffmpeg")
        out = self.dir / "ascii_vfr.mp4"
        result = export_media("MP4", out, source, settings)
        streams = c.probe_streams(out, self.ffmpeg)
        self.assertTrue(streams.has_video)
        self.assertFalse(streams.has_audio)
        self.assertGreater(source.info.duration, 1.0)
        self.assertAlmostEqual(streams.video_fps, source.fps, delta=0.05)
        self.assertAlmostEqual(streams.video_duration, source.info.duration, delta=0.15)
        self.assertEqual(result.frames, len(list(source.iter_frames())))
        self.assertTrue(any("可变帧率" in note for note in result.notes))

    def test_mp4_from_static_image_is_single_frame_silent(self) -> None:
        if not self.ffmpeg:
            self.skipTest("FFmpeg 不可用，跳过 MP4 测试")
        settings = c.ConversionSettings(width=32)
        source = c.prepare_source(self.gradient, settings)
        out = self.dir / "ascii_image.mp4"
        result = export_media("MP4", out, source, settings)
        self.assertEqual(result.frames, 1)
        self.assertIn("单帧", result.message)
        self.assertTrue(any("静态图" in note for note in result.notes))
        streams = c.probe_streams(out, self.ffmpeg)
        self.assertTrue(streams.has_video)
        self.assertFalse(streams.has_audio)
        self.assertEqual(streams.video_codec, "h264")
        self.assertEqual(streams.pix_fmt, "yuv420p")
        self.assertEqual(
            (streams.width, streams.height),
            (32 * c.HD_STYLE.cell_width, source.rows * c.HD_STYLE.cell_height),
        )

    def test_mp4_without_ffmpeg_raises_clear_error(self) -> None:
        from unittest import mock

        settings = c.ConversionSettings(width=24)
        source = c.prepare_source(self.gradient, settings)
        out = self.dir / "no_ffmpeg.mp4"
        with mock.patch("exporters.mp4.find_ffmpeg", return_value=None):
            with self.assertRaises(c.AsciiAnimationError) as ctx:
                export_media("MP4", out, source, settings)
        message = str(ctx.exception)
        self.assertIn("FFmpeg", message)
        self.assertIn("MP4", message)
        self.assertFalse(out.exists(), "缺少 FFmpeg 时不应留下任何输出文件")

    # ------------------------------------------------------------------
    # Python script exporter (standalone .py player)
    # ------------------------------------------------------------------

    @staticmethod
    def _run_script(
        script: Path,
        *args: str,
        timeout: float = 60.0,
        cwd: Path | None = None,
        window: bool = False,
    ):
        """Run a generated script with only the standard library available.

        ``-I`` (isolated mode) drops the script directory, user site and
        ``PYTHON*`` environment variables; ``-S`` skips ``site`` so no
        third-party package (numpy, Pillow, colorama...) can be imported.
        Terminal playback is requested explicitly with ``--term`` unless
        ``window=True`` leaves the script's default mode untouched.
        """
        mode = () if window else ("--term",)
        return subprocess.run(
            [sys.executable, "-I", "-S", str(script), *mode, *args],
            capture_output=True,
            timeout=timeout,
            cwd=str(cwd) if cwd is not None else None,
        )

    def test_python_script_export_is_standalone_and_plays(self) -> None:
        import ast

        self._require_video()
        settings = c.ConversionSettings(width=32)
        source = c.prepare_source(self.moving, settings, backend="ffmpeg")
        out = self.dir / "player.py"
        seen: list[tuple[int, int]] = []
        result = export_media(
            "Python Script",
            out,
            source,
            settings,
            progress_cb=lambda current, total, stage: seen.append((current, total)),
        )
        self.assertEqual(result.format, "Python Script")
        self.assertEqual(result.frames, 12)
        self.assertEqual(result.path, str(out))
        self.assertGreater(result.bytes_written, 1000)
        self.assertEqual([item[0] for item in seen], list(range(1, 13)))
        self.assertEqual(seen[-1], (12, 12))

        text = out.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("#!/usr/bin/env python3\n"))
        self.assertIn("FRAMES = [", text)
        self.assertIn("TIMELINE = None", text)
        self.assertIn("FPS = 12.000", text)
        self.assertIn("LOOP = False", text)
        self.assertIn("COLOR = True", text)
        self.assertIn("time.sleep", text)
        self.assertIn("38;2;%d;%d;%dm", text)
        # Frame data sits at the top: before the first function definition.
        self.assertLess(text.index("FRAMES = ["), text.index("def _rgb("))
        # The generated script must not depend on the project: top-level imports
        # are standard library modules only and nothing imports converter/exporters.
        tree = ast.parse(text)
        imported = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0])
        self.assertEqual(imported, {"argparse", "os", "sys", "time"})
        self.assertNotIn("ascii-animation-tools", "".join(
            line for line in text.splitlines() if line.startswith("import ") or line.startswith("from ")
        ))
        compile(text, str(out), "exec")

        rows = source.rows
        first_plain = "\n".join("".join(row) for row in source.first_frame().chars.tolist())

        # Clean environment, redirected stdout: plays 12 frames, no escape codes.
        proc = self._run_script(out, "--fps", "400", "--no-color", cwd=self.dir)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        self.assertEqual(proc.stderr, b"")
        # Windows text-mode stdout uses CRLF; compare against LF-normalised text.
        plain = proc.stdout.decode("utf-8").replace("\r\n", "\n")
        self.assertNotIn("\x1b", plain)
        self.assertEqual(plain.count("\n"), 12 * rows)
        self.assertTrue(plain.startswith(first_plain + "\n"))

        # --color wraps every colour run in a 24-bit ANSI foreground code.
        proc = self._run_script(out, "--fps", "400", "--color", cwd=self.dir)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        coloured = proc.stdout.decode("utf-8").replace("\r\n", "\n")
        truecolor = re.findall(r"\x1b\[38;2;(\d+);(\d+);(\d+)m", coloured)
        self.assertTrue(truecolor)
        for r, g, b in truecolor[:50]:
            self.assertTrue(0 <= int(r) <= 255 and 0 <= int(g) <= 255 and 0 <= int(b) <= 255)
        truecolor_codes = set(re.findall(r"\x1b\[38;2;\d+;\d+;\d+m", coloured))
        all_escapes = set(re.findall(r"\x1b\[[0-9;?]*[A-Za-z]", coloured))
        self.assertEqual(all_escapes - truecolor_codes, {"\x1b[0m"}, "只应出现 TrueColor 前景色与重置序列")
        stripped = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", coloured)
        self.assertEqual(stripped, plain, "--color 去掉转义序列后应与 --no-color 输出完全一致")

        # Default (auto) mode with redirected stdout stays plain.
        proc = self._run_script(out, "--fps", "400", cwd=self.dir)
        self.assertEqual(proc.returncode, 0)
        self.assertNotIn(b"\x1b", proc.stdout)
        self.assertEqual(proc.stdout.decode("utf-8").replace("\r\n", "\n"), plain)

    def test_python_script_cli_fps_loop_and_defaults(self) -> None:
        self._require_video()
        settings = c.ConversionSettings(width=24)
        source = c.prepare_source(self.moving, settings, backend="ffmpeg")
        rows = source.rows
        out = self.dir / "player_cli.py"
        export_media("Python Script", out, source, settings)

        # --fps controls playback speed: 12 frames at 24 fps -> ~0.5 s (+ interpreter start).
        started = time.perf_counter()
        proc = self._run_script(out, "--fps", "24", "--no-color", cwd=self.dir)
        elapsed_24 = time.perf_counter() - started
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        self.assertEqual(proc.stdout.count(b"\n"), 12 * rows)
        self.assertGreaterEqual(elapsed_24, 0.45)
        self.assertLess(elapsed_24, 2.5)

        started = time.perf_counter()
        proc = self._run_script(out, "--fps", "600", "--no-color", cwd=self.dir)
        elapsed_fast = time.perf_counter() - started
        self.assertEqual(proc.returncode, 0)
        self.assertLess(elapsed_fast, elapsed_24 - 0.2)

        # --fps validation
        proc = self._run_script(out, "--fps", "0", cwd=self.dir)
        self.assertEqual(proc.returncode, 2)
        self.assertIn(b"--fps", proc.stderr)

        # Without --loop the script exits after one pass; with --loop it keeps going.
        proc = self._run_script(out, "--fps", "600", "--no-color", cwd=self.dir)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.count(b"\n"), 12 * rows)

        child = subprocess.Popen(
            [sys.executable, "-I", "-S", str(out), "--fps", "200", "--no-color", "--loop"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=str(self.dir),
        )
        try:
            deadline = time.time() + 15.0
            lines = 0
            target_lines = 2 * 12 * rows  # two full passes prove looping
            while lines < target_lines and time.time() < deadline:
                line = child.stdout.readline()
                if not line:
                    break
                lines += 1
            self.assertGreaterEqual(lines, target_lines, "--loop 应持续循环播放（至少播完两遍）")
        finally:
            child.kill()
            child.wait(timeout=10)
            child.stdout.close()
            child.stderr.close()

        # Export defaults: colour off / loop on are baked into the script and can
        # still be overridden with --color / --once on the command line.
        custom = c.ConversionSettings(width=24, python_color=False, python_loop=True)
        out2 = self.dir / "player_custom.py"
        result = export_media("Python Script", out2, source, custom)
        self.assertIn("无色", result.message)
        self.assertIn("循环播放", result.message)
        text2 = out2.read_text(encoding="utf-8")
        self.assertIn("COLOR = False", text2)
        self.assertIn("LOOP = True", text2)
        proc = self._run_script(out2, "--fps", "600", "--no-color", "--once", cwd=self.dir)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.count(b"\n"), 12 * rows)
        proc = self._run_script(out2, "--fps", "600", "--color", "--once", cwd=self.dir)
        self.assertEqual(proc.returncode, 0)
        self.assertIn(b"\x1b[38;2;", proc.stdout)

    def test_python_script_dedup_and_size_estimate(self) -> None:
        self._require_video()
        if not self.still.exists():
            self.skipTest("当前 FFmpeg 无法生成静止视频，跳过去重测试")
        settings = c.ConversionSettings(width=32)
        source = c.prepare_source(self.still, settings, backend="ffmpeg")
        self.assertEqual(source.total_frames, 6)
        frame = source.first_frame()
        estimate = estimate_script_size(frame, 6, source.fps)
        self.assertGreater(estimate, 1000)

        out = self.dir / "still_player.py"
        result = export_media("Python Script", out, source, settings)
        self.assertEqual(result.frames, 6, "播放长度（tick 数）不应因去重而改变")
        self.assertIn("1 个不同帧", result.message)
        self.assertTrue(any("去重" in note for note in result.notes))
        text = out.read_text(encoding="utf-8")
        self.assertEqual(text.count("[  # frame "), 1, "6 个相同帧只应内嵌 1 份")
        self.assertIn("TIMELINE = (", text)
        self.assertIn("(0, 6)", text)
        self.assertLess(result.bytes_written, estimate * 0.6, "去重后体积应明显小于逐帧估算")

        # The deduplicated timeline still plays all 6 ticks.
        proc = self._run_script(out, "--fps", "600", "--no-color", cwd=self.dir)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        lines = proc.stdout.decode("utf-8").splitlines()
        self.assertEqual(len(lines), 6 * source.rows)
        block = source.rows
        first = lines[:block]
        for start in range(block, len(lines), block):
            self.assertEqual(lines[start:start + block], first)

        # Estimate tracks the real size closely when every frame is unique.
        moving = c.prepare_source(self.moving, settings, backend="ffmpeg")
        moving_out = self.dir / "moving_est.py"
        moving_result = export_media("Python Script", moving_out, moving, settings)
        moving_estimate = estimate_script_size(moving.first_frame(), moving.total_frames, moving.fps)
        ratio = moving_estimate / moving_result.bytes_written
        self.assertGreater(ratio, 0.6)
        self.assertLess(ratio, 1.6)

    def test_python_script_window_default_and_fallbacks(self) -> None:
        self._require_video()
        settings = c.ConversionSettings(width=24)  # python_window defaults to True
        self.assertTrue(settings.validated().python_window)
        source = c.prepare_source(self.moving, settings, backend="ffmpeg")
        rows = source.rows
        out = self.dir / "player_window.py"
        export_media("Python Script", out, source, settings)
        text = out.read_text(encoding="utf-8")
        self.assertIn("WINDOW = True", text)
        self.assertIn("CHARSET = '@%#*+=-:.'", text)
        self.assertIn("def _play_window(", text)
        self.assertIn("import tkinter as tk", text)
        self.assertIn("--term", text)
        compile(text, str(out), "exec")

        # Clean stdlib-only environment: no Pillow / NumPy, so no window can be
        # shown; the script says so and falls back to terminal playback.
        proc = self._run_script(out, "--fps", "600", "--no-color", window=True)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        self.assertIn("falling back to terminal", proc.stderr.decode("utf-8", "replace"))
        self.assertEqual(proc.stdout.count(b"\n"), 12 * rows)

        # An explicit --window refuses to fall back silently.
        proc = self._run_script(out, "--fps", "600", "--window", window=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("cannot open a Tk window", proc.stderr.decode("utf-8", "replace"))
        self.assertEqual(proc.stdout, b"")

        # Terminal default: WINDOW = False -> plain terminal run, no notice.
        term_settings = c.ConversionSettings(width=24, python_window=False)
        out_term = self.dir / "player_term.py"
        export_media("Python Script", out_term, source, term_settings)
        self.assertIn("WINDOW = False", out_term.read_text(encoding="utf-8"))
        proc = self._run_script(out_term, "--fps", "600", "--no-color", window=True)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stderr, b"")
        self.assertEqual(proc.stdout.count(b"\n"), 12 * rows)
        # ...and --window still forces the window player.
        proc = self._run_script(out_term, "--fps", "600", "--window", window=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("cannot open a Tk window", proc.stderr.decode("utf-8", "replace"))

    def test_python_script_opens_tk_window_when_available(self) -> None:
        # Only meaningful where tkinter, Pillow, NumPy and a display exist.
        try:
            import tkinter
            import numpy  # noqa: F401
            from PIL import ImageTk  # noqa: F401

            probe = tkinter.Tk()
            probe.destroy()
        except Exception as exc:  # pragma: no cover - depends on the machine
            self.skipTest(f"no Tk display / Pillow / NumPy: {exc}")
        self._require_video()
        settings = c.ConversionSettings(width=24, python_loop=True)
        source = c.prepare_source(self.moving, settings, backend="ffmpeg")
        out = self.dir / "player_tk.py"
        export_media("Python Script", out, source, settings)
        proc = subprocess.Popen(
            [sys.executable, str(out), "--fps", "30", "--loop"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            time.sleep(2.5)
            self.assertIsNone(proc.poll(), "窗口播放不应在 2.5 秒内退出或崩溃")
        finally:
            proc.kill()
            _stdout, stderr = proc.communicate(timeout=10)
        self.assertNotIn(b"Traceback", stderr)
        self.assertNotIn(b"falling back", stderr)

    def test_python_script_escapes_special_charsets(self) -> None:
        # Every tricky character in the charset (quotes, backslash, $, backtick,
        # %, ; ...) must survive repr() escaping and be printed verbatim.
        settings = c.ConversionSettings(width=len(SPECIAL_CHARSET), charset=SPECIAL_CHARSET)
        source = self.allchars_source
        out = self.dir / "special.py"
        export_media("Python Script", out, source, settings)
        compile(out.read_text(encoding="utf-8"), str(out), "exec")
        proc = self._run_script(out, "--fps", "600", "--no-color", cwd=self.dir)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        first_line = proc.stdout.decode("utf-8").splitlines()[0]
        self.assertEqual(first_line, SPECIAL_CHARSET)

        # Non-ASCII charsets are written as UTF-8 and printed without garbling.
        unicode_charset = " .:-=+*#%@汉字爱"
        n = len(unicode_charset)
        u_frame = c.ASCIIFrame(
            chars=np.array([list(unicode_charset)], dtype="<U1"),
            colors=np.tile(np.linspace(48, 232, n, dtype=np.uint8)[:, None], (1, 3))[None, :, :],
            char_indices=np.arange(n, dtype=np.int32)[None, :],
            background=None,
        )
        u_settings = c.ConversionSettings(width=n, charset=unicode_charset)
        u_source = _FrameSource(u_frame, self.dir / "unicode.png")
        u_out = self.dir / "unicode_player.py"
        export_media("Python Script", u_out, u_source, u_settings)
        proc = self._run_script(u_out, "--fps", "600", "--no-color", cwd=self.dir)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        self.assertEqual(proc.stdout.decode("utf-8").splitlines()[0], unicode_charset)
        proc = self._run_script(u_out, "--fps", "600", "--color", cwd=self.dir)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        stripped = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", proc.stdout.decode("utf-8"))
        self.assertEqual(stripped.splitlines()[0], unicode_charset)



if __name__ == "__main__":
    unittest.main(verbosity=2)
