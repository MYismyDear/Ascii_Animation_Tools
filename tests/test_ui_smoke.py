"""UI smoke tests for ascii-animation-tools (skipped automatically without Tk/display).

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    import tkinter as tk
    from tkinter import messagebox

    import i18n  # noqa: E402
    import ui  # noqa: E402
    from exporters import EXPORT_FORMATS, FORMAT_EXTENSIONS  # noqa: E402

    TK_IMPORT_ERROR = None
except Exception as exc:  # pragma: no cover - depends on the host Python build
    TK_IMPORT_ERROR = exc

import converter as c  # noqa: E402


def _pump(root: tk.Tk, seconds: float) -> None:
    end = time.time() + seconds
    while time.time() < end:
        root.update()
        time.sleep(0.01)
    root.update()


def _wait_export(root: tk.Tk, app, timeout: float = 40.0) -> bool:
    end = time.time() + timeout
    while app._exporting and time.time() < end:
        root.update()
        time.sleep(0.02)
    root.update()
    return not app._exporting


def _wait_until(root: tk.Tk, predicate, timeout: float = 10.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        root.update()
        if predicate():
            return True
        time.sleep(0.01)
    root.update()
    return bool(predicate())


def _font_px(app) -> int:
    """Absolute pixel size of the font currently used by the text preview."""
    parts = app.root.tk.splitlist(app.preview_text.cget("font"))
    return abs(int(round(float(parts[-1]))))


def _cell_center(app, row: int, col: int) -> tuple[int, int]:
    """Widget-relative pixel centre of one character cell in the text preview."""
    bbox = app.preview_text.bbox(f"{row + 1}.{col}")
    if bbox is None:
        raise AssertionError(f"preview cell ({row}, {col}) is not visible")
    x, y, width, height = bbox
    return x + width // 2, y + height // 2


def _find_bash() -> str | None:
    candidates: list[str] = []
    env_bash = os.environ.get("ASCII_ANIMATION_TEST_BASH")
    if env_bash:
        candidates.append(env_bash)
    if os.name == "nt":
        candidates += [r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe"]
    which = shutil.which("bash")
    if which and "system32" not in which.lower() and "windowsapps" not in which.lower():
        candidates.append(which)
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def _write_textured_gif(path: Path, frames: int = 4) -> None:
    """Write a GIF whose border is a softly drifting grey-blue (meme.gif style).

    Every border cell is picked from a small palette of tones within +-18/255
    of (90, 98, 102), so the border is one colour family but no single colour
    matches it within the solid tolerance.  A warm subject block carries an
    inner patch of the background colour (not connected to the border) and a
    dark shadow that touches the border; both must survive the removal.
    """
    rng = np.random.default_rng(11)
    rows, cols = 24, 36
    offsets = (-18, -9, 0, 9, 18)
    palette = np.array(
        [(90 + a, 98 + b, 102 + c) for a in offsets for b in (-9, 0, 9) for c in (-6, 0, 6)],
        dtype=np.uint8,
    )
    images = []
    for i in range(frames):
        grid = palette[rng.integers(0, len(palette), (rows, cols))]
        grid[6:18, 10:26] = (230, 160, 60)  # warm subject block
        grid[9:12, 16:21] = (92, 99, 101)  # background-coloured patch inside the subject
        grid[18:24, 5:10] = (40, 44, 48)  # dark shadow touching the subject and the border
        grid[6 + i:8 + i, 10:15] = (255, 90, 60)  # moving band -> distinct frames
        pixels = np.repeat(np.repeat(grid, 10, axis=0), 10, axis=1)
        images.append(Image.fromarray(pixels, "RGB"))
    images[0].save(path, save_all=True, append_images=images[1:], duration=100, loop=0, disposal=2)


@unittest.skipIf(TK_IMPORT_ERROR is not None, f"Tkinter 不可用：{TK_IMPORT_ERROR}")
class UISmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory(prefix="ascii_tools_ui_")
        cls.dir = Path(cls._tmp.name)
        cls.out = cls.dir / "out"
        cls.out.mkdir()

        width, height = 64, 36
        xs = np.linspace(0, 1, width)[None, :]
        ys = np.linspace(0, 1, height)[:, None]
        arr = np.zeros((height, width, 3), dtype=np.uint8)
        arr[..., 0] = (xs * 255).astype(np.uint8)
        arr[..., 1] = (ys * 255).astype(np.uint8)
        arr[..., 2] = ((1 - xs) * 220 + 30).astype(np.uint8)
        cls.image = cls.dir / "gradient.png"
        Image.fromarray(arr, "RGB").save(cls.image)

        # Animated GIF: 8 distinct frames, 100 ms each -> 10 fps.
        cls.anim_gif = cls.dir / "moving.gif"
        cls.anim_frames = 8
        gif_frames = []
        for i in range(cls.anim_frames):
            frame = Image.new("RGB", (64, 36), (10 + i * 25, 40, 120))
            pixels = np.array(frame)
            x0 = 2 + i * 7
            pixels[8:26, x0:x0 + 14] = (240, 200 - i * 15, 40 + i * 20)
            gif_frames.append(Image.fromarray(pixels, "RGB"))
        gif_frames[0].save(
            cls.anim_gif,
            save_all=True,
            append_images=gif_frames[1:],
            duration=100,
            loop=0,
            disposal=2,
        )

        cls.video = cls.dir / "moving.mp4"
        cls.video_frames = 24
        cls.audio_video = cls.dir / "moving_audio.mp4"
        cls.audio_video_frames = 24
        ffmpeg = c.find_ffmpeg()
        if ffmpeg:
            try:
                proc = subprocess.run(
                    [
                        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                        "-f", "lavfi", "-i", "testsrc2=size=96x54:rate=12:duration=2",
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                        str(cls.video),
                    ],
                    capture_output=True,
                    timeout=60,
                )
                if proc.returncode != 0:
                    cls.video = None
                proc = subprocess.run(
                    [
                        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                        "-f", "lavfi", "-i", "testsrc2=size=96x54:rate=12:duration=2",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-shortest", str(cls.audio_video),
                    ],
                    capture_output=True,
                    timeout=60,
                )
                if proc.returncode != 0:
                    cls.audio_video = None
            except Exception:
                cls.video = None
                cls.audio_video = None
        else:
            cls.video = None
            cls.audio_video = None

        # Patch modal dialogs so tests never block.
        cls._orig_messagebox = {
            name: getattr(messagebox, name) for name in ("showerror", "showinfo", "showwarning", "askokcancel")
        }
        cls.messages: list[tuple] = []
        cls.ask_result = True
        messagebox.showerror = lambda *args, **kwargs: cls.messages.append(("error", args))
        messagebox.showinfo = lambda *args, **kwargs: cls.messages.append(("info", args))
        messagebox.showwarning = lambda *args, **kwargs: cls.messages.append(("warning", args))
        messagebox.askokcancel = lambda *args, **kwargs: (cls.messages.append(("ask", args)) or cls.ask_result)

    @classmethod
    def tearDownClass(cls) -> None:
        for name, func in cls._orig_messagebox.items():
            setattr(messagebox, name, func)
        cls._tmp.cleanup()

    def setUp(self) -> None:
        type(self).messages.clear()
        type(self).ask_result = True
        i18n.set_language(i18n.DEFAULT_LANGUAGE)  # every test starts in English
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"无法创建 Tk 窗口：{exc}")
        self.app = ui.AsciiAnimationApp(self.root)
        self.root.update()

    def tearDown(self) -> None:
        try:
            if self.app._exporting:
                self.app.cancel_export()
                _wait_export(self.root, self.app, timeout=10)
            self.root.destroy()
        except Exception:
            pass
        i18n.set_language(i18n.DEFAULT_LANGUAGE)

    # ------------------------------------------------------------------

    def test_fixed_fullscreen_window(self) -> None:
        app = self.app
        self.assertEqual(app.screen_w, self.root.winfo_screenwidth())
        self.assertEqual(app.screen_h, self.root.winfo_screenheight())
        self.assertEqual(app.target_w, app.screen_w)
        self.assertEqual(app.target_h, app.screen_h)
        self.assertEqual(app.degraded, app.screen_w < 1920 or app.screen_h < 1080)

        # The window opens directly in fullscreen and cannot be resized,
        # shrunk or stretched in any way.
        self.assertTrue(app._fullscreen)
        self.assertEqual(int(self.root.attributes("-fullscreen")), 1)
        self.assertEqual(self.root.resizable(), (0, 0))
        self.assertEqual(self.root.minsize(), (app.screen_w, app.screen_h))
        self.assertEqual(self.root.maxsize(), (app.screen_w, app.screen_h))
        self.assertFalse(hasattr(app, "fullscreen_btn"))
        self.assertFalse(hasattr(app, "toggle_fullscreen"))

        # Header: language selector (English default) + Exit button.
        self.assertEqual(i18n.get_language(), "en")
        self.assertEqual(app.language_combo.get(), "English")
        self.assertEqual(tuple(app.language_combo.cget("values")), i18n.language_labels())
        self.assertEqual(len(i18n.language_labels()), 9)
        self.assertEqual(app.language_label.cget("text"), "Language")
        self.assertEqual(app.exit_btn.cget("text"), "Exit")

        placeholder = app.preview_text.get("1.0", "end-1c")
        self.assertIn("ASCII", placeholder)
        self.assertIn("PREVIEW", placeholder)
        self.assertIn("Fullscreen", placeholder)
        self.assertEqual(app.counter_var.get(), "Frame 0 / 0")

        self.assertTrue(app.load_file(self.image))
        _pump(self.root, 0.25)
        preview_before = app.preview_text.get("1.0", "end-1c")
        self.assertGreater(len(preview_before), 100)

        # Esc only stops preview playback: the window stays fullscreen/fixed.
        app._on_escape()
        _pump(self.root, 0.2)
        self.assertTrue(app._fullscreen)
        self.assertEqual(int(self.root.attributes("-fullscreen")), 1)
        self.assertEqual(self.root.resizable(), (0, 0))
        self.assertEqual(self.root.minsize(), (app.screen_w, app.screen_h))
        self.assertEqual(self.root.maxsize(), (app.screen_w, app.screen_h))
        self.assertEqual(app.preview_text.get("1.0", "end-1c"), preview_before)

    def test_language_selector_switches_ui_live(self) -> None:
        app = self.app
        # Placeholder is re-rendered in the newly selected language.
        app.language_var.set("日本語")
        app._on_language_selected()
        _pump(self.root, 0.05)
        self.assertEqual(i18n.get_language(), "ja")
        self.assertEqual(app.language_label.cget("text"), "言語")
        self.assertEqual(app.exit_btn.cget("text"), "終了")
        self.assertEqual(app.status_var.get(), i18n.translate("就绪 · 请选择图片或视频文件", "ja"))
        self.assertIn(i18n.translate("从左侧选择图片或视频文件开始预览\n\n", "ja"), app.preview_text.get("1.0", "end-1c"))
        self.assertEqual(app.zoom_display_var.get(), i18n.translate("适应窗口", "ja"))
        self.assertEqual(app.width_text.get(), i18n.translate("{n} 列", "ja", n=100))

        # Loaded file info, timeline labels and status follow every language.
        self.assertTrue(app.load_file(self.anim_gif))
        _pump(self.root, 0.3)
        self.assertEqual(app.zoom_var.get(), ui.ZOOM_FIT)
        app.zoom_var.set("50%")
        app._on_zoom_changed()
        for code, native, _english in i18n.LANGUAGES:
            with self.subTest(lang=code):
                app.language_var.set(native)
                app._on_language_selected()
                _pump(self.root, 0.05)
                self.assertEqual(i18n.get_language(), code)
                self.assertEqual(app.language_label.cget("text"), i18n.translate("语言", code))
                self.assertEqual(app.exit_btn.cget("text"), i18n.translate("退出", code))
                self.assertEqual(app.choose_btn.cget("text"), i18n.translate("选择文件", code))
                self.assertEqual(app.convert_btn.cget("text"), i18n.translate("开始转换", code))
                self.assertEqual(app.cancel_btn.cget("text"), i18n.translate("取消", code))
                self.assertEqual(app.play_btn.cget("text"), i18n.translate("▶ 播放所选", code))
                self.assertEqual(app.format_hint_var.get(), i18n.translate(".png · 高清位图（当前帧）", code))
                self.assertEqual(app.zoom_display_var.get(), "50%")
                self.assertEqual(app.width_text.get(), i18n.translate("{n} 列", code, n=100))
                self.assertIn(i18n.translate("无音轨", code), app.file_info_var.get())
                self.assertIn(i18n.translate("Pillow 动画", code), app.file_info_var.get())
                self.assertEqual(
                    app.counter_var.get(), i18n.translate("帧 {index} / {total}", code, index=1, total=self.anim_frames)
                )
                self.assertIn(
                    i18n.translate("第 {index} / {total} 帧 · {time}", code, index=1, total=self.anim_frames, time="00:00.00"),
                    app.timeline_info_var.get(),
                )
                self.assertIn(i18n.translate("已选 第 {start}–{end} 帧 · {count} 帧 · {seconds} s", code,
                                             start=1, end=self.anim_frames, count=self.anim_frames, seconds="0.80"),
                              app.timeline_range_var.get())
                self.assertEqual(
                    app.status_var.get(),
                    i18n.translate(
                        "预览缩放：{value}（实际 {percent}% · 仅影响显示，不改变字符宽度 {columns} 列）。",
                        code,
                        value="50%",
                        percent="50",
                        columns=100,
                    ),
                )

        # The localized "fit" label maps back to the internal zoom value.
        app.language_var.set("العربية")
        app._on_language_selected()
        _pump(self.root, 0.05)
        fit_label = i18n.translate("适应窗口", "ar")
        self.assertEqual(app.zoom_combo.cget("values")[0], fit_label)
        app.zoom_display_var.set(fit_label)
        app._on_zoom_changed(types.SimpleNamespace())
        self.assertEqual(app.zoom_var.get(), ui.ZOOM_FIT)
        self.assertEqual(app.zoom_display_var.get(), fit_label)

        # Selecting the same language again is a no-op; unknown labels reset.
        app.language_var.set("العربية")
        app._on_language_selected()
        self.assertEqual(i18n.get_language(), "ar")
        app.language_var.set("Klingon")
        app._on_language_selected()
        self.assertEqual(i18n.get_language(), "ar")
        self.assertEqual(app.language_var.get(), "العربية")

        # Back to the default language restores English everywhere.
        app.language_var.set("English")
        app._on_language_selected()
        _pump(self.root, 0.05)
        self.assertEqual(i18n.get_language(), "en")
        self.assertEqual(app.exit_btn.cget("text"), "Exit")
        self.assertEqual(app.play_btn.cget("text"), "▶ Play selection")
        self.assertIn("no audio", app.file_info_var.get())
        self.assertEqual(app.counter_var.get(), f"Frame 1 / {self.anim_frames}")

    def test_manual_erase_area_and_colour_in_preview_and_export(self) -> None:
        app = self.app
        image_bytes_before = self.image.read_bytes()
        self.assertTrue(app.load_file(self.image))
        _pump(self.root, 0.3)
        self.assertFalse(app._timeline_active)
        self.assertIsNone(app._erase_tool)
        self.assertEqual(str(app.erase_rect_check.cget("state")), "normal")
        self.assertEqual(str(app.erase_color_check.cget("state")), "normal")
        self.assertEqual(str(app.erase_undo_btn.cget("state")), "disabled")
        self.assertEqual(str(app.erase_clear_btn.cget("state")), "disabled")
        self.assertEqual(
            app.erase_hint_var.get(),
            i18n.t("框选清除：在预览上拖动框选；取色清除：在预览上点击颜色。清除只作用于所选区域或颜色，可随时撤销。"),
        )
        self.assertEqual(app.preview_text.cget("cursor"), "arrow")

        base = app._current_frame
        cols, rows = base.cols, base.rows
        base_chars = base.chars.copy()
        base_colors = base.colors.copy()
        base_indices = base.char_indices.copy()
        base_source = base.source_rgb.copy()
        self.assertIsNotNone(base_source)

        # Clicking the preview without an active tool changes nothing.
        x, y = _cell_center(app, 1, 3)
        self.assertIsNone(app._on_preview_press(types.SimpleNamespace(x=x, y=y)))
        self.assertEqual(app._erase_rects, [])
        self.assertEqual(app._erase_colors, [])

        # --- Area erase: toggle the tool and drag a rectangle on the preview ---
        app.erase_rect_var.set(True)
        app._on_erase_rect_toggled()
        _pump(self.root, 0.05)
        self.assertEqual(app._erase_tool, "rect")
        self.assertTrue(app.erase_rect_var.get())
        self.assertFalse(app.erase_color_var.get())
        self.assertEqual(app.preview_text.cget("cursor"), "crosshair")
        self.assertEqual(
            app.status_var.get(),
            i18n.t("框选清除：在预览画面上按住并拖动选择要清除的区域（Esc 取消）。"),
        )

        x0, y0 = _cell_center(app, 2, 3)
        x1, y1 = _cell_center(app, 5, 8)
        self.assertEqual(app._on_preview_press(types.SimpleNamespace(x=x0, y=y0)), "break")
        self.assertEqual(app._erase_drag, (2, 3, 2, 3))
        self.assertTrue(app.preview_text.tag_ranges("erase_sel"))
        self.assertEqual(app._on_preview_drag(types.SimpleNamespace(x=x1, y=y1)), "break")
        self.assertEqual(app._erase_drag, (2, 3, 5, 8))
        self.assertEqual(app._on_preview_release(types.SimpleNamespace(x=x1, y=y1)), "break")
        self.assertIsNone(app._erase_drag)
        self.assertFalse(app.preview_text.tag_ranges("erase_sel"))
        self.assertEqual(app._erase_rects, [(3 / cols, 2 / rows, 9 / cols, 6 / rows)])
        self.assertEqual(
            app.status_var.get(),
            i18n.t(
                "已清除框选区域：第 {r0}–{r1} 行、第 {c0}–{c1} 列（共 {cells} 格），仅这些格子变为黑色空格。",
                r0=3, r1=6, c0=4, c1=9, cells=24,
            ),
        )
        self.assertEqual(
            app.erase_hint_var.get(),
            i18n.t(
                "已手动清除 {rects} 个区域、{colors} 种颜色：预览、时间线与导出同步生效，原文件不会被修改。",
                rects=1, colors=0,
            ),
        )
        self.assertEqual(str(app.erase_undo_btn.cget("state")), "normal")
        self.assertEqual(str(app.erase_clear_btn.cget("state")), "normal")
        _pump(self.root, 0.35)

        erased = np.zeros((rows, cols), dtype=bool)
        erased[2:6, 3:9] = True
        frame = app._current_frame
        self.assertTrue(np.all(frame.chars[erased] == " "))
        self.assertTrue(np.all(frame.colors[erased] == 0))
        self.assertTrue(np.all(frame.background[erased]))
        np.testing.assert_array_equal(frame.chars[~erased], base_chars[~erased])
        np.testing.assert_array_equal(frame.colors[~erased], base_colors[~erased])
        np.testing.assert_array_equal(frame.char_indices[~erased], base_indices[~erased])
        self.assertEqual(app.preview_text.get("1.0", "end-1c"), frame.to_text())
        # Source colours stay intact so the colour picker always reads the original picture.
        np.testing.assert_array_equal(frame.source_rgb, base_source)

        # Esc cancels the tool but keeps the erase rule.
        self.assertEqual(app._on_escape(), "break")
        self.assertIsNone(app._erase_tool)
        self.assertFalse(app.erase_rect_var.get())
        self.assertEqual(app.preview_text.cget("cursor"), "arrow")
        self.assertEqual(app.status_var.get(), i18n.t("已取消手动清除工具。"))
        self.assertEqual(len(app._erase_rects), 1)
        _pump(self.root, 0.1)

        # --- Colour erase: one click removes every cell of that colour family ---
        app.erase_color_var.set(True)
        app._on_erase_color_toggled()
        _pump(self.root, 0.05)
        self.assertEqual(app._erase_tool, "color")
        self.assertFalse(app.erase_rect_var.get())
        self.assertTrue(app.erase_color_var.get())
        self.assertEqual(
            app.status_var.get(),
            i18n.t("取色清除：在预览画面上点击要清除的颜色，所有相近颜色的字符格会一起清除（Esc 取消）。"),
        )
        pick_row, pick_col = 20, 50
        picked = tuple(int(v) for v in base_source[pick_row, pick_col])
        x, y = _cell_center(app, pick_row, pick_col)
        self.assertEqual(app._on_preview_press(types.SimpleNamespace(x=x, y=y)), "break")
        self.assertEqual(app._erase_colors, [picked])
        matching = c.erase_color_mask(base_source, [picked])
        self.assertGreater(int(matching.sum()), 0)
        self.assertEqual(
            app.status_var.get(),
            i18n.t(
                "已清除颜色 rgb({r},{g},{b})：画面中 {count} 个相近颜色的字符格一起变为黑色空格。",
                r=picked[0], g=picked[1], b=picked[2], count=int(matching.sum()),
            ),
        )
        self.assertEqual(
            app.erase_hint_var.get(),
            i18n.t(
                "已手动清除 {rects} 个区域、{colors} 种颜色：预览、时间线与导出同步生效，原文件不会被修改。",
                rects=1, colors=1,
            ),
        )
        _pump(self.root, 0.35)
        frame = app._current_frame
        both = erased | matching
        self.assertTrue(np.all(frame.chars[both] == " "))
        self.assertTrue(np.all(frame.colors[both] == 0))
        np.testing.assert_array_equal(frame.chars[~both], base_chars[~both])
        np.testing.assert_array_equal(frame.colors[~both], base_colors[~both])

        # Picking the same colour again is refused without adding a rule.
        self.assertEqual(app._on_preview_press(types.SimpleNamespace(x=x, y=y)), "break")
        self.assertEqual(app._erase_colors, [picked])
        self.assertEqual(len(app._erase_history), 2)
        self.assertEqual(
            app.status_var.get(),
            i18n.t("该颜色已在清除列表中：rgb({r},{g},{b})，无需重复添加。", r=picked[0], g=picked[1], b=picked[2]),
        )

        # --- Undo / clear restore exactly the untouched picture ---
        app.undo_erase()
        self.assertEqual(app._erase_colors, [])
        self.assertEqual(len(app._erase_rects), 1)
        self.assertEqual(app.status_var.get(), i18n.t("已撤销上一次手动清除，画面已恢复该部分。"))
        _pump(self.root, 0.35)
        frame = app._current_frame
        self.assertTrue(np.all(frame.chars[erased] == " "))
        np.testing.assert_array_equal(frame.chars[~erased], base_chars[~erased])
        np.testing.assert_array_equal(frame.colors[~erased], base_colors[~erased])

        app.undo_erase()
        self.assertEqual(app._erase_rects, [])
        _pump(self.root, 0.35)
        frame = app._current_frame
        np.testing.assert_array_equal(frame.chars, base_chars)
        np.testing.assert_array_equal(frame.colors, base_colors)
        np.testing.assert_array_equal(frame.char_indices, base_indices)
        self.assertIsNone(frame.background)
        self.assertEqual(str(app.erase_undo_btn.cget("state")), "disabled")
        self.assertEqual(
            app.erase_hint_var.get(),
            i18n.t("框选清除：在预览上拖动框选；取色清除：在预览上点击颜色。清除只作用于所选区域或颜色，可随时撤销。"),
        )
        app.undo_erase()
        self.assertEqual(app.status_var.get(), i18n.t("没有可撤销的手动清除。"))
        app.clear_erase()
        self.assertEqual(app.status_var.get(), i18n.t("没有手动清除可清空。"))

        # --- Export: the erase rule reaches the exported file ---
        app._apply_erase_rect(0, 0, 3, 9)
        _pump(self.root, 0.35)
        settings = app._read_settings()
        self.assertEqual(settings.erase_rects, tuple(app._erase_rects))
        self.assertEqual(len(settings.erase_rects), 1)
        app.format_var.set("PNG")
        app._on_format_changed()
        target = self.out / "ui_erase.png"
        app.export_path_var.set(str(target))
        _pump(self.root, 0.05)
        app.start_export()
        self.root.update()
        self.assertTrue(_wait_export(self.root, app, timeout=30))
        self.assertTrue(target.is_file())
        hd = c.HD_STYLE
        with Image.open(target) as exported:
            pixels = np.asarray(exported.convert("RGB"))
        self.assertEqual(int(pixels[: 4 * hd.cell_height, : 10 * hd.cell_width].max()), 0)
        self.assertGreater(
            int(
                pixels[
                    12 * hd.cell_height : 13 * hd.cell_height,
                    20 * hd.cell_width : 21 * hd.cell_width,
                ].max()
            ),
            0,
        )

        # Clearing all erases brings the preview back; the source file is untouched.
        app.clear_erase()
        self.assertEqual(app.status_var.get(), i18n.t("已清空全部手动清除，画面恢复为自动处理结果。"))
        _pump(self.root, 0.35)
        self.assertIsNone(app._current_frame.background)
        np.testing.assert_array_equal(app._current_frame.chars, base_chars)
        self.assertEqual(self.image.read_bytes(), image_bytes_before)

        # --- Animated GIF: the rule covers every frame; the tool turns off on play ---
        self.assertTrue(app.load_file(self.anim_gif))
        _pump(self.root, 0.3)
        self.assertEqual(app._erase_rects, [])
        self.assertEqual(app._erase_colors, [])
        self.assertEqual(app._erase_history, [])
        self.assertIsNone(app._erase_tool)
        app.erase_rect_var.set(True)
        app._on_erase_rect_toggled()
        self.assertEqual(app._erase_tool, "rect")
        app._apply_erase_rect(2, 2, 5, 9)
        _pump(self.root, 0.4)
        app._set_playhead(3)
        self.assertTrue(
            _wait_until(self.root, lambda: f"frame 4 / {self.anim_frames}" in app.preview_meta_var.get()),
            "逐帧预览未刷新",
        )
        _pump(self.root, 0.2)
        frame = app._current_frame
        self.assertTrue(np.all(frame.chars[2:6, 2:10] == " "))
        self.assertTrue(np.all(frame.colors[2:6, 2:10] == 0))
        self.assertTrue(np.all(frame.background[2:6, 2:10]))
        # A subject cell of frame 4 outside the rect keeps its glyph and colour.
        self.assertNotEqual(frame.chars[10, 45], " ")
        self.assertFalse(frame.background[10, 45])
        self.assertIn(tuple(app._erase_rects), app._filmstrip_signature()[3])
        self.assertTrue(
            _wait_until(
                self.root,
                lambda: len(app._thumbs) == len(app._timeline_geometry()["frames"])
                and all(thumb is not None for thumb in app._thumbs)
                and app._thumbs_sig == app._filmstrip_signature(),
            ),
            "胶片条缩略图未按清除规则重绘",
        )
        app.toggle_play()
        self.assertTrue(app._playing)
        self.assertIsNone(app._erase_tool)
        self.assertFalse(app.erase_rect_var.get())
        app.toggle_play()
        self.assertFalse(app._playing)
        _pump(self.root, 0.2)

        # --- Live language switch translates the erase controls and hint ---
        app.language_var.set("日本語")
        app._on_language_selected()
        _pump(self.root, 0.05)
        self.assertEqual(app.erase_rect_check.cget("text"), i18n.translate("框选清除", "ja"))
        self.assertEqual(app.erase_color_check.cget("text"), i18n.translate("取色清除", "ja"))
        self.assertEqual(app.erase_undo_btn.cget("text"), i18n.translate("撤销", "ja"))
        self.assertEqual(app.erase_clear_btn.cget("text"), i18n.translate("清空", "ja"))
        self.assertEqual(
            app.erase_hint_var.get(),
            i18n.translate(
                "已手动清除 {rects} 个区域、{colors} 种颜色：预览、时间线与导出同步生效，原文件不会被修改。",
                "ja",
                rects=1,
                colors=0,
            ),
        )

    def test_preview_sliders_formats_and_validation(self) -> None:
        app = self.app
        self.assertTrue(app.load_file(self.image))
        _pump(self.root, 0.25)
        self.assertIn("100 × ", app.preview_meta_var.get())
        self.assertIn("gradient.png", app.file_info_var.get())
        self.assertIn("Pillow", app.file_info_var.get())
        self.assertEqual(app.counter_var.get(), "Frame 1 / 1")
        self.assertTrue(app.export_path_var.get().endswith("gradient_ascii.png"))
        # A single-frame image never shows the timeline card.
        self.assertFalse(app._timeline_active)
        self.assertFalse(bool(app.timeline_card.winfo_ismapped()))
        self.assertEqual(app.zoom_var.get(), ui.ZOOM_FIT)

        old_text = app.preview_text.get("1.0", "end-1c")
        app.charset_var.set("")
        _pump(self.root, 0.3)
        self.assertIn("character set", app.status_var.get())
        self.assertEqual(app.preview_text.get("1.0", "end-1c"), old_text)  # keep last valid frame

        app.charset_var.set("@%#*+=-:.")
        _pump(self.root, 0.3)
        self.assertIn("Preview updated", app.status_var.get())

        app.width_var.set(60.0)
        app._on_width("60")
        app.brightness_var.set(20.0)
        app._on_brightness("20")
        app.contrast_var.set(150.0)
        app._on_contrast("150")
        _pump(self.root, 0.4)
        self.assertTrue(app.preview_meta_var.get().startswith("60 × "))
        self.assertEqual(app.brightness_text.get(), "+20")
        self.assertEqual(app.contrast_text.get(), "150%")
        self.assertEqual(app.width_text.get(), "60 cols")
        rows = int(app.preview_meta_var.get().split(" × ")[1].split(" ")[0])
        self.assertEqual(len(app.preview_text.get("1.0", "end-1c")), 60 * rows + (rows - 1))

        # PNG: quality controls hidden/disabled
        self.assertFalse(bool(app.quality_box.winfo_ismapped()))
        self.assertEqual(str(app.quality_scale.cget("state")), "disabled")
        self.assertEqual(app.format_hint_var.get().split(" ")[0], ".png")

        # JPEG: quality controls shown and editable, auto path switches extension
        app.format_var.set("JPEG")
        app._on_format_changed()
        _pump(self.root, 0.1)
        self.assertTrue(bool(app.quality_box.winfo_ismapped()))
        self.assertEqual(str(app.quality_scale.cget("state")), "normal")
        self.assertTrue(app.export_path_var.get().endswith("gradient_ascii.jpg"))
        app.quality_var.set(35.0)
        app._on_quality("35")
        self.assertEqual(app.quality_text.get(), "35")

        # GIF: quality controls hidden again
        app.format_var.set("GIF")
        app._on_format_changed()
        _pump(self.root, 0.1)
        self.assertFalse(bool(app.quality_box.winfo_ismapped()))
        self.assertEqual(str(app.quality_scale.cget("state")), "disabled")
        self.assertTrue(app.export_path_var.get().endswith("gradient_ascii.gif"))

        # MP4: JPEG quality hidden, MP4 options shown; a static image has no
        # audio track, so "保留原声" is unchecked and disabled with a hint.
        app.format_var.set("MP4")
        app._on_format_changed()
        _pump(self.root, 0.1)
        self.assertFalse(bool(app.quality_box.winfo_ismapped()))
        self.assertTrue(bool(app.mp4_box.winfo_ismapped()))
        self.assertEqual(str(app.keep_audio_check.cget("state")), "disabled")
        self.assertFalse(app.keep_audio_var.get())
        self.assertIn("no audio", app.keep_audio_hint_var.get())
        self.assertEqual(app.format_hint_var.get().split(" ")[0], ".mp4")
        self.assertTrue(app.export_path_var.get().endswith("gradient_ascii.mp4"))

        # Python Script: MP4 options hidden, Python options shown; colour on by
        # default, loop off, auto path switches to .py, size estimate visible.
        app.format_var.set("Python Script")
        app._on_format_changed()
        _pump(self.root, 0.1)
        self.assertFalse(bool(app.mp4_box.winfo_ismapped()))
        self.assertTrue(bool(app.python_box.winfo_ismapped()))
        self.assertEqual(str(app.python_color_check.cget("state")), "normal")
        self.assertEqual(str(app.python_loop_check.cget("state")), "normal")
        self.assertTrue(app.python_color_var.get())
        self.assertFalse(app.python_loop_var.get())
        self.assertEqual(app.format_hint_var.get().split(" ")[0], ".py")
        self.assertTrue(app.export_path_var.get().endswith("gradient_ascii.py"))
        self.assertIn("Estimated file size: about", app.python_size_var.get())

    def test_export_all_formats_through_worker(self) -> None:
        app = self.app
        source = self.video or self.image
        self.assertTrue(app.load_file(source))
        _pump(self.root, 0.25)
        app.width_var.set(40.0)
        app._on_width("40")
        _pump(self.root, 0.35)
        is_video = app._preview_data.info.kind == "video"
        expected_anim_frames = self.video_frames if is_video else 1
        rows = int(app.preview_meta_var.get().split(" × ")[1].split(" ")[0])

        for fmt in EXPORT_FORMATS:
            with self.subTest(fmt=fmt):
                if fmt == "MP4" and not c.find_ffmpeg():
                    continue  # MP4 export requires FFmpeg; covered by the error test
                app.format_var.set(fmt)
                app._on_format_changed()
                _pump(self.root, 0.08)
                ext = FORMAT_EXTENSIONS[fmt]
                target = self.out / f"ui_{fmt.lower().replace(' ', '_')}{ext}"
                app.export_path_var.set(str(target))  # user-custom path (trace disables auto)
                _pump(self.root, 0.05)
                app.start_export()
                self.root.update()
                self.assertTrue(app._exporting, "导出应在后台线程中进行")
                self.assertEqual(app.convert_btn.cget("text"), "Converting…")
                self.assertEqual(str(app.cancel_btn.cget("state")), "normal")
                if fmt == "MP4":
                    self.assertEqual(str(app.crf_combo.cget("state")), "disabled")
                if fmt == "Python Script":
                    self.assertEqual(str(app.python_color_check.cget("state")), "disabled")
                    self.assertEqual(str(app.python_loop_check.cget("state")), "disabled")
                self.assertTrue(_wait_export(self.root, app, timeout=45), f"{fmt} 导出超时")

                self.assertTrue(target.is_file(), f"{fmt} 未生成文件")
                self.assertGreater(target.stat().st_size, 0)
                expected_frames = 1 if fmt in ("PNG", "JPEG") else expected_anim_frames
                self.assertAlmostEqual(app.progress_value.get(), 100.0)
                self.assertEqual(app.percent_var.get(), "100%")
                self.assertTrue(app.progress_text.get().startswith("Done"))
                self.assertEqual(app.counter_var.get(), f"Frame {expected_frames} / {expected_frames}")
                self.assertIn("Saved to", app.status_var.get())
                self.assertEqual(self.messages[-1][0], "info", f"{fmt} 未弹出完成提示：{self.messages[-1]}")
                self.assertIn("Conversion complete", self.messages[-1][1][0])
                # controls restored
                self.assertEqual(str(app.convert_btn.cget("state")), "normal")
                self.assertEqual(str(app.cancel_btn.cget("state")), "disabled")
                self.assertEqual(str(app.format_combo.cget("state")), "readonly")
                self.assertEqual(str(app.choose_btn.cget("state")), "normal")
                if fmt == "MP4":
                    self.assertEqual(str(app.crf_combo.cget("state")), "readonly")
                if fmt == "Python Script":
                    self.assertEqual(str(app.python_color_check.cget("state")), "normal")
                    self.assertEqual(str(app.python_loop_check.cget("state")), "normal")

                if fmt == "PNG":
                    with Image.open(target) as image:
                        self.assertEqual(image.format, "PNG")
                        self.assertEqual(image.size, (40 * c.HD_STYLE.cell_width, rows * c.HD_STYLE.cell_height))
                elif fmt == "JPEG":
                    with Image.open(target) as image:
                        self.assertEqual(image.format, "JPEG")
                        self.assertEqual(image.size, (40 * c.HD_STYLE.cell_width, rows * c.HD_STYLE.cell_height))
                elif fmt == "GIF":
                    with Image.open(target) as image:
                        self.assertEqual(image.n_frames, expected_anim_frames)
                        self.assertEqual(image.size, (40 * c.GIF_STYLE.cell_width, rows * c.GIF_STYLE.cell_height))
                elif fmt == "HTML":
                    text = target.read_text(encoding="utf-8")
                    self.assertTrue(text.startswith("<!DOCTYPE html>"))
                    self.assertIn('<span style="color:rgb(', text)
                    self.assertNotIn("background:rgb(", text)
                    self.assertNotRegex(text, r"https?://")
                elif fmt == "Shell":
                    script = target.read_text(encoding="utf-8")
                    self.assertTrue(script.startswith("#!/usr/bin/env bash\n"))
                    self.assertIn("frame_0()", script)
                    self.assertIn(f"frame_{expected_anim_frames - 1}()", script)
                    self.assertIn("clear 2>/dev/null", script)
                    self.assertIn("printf '%b\\n'", script)
                    self.assertIn('sleep "$FRAME_DELAY"', script)
                    bash = _find_bash()
                    if bash:
                        proc = subprocess.run([bash, "-n", str(target)], capture_output=True, timeout=20)
                        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
                elif fmt == "Python Script":
                    script = target.read_text(encoding="utf-8")
                    self.assertTrue(script.startswith("#!/usr/bin/env python3\n"))
                    self.assertIn("FRAMES = [", script)
                    self.assertIn("TIMELINE = ", script)
                    compile(script, str(target), "exec")
                    # Run it with the standard library only (isolated, no site-packages).
                    proc = subprocess.run(
                        [sys.executable, "-I", "-S", str(target), "--term", "--fps", "600", "--no-color"],
                        capture_output=True,
                        timeout=60,
                    )
                    self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
                    self.assertEqual(proc.stdout.count(b"\n"), expected_frames * rows)
                    self.assertNotIn(b"\x1b", proc.stdout)
                elif fmt == "MP4":
                    streams = c.probe_streams(target)
                    self.assertTrue(streams.has_video)
                    self.assertEqual(streams.video_codec, "h264")
                    self.assertEqual(streams.pix_fmt, "yuv420p")
                    # The UI test video has no audio track -> silent MP4.
                    self.assertFalse(streams.has_audio)
                    self.assertEqual(streams.audio_codec, "")
                    self.assertEqual(
                        (streams.width, streams.height),
                        (40 * c.HD_STYLE.cell_width, rows * c.HD_STYLE.cell_height),
                    )
                    if is_video:
                        self.assertAlmostEqual(streams.video_fps, 12.0, delta=0.05)
                        self.assertAlmostEqual(
                            streams.video_duration, self.video_frames / 12.0, delta=0.1
                        )

    def test_mp4_audio_options_and_two_stage_progress(self) -> None:
        if not self.audio_video or not self.video:
            self.skipTest("需要 FFmpeg 生成带音轨 / 无音轨测试视频")
        app = self.app
        app.width_var.set(32.0)
        app._on_width("32")

        # --- image input: MP4 options shown, keep-audio disabled ----------
        self.assertTrue(app.load_file(self.image))
        _pump(self.root, 0.2)
        app.format_var.set("MP4")
        app._on_format_changed()
        _pump(self.root, 0.1)
        self.assertTrue(bool(app.mp4_box.winfo_ismapped()))
        self.assertFalse(bool(app.quality_box.winfo_ismapped()))
        self.assertEqual(str(app.keep_audio_check.cget("state")), "disabled")
        self.assertFalse(app.keep_audio_var.get())
        self.assertIn("no audio", app.keep_audio_hint_var.get())
        self.assertEqual(str(app.crf_combo.cget("state")), "readonly")
        self.assertEqual(tuple(app.crf_combo.cget("values")), ("18", "23", "28"))
        self.assertEqual(app.crf_var.get(), "23")
        self.assertTrue(app.export_path_var.get().endswith("gradient_ascii.mp4"))

        # --- no-audio video: checkbox stays disabled and unchecked --------
        self.assertTrue(app.load_file(self.video))
        _pump(self.root, 0.25)
        self.assertEqual(str(app.keep_audio_check.cget("state")), "disabled")
        self.assertFalse(app.keep_audio_var.get())
        self.assertIn("No audio track", app.keep_audio_hint_var.get())
        self.assertFalse(app._read_settings().keep_audio)

        # --- video with audio: checked by default, editable ----------------
        self.assertTrue(app.load_file(self.audio_video))
        _pump(self.root, 0.25)
        self.assertIn("with audio", app.file_info_var.get())
        self.assertEqual(str(app.keep_audio_check.cget("state")), "normal")
        self.assertTrue(app.keep_audio_var.get())
        self.assertIn("original audio kept", app.keep_audio_hint_var.get())
        self.assertTrue(app._read_settings().keep_audio)

        app.keep_audio_var.set(False)
        app._on_keep_audio_toggled()
        self.assertFalse(app._read_settings().keep_audio)
        self.assertIn("Off", app.keep_audio_hint_var.get())
        self.assertIn("silent", app.status_var.get())
        app.keep_audio_var.set(True)
        app._on_keep_audio_toggled()
        self.assertTrue(app._read_settings().keep_audio)

        app.crf_var.set("18")
        app._on_crf_changed()
        self.assertEqual(app._read_settings().crf, 18)
        self.assertIn("CRF 18", app.status_var.get())
        app.crf_var.set("28")
        self.assertEqual(app._read_settings().crf, 28)

        # --- synthetic queue messages: two-stage progress split -----------
        app._exporting = True
        app._export_format = "MP4"
        app._export_two_stage = True
        app._export_total = 10
        app._msg_queue.put(("progress", 5, 10, "正在渲染帧"))
        app._poll_export_queue()
        self.assertAlmostEqual(app.progress_value.get(), 45.0)  # 90 % * 5/10
        self.assertEqual(app.percent_var.get(), "45%")
        self.assertIn("Rendering frames", app.progress_text.get())
        self.assertEqual(app.counter_var.get(), "Frame 5 / 10")
        self.assertIn("Rendering frames", app.status_var.get())
        if app._poll_job is not None:
            self.root.after_cancel(app._poll_job)
            app._poll_job = None
        app._msg_queue.put(("progress", 10, 10, "正在合成音频（mux）"))
        app._poll_export_queue()
        self.assertAlmostEqual(app.progress_value.get(), ui.MP4_MUX_BAR_PERCENT)
        self.assertEqual(app.progress_text.get(), "Muxing audio (mux)")
        self.assertEqual(app.counter_var.get(), "Frame 10 / 10")
        self.assertIn("mux", app.status_var.get())
        if app._poll_job is not None:
            self.root.after_cancel(app._poll_job)
            app._poll_job = None
        app._exporting = False
        app._export_format = ""
        app._export_two_stage = False

        # --- real export through the worker keeps the audio track ---------
        target = self.out / "ui_mp4_audio.mp4"
        app.export_path_var.set(str(target))
        _pump(self.root, 0.05)
        app.start_export()
        self.root.update()
        self.assertTrue(app._exporting)
        self.assertEqual(str(app.keep_audio_check.cget("state")), "disabled")
        self.assertEqual(str(app.crf_combo.cget("state")), "disabled")
        self.assertTrue(_wait_export(self.root, app, timeout=45), "MP4 导出超时")
        self.assertTrue(target.is_file())
        self.assertAlmostEqual(app.progress_value.get(), 100.0)
        self.assertEqual(app.percent_var.get(), "100%")
        self.assertEqual(app.counter_var.get(), f"Frame {self.audio_video_frames} / {self.audio_video_frames}")
        self.assertIn("Saved to", app.status_var.get())
        self.assertEqual(str(app.keep_audio_check.cget("state")), "normal")
        self.assertEqual(str(app.crf_combo.cget("state")), "readonly")
        self.assertEqual(self.messages[-1][0], "info")
        self.assertIn("Conversion complete", self.messages[-1][1][0])
        self.assertIn("audio", self.messages[-1][1][1])

        streams = c.probe_streams(target)
        self.assertTrue(streams.has_video)
        self.assertTrue(streams.has_audio)
        self.assertEqual(streams.video_codec, "h264")
        self.assertEqual(streams.audio_codec, "aac")
        self.assertEqual(streams.pix_fmt, "yuv420p")
        self.assertAlmostEqual(streams.video_fps, 12.0, delta=0.05)
        self.assertAlmostEqual(streams.video_duration, 2.0, delta=0.1)
        self.assertAlmostEqual(streams.audio_duration, streams.video_duration, delta=c.MP4_AV_TOLERANCE)

    def test_python_script_options_and_size_estimate(self) -> None:
        app = self.app
        source = self.video or self.image
        self.assertTrue(app.load_file(source))
        _pump(self.root, 0.25)
        app.format_var.set("Python Script")
        app._on_format_changed()
        _pump(self.root, 0.15)

        # Defaults: colour on, loop off, window playback on, estimate shown.
        self.assertTrue(app.python_color_var.get())
        self.assertFalse(app.python_loop_var.get())
        self.assertTrue(app.python_window_var.get())
        self.assertEqual(str(app.python_window_check.cget("state")), "normal")
        hint_small = app.python_size_var.get()
        self.assertIn("Estimated file size: about", hint_small)
        settings = app._read_settings()
        self.assertTrue(settings.python_color)
        self.assertFalse(settings.python_loop)
        self.assertTrue(settings.python_window)
        self.assertTrue(app.export_path_var.get().endswith("_ascii.py"))

        # Toggling the checkboxes updates the settings and the status bar.
        app.python_color_var.set(False)
        app._on_python_color_toggled()
        self.assertFalse(app._read_settings().python_color)
        self.assertIn("plain characters", app.status_var.get())
        app.python_color_var.set(True)
        app._on_python_color_toggled()
        self.assertTrue(app._read_settings().python_color)
        self.assertIn("24-bit color", app.status_var.get())

        app.python_loop_var.set(True)
        app._on_python_loop_toggled()
        self.assertTrue(app._read_settings().python_loop)
        self.assertIn("loops", app.status_var.get())
        app.python_loop_var.set(False)
        app._on_python_loop_toggled()
        self.assertFalse(app._read_settings().python_loop)

        # Window playback can be switched off; terminal mode is then the default.
        app.python_window_var.set(False)
        app._on_python_window_toggled()
        self.assertFalse(app._read_settings().python_window)
        self.assertIn("terminal", app.status_var.get())
        app.python_window_var.set(True)
        app._on_python_window_toggled()
        self.assertTrue(app._read_settings().python_window)
        self.assertIn("Tk window", app.status_var.get())

        # The estimate follows the preview settings: a wider grid -> bigger file.
        app.width_var.set(40.0)
        app._on_width("40")
        _pump(self.root, 0.35)
        hint_40 = app.python_size_var.get()
        app.width_var.set(120.0)
        app._on_width("120")
        _pump(self.root, 0.4)
        hint_120 = app.python_size_var.get()

        def _kb(text: str) -> float:
            match = re.search(r"about\s*([0-9.]+)\s*(B|KB|MB)", text)
            self.assertIsNotNone(match, text)
            value = float(match.group(1))
            unit = match.group(2)
            return value * {"B": 1.0, "KB": 1024.0, "MB": 1024.0 * 1024.0}[unit]

        self.assertGreater(_kb(hint_120), _kb(hint_40))
        self.assertGreater(_kb(hint_40), 0.0)

        # During export the Python option widgets are disabled, then restored.
        app.width_var.set(40.0)
        app._on_width("40")
        _pump(self.root, 0.3)
        target = self.out / "ui_python_options.py"
        app.export_path_var.set(str(target))
        _pump(self.root, 0.05)
        app.start_export()
        self.root.update()
        self.assertTrue(app._exporting)
        self.assertEqual(str(app.python_color_check.cget("state")), "disabled")
        self.assertEqual(str(app.python_loop_check.cget("state")), "disabled")
        self.assertEqual(str(app.python_window_check.cget("state")), "disabled")
        self.assertTrue(_wait_export(self.root, app, timeout=45))
        self.assertEqual(str(app.python_color_check.cget("state")), "normal")
        self.assertEqual(str(app.python_loop_check.cget("state")), "normal")
        self.assertEqual(str(app.python_window_check.cget("state")), "normal")
        script = target.read_text(encoding="utf-8")
        self.assertIn("COLOR = True", script)
        self.assertIn("LOOP = False", script)
        self.assertIn("WINDOW = True", script)
        self.assertIn("def _play_window(", script)

    def test_monochrome_mode_toggle_preview_and_export(self) -> None:
        app = self.app
        source = self.video or self.image
        self.assertTrue(app.load_file(source))
        _pump(self.root, 0.25)
        app.format_var.set("Python Script")
        app._on_format_changed()
        _pump(self.root, 0.15)

        # Colour is the default: both radios exist, colour is selected.
        self.assertTrue(bool(app.color_radio.winfo_ismapped()))
        self.assertTrue(bool(app.mono_radio.winfo_ismapped()))
        self.assertEqual(app.color_mode_var.get(), "color")
        self.assertFalse(app._read_settings().monochrome)
        self.assertTrue(app._read_settings().python_color)
        self.assertEqual(str(app.python_color_check.cget("state")), "normal")
        self.assertIn("Color", app.preview_meta_var.get())

        # Switch to black-and-white: glyphs are white, the colour switch is moot.
        app.color_mode_var.set("mono")
        app._on_color_mode_changed()
        _pump(self.root, 0.4)
        settings = app._read_settings()
        self.assertTrue(settings.monochrome)
        self.assertFalse(settings.python_color)
        self.assertEqual(str(app.python_color_check.cget("state")), "disabled")
        self.assertIn("Mono", app.preview_meta_var.get())
        self.assertIn("monochrome", app.status_var.get())
        frame = app._current_frame
        self.assertIsNotNone(frame)
        ink = frame.chars != " "
        self.assertTrue(ink.any())
        self.assertEqual(set(frame.colors[ink].ravel().tolist()), {255})

        # A PNG export in monochrome mode is pure greyscale.
        app.format_var.set("PNG")
        app._on_format_changed()
        target = self.out / "ui_mono.png"
        app.export_path_var.set(str(target))
        _pump(self.root, 0.05)
        app.start_export()
        self.root.update()
        self.assertTrue(_wait_export(self.root, app, timeout=30))
        self.assertTrue(target.is_file())
        with Image.open(target) as image:
            red, green, blue = image.convert("RGB").split()
            self.assertEqual(red.tobytes(), green.tobytes())
            self.assertEqual(green.tobytes(), blue.tobytes())

        # Back to colour: the Python colour switch is usable again.
        app.color_mode_var.set("color")
        app._on_color_mode_changed()
        _pump(self.root, 0.4)
        app.format_var.set("Python Script")
        app._on_format_changed()
        _pump(self.root, 0.15)
        self.assertFalse(app._read_settings().monochrome)
        self.assertTrue(app._read_settings().python_color)
        self.assertEqual(str(app.python_color_check.cget("state")), "normal")
        self.assertIn("Color", app.preview_meta_var.get())

    def test_background_removal_toggle_for_textured_border(self) -> None:
        app = self.app

        def current():
            return app._current_frame

        # Startup: the option is disabled with an explanatory hint.
        self.assertEqual(str(app.remove_bg_check.cget("state")), "disabled")
        self.assertFalse(app.remove_bg_var.get())
        self.assertIn("Load an input file to detect", app.background_hint_var.get())
        self.assertTrue(app.background_hint.winfo_ismapped())

        # A gradient image has no uniform border -> no background offered.
        self.assertTrue(app.load_file(self.image))
        self.assertTrue(
            _wait_until(
                self.root,
                lambda: current() is not None
                and app._preview_data is not None
                and app._preview_data.info.path.endswith("gradient.png")
                and current().background_info is None,
                timeout=15,
            )
        )
        _pump(self.root, 0.25)
        self.assertEqual(str(app.remove_bg_check.cget("state")), "disabled")
        self.assertFalse(app.remove_bg_var.get())
        self.assertIn("No uniform background around the edges", app.background_hint_var.get())

        # Textured (softly drifting) border: detected, ticked, removed by default.
        gif = self.dir / "textured_border.gif"
        _write_textured_gif(gif)
        self.assertTrue(app.load_file(gif))
        self.assertTrue(
            _wait_until(
                self.root,
                lambda: current() is not None
                and current().background_info is not None
                and current().background is not None,
                timeout=20,
            )
        )
        _pump(self.root, 0.3)
        frame = current()
        info = frame.background_info
        self.assertIsNotNone(info)
        self.assertTrue(info.textured)
        self.assertEqual(info.kind_text, "渐变/纹理背景")
        self.assertEqual(str(app.remove_bg_check.cget("state")), "normal")
        self.assertTrue(app.remove_bg_var.get())
        hint = app.background_hint_var.get()
        self.assertIn("Detected gradient/textured background rgb(", hint)
        self.assertIn("replaced with black spaces", hint)
        self.assertTrue(app._read_settings().remove_background)
        rows, cols = frame.rows, frame.cols
        subject = (int(rows * 0.65), int(cols * 0.35))
        inner = (int(rows * 0.42), int(cols * 0.5))
        shadow = (int(rows * 0.88), int(cols * 0.2))
        for cell in ((0, 0), (0, cols - 1), (rows - 1, cols - 1)):
            self.assertEqual(frame.chars[cell], " ")
            np.testing.assert_array_equal(frame.colors[cell], (0, 0, 0))
            self.assertTrue(frame.background[cell])
        self.assertFalse(frame.background[subject])
        self.assertNotEqual(frame.chars[subject], " ")
        np.testing.assert_array_equal(frame.colors[subject], (230, 160, 60))
        # same background colour inside the subject and the dark shadow survive
        self.assertFalse(frame.background[inner])
        self.assertNotEqual(frame.chars[inner], " ")
        self.assertFalse(frame.background[shadow])
        self.assertNotEqual(frame.chars[shadow], " ")
        text = app.preview_text.get("1.0", "end-1c")
        self.assertEqual(text, frame.to_text())
        self.assertEqual(text.split("\n")[0].strip(), "")
        removed_cells = int(frame.background.sum())
        self.assertGreater(removed_cells, rows * cols // 2)

        # Untick: the background comes back as glyphs, the hint and status say so.
        app.remove_bg_var.set(False)
        app._on_remove_bg_toggled()
        self.assertTrue(
            _wait_until(self.root, lambda: current() is not None and current().background is None, timeout=10)
        )
        _pump(self.root, 0.2)
        frame = current()
        self.assertIsNone(frame.background)
        self.assertIsNotNone(frame.background_info)
        self.assertTrue(frame.background_info.textured)
        self.assertEqual(str(app.remove_bg_check.cget("state")), "normal")
        self.assertFalse(app.remove_bg_var.get())
        self.assertIn("currently kept", app.background_hint_var.get())
        self.assertFalse(app._read_settings().remove_background)
        self.assertIn("Background removal off", app.status_var.get())
        self.assertNotEqual(frame.chars[0, 0], " ")
        self.assertNotEqual(int(frame.colors[0, 0].max()), 0)
        text = app.preview_text.get("1.0", "end-1c")
        self.assertEqual(text, frame.to_text())
        self.assertNotEqual(text.split("\n")[0].strip(), "")

        # Tick again: removal returns.
        app.remove_bg_var.set(True)
        app._on_remove_bg_toggled()
        self.assertTrue(
            _wait_until(self.root, lambda: current() is not None and current().background is not None, timeout=10)
        )
        _pump(self.root, 0.2)
        self.assertTrue(app._read_settings().remove_background)
        self.assertIn("replaced with black spaces", app.background_hint_var.get())
        self.assertIn("Background removal on", app.status_var.get())
        self.assertEqual(int(current().background.sum()), removed_cells)

        # Export honours the switch: PNG corner is pure black when removed ...
        hd = c.HD_STYLE
        app.format_var.set("PNG")
        app._on_format_changed()
        _pump(self.root, 0.15)
        on_png = self.out / "ui_bg_on.png"
        app.export_path_var.set(str(on_png))
        _pump(self.root, 0.05)
        app.start_export()
        self.root.update()
        self.assertTrue(_wait_export(self.root, app, timeout=30))
        self.assertTrue(on_png.is_file())
        with Image.open(on_png) as exported:
            on_pixels = np.asarray(exported.convert("RGB"))
        self.assertEqual(int(on_pixels[: hd.cell_height, : hd.cell_width].max()), 0)

        # ... and has ink when the background is kept.
        app.remove_bg_var.set(False)
        app._on_remove_bg_toggled()
        self.assertTrue(
            _wait_until(self.root, lambda: current() is not None and current().background is None, timeout=10)
        )
        _pump(self.root, 0.2)
        off_png = self.out / "ui_bg_off.png"
        app.export_path_var.set(str(off_png))
        _pump(self.root, 0.05)
        app.start_export()
        self.root.update()
        self.assertTrue(_wait_export(self.root, app, timeout=30))
        self.assertTrue(off_png.is_file())
        with Image.open(off_png) as exported:
            off_pixels = np.asarray(exported.convert("RGB"))
        self.assertGreater(int(off_pixels[: hd.cell_height, : hd.cell_width].max()), 0)

        # The "off" preference persists across files; a gradient image still
        # disables the option and a textured file keeps the hint in sync.
        self.assertTrue(app.load_file(self.image))
        self.assertTrue(
            _wait_until(
                self.root,
                lambda: app._preview_data is not None
                and app._preview_data.info.path.endswith("gradient.png")
                and current() is not None
                and current().background_info is None,
                timeout=15,
            )
        )
        _pump(self.root, 0.25)
        self.assertEqual(str(app.remove_bg_check.cget("state")), "disabled")
        self.assertIn("No uniform background around the edges", app.background_hint_var.get())

        self.assertTrue(app.load_file(gif))
        self.assertTrue(
            _wait_until(
                self.root,
                lambda: current() is not None
                and current().background_info is not None
                and "currently kept" in app.background_hint_var.get(),
                timeout=20,
            )
        )
        _pump(self.root, 0.2)
        self.assertEqual(str(app.remove_bg_check.cget("state")), "normal")
        self.assertFalse(app.remove_bg_var.get())
        self.assertIsNone(current().background)
        self.assertFalse(app._read_settings().remove_background)

        # Back to the placeholder: the option is disabled again.
        app._show_placeholder()
        _pump(self.root, 0.1)
        self.assertEqual(str(app.remove_bg_check.cget("state")), "disabled")
        self.assertFalse(app.remove_bg_var.get())
        self.assertIn("Load an input file to detect", app.background_hint_var.get())

    def test_animated_gif_timeline_scrub_trim_and_export(self) -> None:
        app = self.app
        self.assertTrue(app.load_file(self.anim_gif))
        _pump(self.root, 0.3)

        # An animated GIF with >1 frame is treated as animation and gets a timeline.
        self.assertEqual(app._preview_data.info.kind, "video")
        self.assertIn("Pillow animation", app.file_info_var.get())
        self.assertIn("10.00 fps", app.file_info_var.get())
        self.assertTrue(app._timeline_active)
        self.assertTrue(bool(app.timeline_card.winfo_ismapped()))
        self.assertEqual(app._selected_range(), (0, self.anim_frames - 1))
        self.assertEqual(app.counter_var.get(), f"Frame 1 / {self.anim_frames}")
        self.assertIn(f"frame 1 / {self.anim_frames}", app.preview_meta_var.get())
        self.assertIn(f"Frame 1 / {self.anim_frames}", app.timeline_info_var.get())
        self.assertTrue(app.timeline_canvas.find_withtag("dyn_play"))
        self.assertTrue(app.timeline_canvas.find_withtag("dyn_range"))
        self.assertTrue(app.timeline_canvas.find_withtag("thumb"))
        # ASCII-rendered filmstrip thumbnails arrive from the background worker.
        self.assertTrue(
            _wait_until(
                self.root,
                lambda: len(app._thumbs) == len(app._timeline_geometry()["frames"])
                and all(thumb is not None for thumb in app._thumbs),
            ),
            "胶片条缩略图未生成",
        )
        self.assertEqual(app._thumbs[0].width(), int(round(app._timeline_geometry()["tile_w"])))

        # Scrub: the preview shows the chosen frame and the meta/counter follow.
        app._set_playhead(3)
        self.assertTrue(
            _wait_until(self.root, lambda: f"frame 4 / {self.anim_frames}" in app.preview_meta_var.get()),
            "逐帧预览未刷新",
        )
        self.assertEqual(app.counter_var.get(), f"Frame 4 / {self.anim_frames}")
        settings = app._read_settings()
        expected = app._preview_data.make_frame(settings, 3)
        self.assertEqual(app._current_frame.to_text(), expected.to_text())
        self.assertEqual(app.preview_text.get("1.0", "end-1c"), expected.to_text())
        self.assertIn("Frame 4 /", app.timeline_info_var.get())

        # Keyboard: ←/→ step one frame, Shift steps ten, Home/End jump.
        original_focus_get = self.root.focus_get
        self.root.focus_get = lambda: None
        try:
            self.assertEqual(app._on_timeline_key(types.SimpleNamespace(state=0), "next"), "break")
            self.assertEqual(app._playhead, 4)
            self.assertEqual(app._on_timeline_key(types.SimpleNamespace(state=0), "prev"), "break")
            self.assertEqual(app._playhead, 3)
            self.assertEqual(app._on_timeline_key(types.SimpleNamespace(state=1), "next"), "break")
            self.assertEqual(app._playhead, self.anim_frames - 1)
            self.assertEqual(app._on_timeline_key(types.SimpleNamespace(state=0), "home"), "break")
            self.assertEqual(app._playhead, 0)
        finally:
            self.root.focus_get = original_focus_get
        _pump(self.root, 0.35)

        # In / out points trim the export range.
        app._set_playhead(2)
        app.set_in_at_playhead()
        self.assertEqual(app._selected_range(), (2, self.anim_frames - 1))
        self.assertIn("Selected frames 3–8", app.status_var.get())
        app._set_playhead(5)
        app.set_out_at_playhead()
        self.assertEqual(app._selected_range(), (2, 5))
        self.assertEqual(app._selected_count(), 4)
        self.assertIn("Selected frames 3–6 · 4 frames · 0.40 s", app.timeline_range_var.get())
        self.assertIn("Selected frames 3–6 (4 frames", app.status_var.get())
        settings = app._read_settings()
        self.assertEqual((settings.trim_start, settings.trim_end), (2, 5))
        self.assertTrue(
            _wait_until(self.root, lambda: f"frame 6 / {self.anim_frames}" in app.preview_meta_var.get()),
            "逐帧预览未刷新",
        )
        _pump(self.root, 0.25)

        # Export GIF: only the 4 selected frames, with the trim note.
        app.format_var.set("GIF")
        app._on_format_changed()
        gif_target = self.out / "ui_trimmed.gif"
        app.export_path_var.set(str(gif_target))
        _pump(self.root, 0.05)
        app.start_export()
        self.root.update()
        self.assertTrue(_wait_export(self.root, app, timeout=40), "裁剪 GIF 导出超时")
        self.assertTrue(gif_target.is_file())
        self.assertEqual(self.messages[-1][0], "info")
        self.assertIn("Trimmed", self.messages[-1][1][1])
        with Image.open(gif_target) as image:
            self.assertEqual(image.n_frames, 4)

        # "仅当前帧" + PNG: the bitmap is exactly the selected frame.
        app.use_only_current_frame()
        self.assertEqual(app._selected_range(), (5, 5))
        self.assertEqual(app._selected_count(), 1)
        self.assertIn("Frame 6 only", app.timeline_range_var.get())
        self.assertIn("Single frame selected", app.status_var.get())
        app.format_var.set("PNG")
        app._on_format_changed()
        png_target = self.out / "ui_frame6.png"
        app.export_path_var.set(str(png_target))
        _pump(self.root, 0.05)
        app.start_export()
        self.root.update()
        self.assertTrue(_wait_export(self.root, app, timeout=30), "单帧 PNG 导出超时")
        settings = app._read_settings()
        self.assertEqual((settings.trim_start, settings.trim_end), (5, 5))
        expected = app._preview_data.make_frame(settings, 5)
        expected_img = c.render_ascii_frame(expected, settings.charset, style=c.HD_STYLE)
        with Image.open(png_target) as image:
            self.assertEqual(image.size, expected_img.size)
            self.assertEqual(image.convert("RGB").tobytes(), expected_img.convert("RGB").tobytes())

        # Reset restores the whole clip.
        app.reset_range()
        self.assertEqual(app._selected_range(), (0, self.anim_frames - 1))
        self.assertIn("Selected frames 1–8", app.status_var.get())
        self.assertEqual(app._read_settings().trim_end, self.anim_frames - 1)
        _pump(self.root, 0.25)

        # A static image replaces the timeline with the plain single-frame UI.
        self.assertTrue(app.load_file(self.image))
        _pump(self.root, 0.3)
        self.assertFalse(app._timeline_active)
        self.assertFalse(bool(app.timeline_card.winfo_ismapped()))
        self.assertEqual(app.counter_var.get(), "Frame 1 / 1")

    def test_timeline_playback_loops_selected_range(self) -> None:
        app = self.app
        self.assertTrue(app.load_file(self.anim_gif))
        _pump(self.root, 0.3)
        app._set_range(2, 5)
        app._set_playhead(2)
        _pump(self.root, 0.2)

        app.toggle_play()
        self.assertTrue(app._playing)
        self.assertEqual(app.play_btn.cget("text"), "⏸ Pause")
        self.assertIn("Previewing the selection: frames 3–6", app.status_var.get())
        seen: set[int] = set()
        end = time.time() + 0.9
        while time.time() < end:
            self.root.update()
            seen.add(app._playhead)
            time.sleep(0.01)
        self.assertTrue(seen.issubset(set(range(2, 6))), f"播放超出所选范围：{sorted(seen)}")
        self.assertGreaterEqual(len(seen), 2, f"播放没有推进：{sorted(seen)}")
        self.assertEqual(app._preview_mode, "image")
        self.assertIsNotNone(app._preview_photo)
        self.assertIn(f"frame {app._playhead + 1} / {self.anim_frames}", app.preview_meta_var.get())

        # Space / toggle_play stops playback and restores the button.
        app.toggle_play()
        self.assertFalse(app._playing)
        self.assertEqual(app.play_btn.cget("text"), "▶ Play selection")
        self.assertIn("Preview playback paused", app.status_var.get())
        # A later idle settings change returns to the selectable text preview.
        self.assertEqual(app._preview_mode, "image")
        app._refresh_preview_now()
        self.assertEqual(app._preview_mode, "text")
        self.assertIn("frame ", app.preview_meta_var.get())

    def test_preview_zoom_is_display_only(self) -> None:
        app = self.app
        self.assertTrue(app.load_file(self.image))
        _pump(self.root, 0.3)
        self.assertEqual(app.zoom_var.get(), ui.ZOOM_FIT)
        frame = app._current_frame
        cols, rows = frame.cols, frame.rows
        base_text = app.preview_text.get("1.0", "end-1c")
        self.assertEqual(len(base_text), cols * rows + (rows - 1))
        width_setting = app._read_settings().width
        width_var = app.width_var.get()

        # "适应窗口" scales the text font down to fit the stage.
        fit = app._zoom_factor(cols, rows)
        self.assertGreaterEqual(fit, 0.12)
        self.assertLessEqual(fit, 1.6)
        self.assertEqual(_font_px(app), abs(app._font(max(4.0, ui.PREVIEW_BASE_FONT_PX * fit), mono=True)[1]))

        # 50 %: font halves, content and column width stay untouched.
        app.zoom_var.set("50%")
        app._on_zoom_changed()
        _pump(self.root, 0.1)
        self.assertAlmostEqual(app._zoom_factor(cols, rows), 0.5)
        self.assertEqual(_font_px(app), abs(app._font(8.0, mono=True)[1]))
        self.assertLess(_font_px(app), abs(app._font(ui.PREVIEW_BASE_FONT_PX, mono=True)[1]))
        self.assertEqual(app.preview_text.get("1.0", "end-1c"), base_text)
        self.assertEqual(app._read_settings().width, width_setting)
        self.assertEqual(app.width_var.get(), width_var)
        self.assertEqual(app._current_frame.cols, cols)
        self.assertIn("display only", app.status_var.get())
        self.assertIn("50%", app.status_var.get())
        self.assertIn(f"{width_setting} columns", app.status_var.get())

        # −/+ buttons walk the presets; the wheel behaves like +.
        app.zoom_out()
        self.assertEqual(app.zoom_var.get(), "33%")
        app.zoom_in()
        self.assertEqual(app.zoom_var.get(), "50%")
        app.zoom_in()
        self.assertEqual(app.zoom_var.get(), "67%")
        self.assertEqual(app._on_zoom_wheel(types.SimpleNamespace(delta=120)), "break")
        self.assertEqual(app.zoom_var.get(), "75%")
        self.assertEqual(app._on_zoom_wheel(types.SimpleNamespace(delta=-120)), "break")
        self.assertEqual(app.zoom_var.get(), "67%")
        app.zoom_var.set(ui.ZOOM_FIT)
        app._on_zoom_changed()
        self.assertAlmostEqual(app._zoom_factor(cols, rows), fit)

        # Bitmap preview (scrub/play) follows the zoom too.
        app._enter_image_preview()
        _pump(self.root, 0.1)
        self.assertEqual(app._preview_mode, "image")
        charset = app._read_settings().charset
        base_img = c.render_ascii_frame(frame, charset, style=c.GIF_STYLE)
        stage_w = max(64, app.preview_stage.winfo_width() - app._px(8))
        stage_h = max(64, app.preview_stage.winfo_height() - app._px(8))
        fit_img = min(stage_w / float(base_img.width), stage_h / float(base_img.height), 1.0)
        for label, factor in (("100%", 1.0), ("25%", 0.25)):
            app.zoom_var.set(label)
            app._on_zoom_changed()
            _pump(self.root, 0.05)
            scale = min(fit_img, factor)
            expected_w = base_img.width if scale >= 0.999 else int(round(base_img.width * scale))
            self.assertIsNotNone(app._preview_photo)
            self.assertEqual(app._preview_photo.width(), expected_w, label)
        if fit_img > 0.3:
            app.zoom_var.set("100%")
            app._on_zoom_changed()
            _pump(self.root, 0.05)
            wide = app._preview_photo.width()
            app.zoom_var.set("25%")
            app._on_zoom_changed()
            _pump(self.root, 0.05)
            self.assertLess(app._preview_photo.width(), wide)

        # The zoom preference persists across files and stays display-only.
        app.zoom_var.set("50%")
        app._on_zoom_changed()
        self.assertTrue(app.load_file(self.anim_gif))
        _pump(self.root, 0.3)
        self.assertEqual(app.zoom_var.get(), "50%")
        self.assertEqual(_font_px(app), abs(app._font(8.0, mono=True)[1]))
        self.assertEqual(app._read_settings().width, width_setting)
        self.assertEqual(app.preview_text.get("1.0", "end-1c").count("\n"), app._current_frame.rows - 1)
        self.assertIn(f"frame 1 / {self.anim_frames}", app.preview_meta_var.get())

    def test_truncated_video_requires_confirmation(self) -> None:
        app = self.app
        source = self.video or self.image
        self.assertTrue(app.load_file(source))
        _pump(self.root, 0.25)
        app.format_var.set("PNG")
        app._on_format_changed()
        target = self.out / "truncated_prompt.png"
        app.export_path_var.set(str(target))
        _pump(self.root, 0.05)

        # Simulate the preview metadata of a clip longer than DEFAULT_MAX_FRAMES.
        app._preview_data.truncated = True
        app._preview_data.info.frame_count = 5000
        app._preview_data.total_frames = c.DEFAULT_MAX_FRAMES

        type(self).ask_result = False
        app.start_export()
        _pump(self.root, 0.1)
        self.assertFalse(app._exporting)
        self.assertIn("long video not confirmed", app.status_var.get())
        self.assertFalse(target.exists())
        self.assertEqual(self.messages[-1][0], "ask")
        self.assertIn("Long video", self.messages[-1][1][0])

        type(self).ask_result = True
        app.start_export()
        self.root.update()
        self.assertTrue(_wait_export(self.root, app, timeout=20))
        self.assertTrue(target.is_file())
        self.assertIn("Saved to", app.status_var.get())

    def test_cancel_background_export(self) -> None:
        if not self.video:
            self.skipTest("需要 FFmpeg 生成测试视频")
        app = self.app
        self.assertTrue(app.load_file(self.video))
        _pump(self.root, 0.25)
        app.width_var.set(160.0)
        app._on_width("160")
        _pump(self.root, 0.35)
        app.format_var.set("GIF")
        app._on_format_changed()
        target = self.out / "cancelled.gif"
        app.export_path_var.set(str(target))
        _pump(self.root, 0.05)

        app.start_export()
        self.root.update()
        app.cancel_export()
        self.assertEqual(str(app.cancel_btn.cget("state")), "disabled")
        self.assertTrue(_wait_export(self.root, app, timeout=30), "取消后导出线程未结束")

        self.assertFalse(target.exists(), "取消后不应留下输出文件")
        self.assertIn("Conversion cancelled", app.status_var.get())
        self.assertEqual(app.progress_text.get(), "Cancelled")
        self.assertEqual(str(app.convert_btn.cget("state")), "normal")
        self.assertEqual(str(app.cancel_btn.cget("state")), "disabled")
        self.assertNotIn("info", [m[0] for m in self.messages[-1:]])

    # ------------------------------------------------------------------
    # Input size limit + playback responsiveness
    # ------------------------------------------------------------------

    def _run_mainloop(self, seconds: float) -> None:
        """Run the real Tk event loop for a while (timers fire as in the app)."""
        self.root.after(int(seconds * 1000), self.root.quit)
        self.root.mainloop()

    def test_oversize_file_is_refused(self) -> None:
        app = self.app
        big = self.dir / "oversize.bin"
        with open(big, "wb") as handle:
            handle.truncate(6 * 1024 * 1024)  # sparse file: no disk space used
        previous = os.environ.get("ASCII_ANIMATION_MAX_INPUT_MB")
        try:
            self.assertFalse(app.load_file(big))
            self.assertIn("File too large", app.status_var.get())
            self.assertIn("oversize.bin", app.status_var.get())
            self.assertIn("5 MB", app.status_var.get())
            self.assertEqual(self.messages[-1][0], "error")
            self.assertIn("File too large", self.messages[-1][1][1])
            self.assertIsNone(app._current_frame)
            self.assertIsNone(app._preview_data)
            self.assertFalse(app._timeline_active)

            # The limit can be lowered/raised with an environment variable.
            os.environ["ASCII_ANIMATION_MAX_INPUT_MB"] = "0.00001"  # ~10 bytes
            self.assertFalse(app.load_file(self.image))
            self.assertIn("File too large", app.status_var.get())
            os.environ.pop("ASCII_ANIMATION_MAX_INPUT_MB", None)

            # With the default limit the normal image loads again.
            self.assertTrue(app.load_file(self.image))
            _pump(self.root, 0.2)
            self.assertIsNotNone(app._current_frame)
        finally:
            if previous is None:
                os.environ.pop("ASCII_ANIMATION_MAX_INPUT_MB", None)
            else:
                os.environ["ASCII_ANIMATION_MAX_INPUT_MB"] = previous
            big.unlink(missing_ok=True)

    def test_playback_stays_responsive_on_large_files(self) -> None:
        """Playing the selection must keep the Tk event loop responsive.

        The samples in ../test are large real-world files (multi-megabyte
        portrait MP4, 4K WebM, a 10 MB animated GIF).  While playback renders
        off the UI thread, a 10 ms heartbeat timer measures how long the main
        thread is blocked; every frame used to block it for 70-180 ms.
        """
        app = self.app
        candidates = [
            ROOT.parent / "test" / "videoplayback.mp4",
            ROOT.parent / "test" / "videoplayback.webm",
            ROOT.parent / "test" / "ninjafrog_ascii.gif",
        ]
        candidates = [path for path in candidates if path.is_file()]
        if not candidates:
            self.skipTest("large sample files are not present in ../test")
        # The samples are deliberately large (up to ~24 MB), so lift the
        # default 5 MB upload limit for the duration of this test.
        previous_limit = os.environ.get("ASCII_ANIMATION_MAX_INPUT_MB")
        os.environ["ASCII_ANIMATION_MAX_INPUT_MB"] = "100"

        def _restore_limit() -> None:
            if previous_limit is None:
                os.environ.pop("ASCII_ANIMATION_MAX_INPUT_MB", None)
            else:
                os.environ["ASCII_ANIMATION_MAX_INPUT_MB"] = previous_limit

        self.addCleanup(_restore_limit)
        for path in candidates:
            with self.subTest(name=path.name):
                started = time.perf_counter()
                self.assertTrue(app.load_file(path))
                load_seconds = time.perf_counter() - started
                # Large GIFs used to take ~20 s to open (Pillow decoded every
                # frame just to read its delay); they must open quickly now.
                self.assertLess(load_seconds, 5.0, f"loading {path.name} took {load_seconds:.1f}s")
                self._run_mainloop(0.4)
                if app._playing:
                    app._stop_playback()
                gaps: list[float] = []
                shown: list[int] = []
                orig_apply = app._apply_rendered_frame
                orig_rgb = app._apply_frame_rgb

                def rendered(frame, image, index, *, playback=False, _orig=orig_apply):
                    shown.append(index)
                    return _orig(frame, image, index, playback=playback)

                def applied(rgb, index, _orig=orig_rgb):
                    shown.append(index)
                    return _orig(rgb, index)

                app._apply_rendered_frame = rendered
                app._apply_frame_rgb = applied
                last = [time.perf_counter()]

                def beat():
                    now = time.perf_counter()
                    gaps.append(now - last[0])
                    last[0] = now
                    if app._playing:
                        self.root.after(10, beat)

                try:
                    app._start_playback()
                    self.assertTrue(app._playing)
                    last[0] = time.perf_counter()
                    self.root.after(10, beat)
                    self.root.after(1500, lambda: (app._stop_playback(), self.root.quit()))
                    self.root.mainloop()
                finally:
                    app._apply_rendered_frame = orig_apply
                    app._apply_frame_rgb = orig_rgb
                self.assertFalse(app._playing)
                self.assertEqual(app._preview_mode, "image")
                self.assertIsNotNone(app._preview_photo)
                total_frames = app._preview_data.total_frames
                self.assertGreaterEqual(len(shown), 2, f"{path.name}: playback did not advance")
                self.assertTrue(all(0 <= index < total_frames for index in shown), f"{path.name}: {shown[:8]}")
                self.assertGreaterEqual(len(gaps), 10, f"{path.name}: heartbeat timer did not run")
                max_gap = max(gaps)
                self.assertLess(
                    max_gap, 0.15, f"{path.name}: UI blocked for {max_gap * 1000:.0f} ms during playback"
                )
                self._run_mainloop(0.2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
