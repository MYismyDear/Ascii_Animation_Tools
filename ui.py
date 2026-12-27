"""Tkinter desktop UI for ascii-animation-tools (fullscreen, localised, load + preview + timeline)."""

from __future__ import annotations

import math
import os
import queue
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Optional

from PIL import Image, ImageTk

from converter import (
    BRIGHTNESS_MAX,
    BRIGHTNESS_MIN,
    CONTRAST_MAX,
    CONTRAST_MIN,
    DEFAULT_CHARSET,
    DEFAULT_JPEG_QUALITY,
    DEFAULT_MAX_FRAMES,
    DEFAULT_MP4_CRF,
    DEFAULT_WIDTH,
    GIF_STYLE,
    IMAGE_EXTENSIONS,
    MP4_CRF_CHOICES,
    WIDTH_MAX,
    WIDTH_MIN,
    VIDEO_EXTENSIONS,
    ASCIIFrame,
    AsciiAnimationError,
    ConversionCancelled,
    ConversionSettings,
    PreviewData,
    compute_grid,
    erase_color_mask,
    fit_array_to_grid,
    frame_color_runs,
    human_size,
    load_preview,
    max_input_file_label,
    media_kind,
    prepare_source,
    render_ascii_frame,
    settings_to_ascii,
)
from exporters import (
    EXPORT_FORMATS,
    FORMAT_EXTENSIONS,
    ExportResult,
    ensure_output_path,
    export_media,
)
from exporters.python_script import estimate_script_size

import i18n
from i18n import localize_runtime, t


# ---------------------------------------------------------------------------
# Palette & layout constants (pixels at 96 DPI, scaled by DPI factor)
# ---------------------------------------------------------------------------

# Neutral black & grey surfaces, modelled on the reference "黑底灰色可点界面":
# pure black canvas, near-black panels, hairline borders and grey = clickable.
# Colour is reserved for the ASCII artwork itself and semantic status text.
BG = "#000000"            # window / content background
PANEL = "#0a0a0a"         # cards, sidebar panel, status bar
PANEL_ALT = "#141414"     # read-only fields, disabled wells
PREVIEW_BG = "#000000"    # preview stage stays pure black
BORDER = "#1e1e1e"        # hairline borders
SURFACE = "#2b2b2b"       # clickable controls: standard grey
SURFACE_HOVER = "#3a3a3a"
SURFACE_ACTIVE = "#464646"
TEXT = "#f2f2f2"
MUTED = "#a6a6a6"         # secondary text
DIM = "#5c5c5c"           # disabled text
FOCUS = "#e6e6e6"         # focus ring / active fill
PRIMARY = "#4f4f4f"       # primary action button
PRIMARY_HOVER = "#5c5c5c"
PRIMARY_ACTIVE = "#454545"
PRIMARY_BORDER = "#6a6a6a"
# Semantic aliases kept for the widget code below.
ACCENT = "#f2f2f2"        # selection marks / title bars (monochrome highlight)
ACCENT_HOVER = "#ffffff"
ACCENT_PRESSED = "#cfcfcf"
ACCENT_INK = "#111111"
DANGER_BG = SURFACE
DANGER_FG = TEXT
DANGER_BORDER = PRIMARY_BORDER
WARN = "#e6c07b"
ERROR = "#f29b9b"
SUCCESS = "#9ed3a5"

# Timeline palette (monochrome, colour only for the ASCII thumbnails)
TIMELINE_BG = "#000000"
TIMELINE_STRIP = "#101010"
TIMELINE_PLAYHEAD = "#ffffff"
TIMELINE_IN = "#e6e6e6"
TIMELINE_OUT = "#8a8a8a"
TIMELINE_RANGE = "#7a7a7a"
TIMELINE_DIM = "#000000"
TIMELINE_TILE = "#141414"
TIMELINE_TILE_LINE = "#262626"

# Preview zoom: display-only scaling of the preview (never changes the ASCII
# column width used for exports).
ZOOM_FIT = "适应窗口"
ZOOM_PRESETS = (15, 20, 25, 33, 50, 67, 75, 100, 125, 150, 200)
ZOOM_CHOICES = (ZOOM_FIT, "25%", "33%", "50%", "67%", "75%", "100%", "125%", "150%", "200%")
PREVIEW_BASE_FONT_PX = 16.0

#: Playback preview decodes in real time up to this rate; higher source frame
#: rates are sampled down so the decoder never floods the render pipeline.
PREVIEW_PLAY_MAX_FPS = 30.0

STATUS_COLORS = {
    "info": TEXT,
    "muted": MUTED,
    "success": SUCCESS,
    "warning": WARN,
    "error": ERROR,
}

FORMAT_HINTS = {
    "PNG": ".png · 高清位图（当前帧）",
    "JPEG": ".jpg · 有损位图（当前帧）",
    "GIF": ".gif · 循环动画",
    "HTML": ".html · 独立网页",
    "Shell": ".sh · 终端播放脚本",
    "MP4": ".mp4 · H.264 视频（可保留原声）",
    "Python Script": ".py · 独立 Python 播放脚本",
}

#: MP4 progress split: rendering fills 0–90 % of the bar, audio mux uses 90–100 %.
MP4_RENDER_BAR_PERCENT = 90.0
MP4_MUX_BAR_PERCENT = 92.0


def _is_mp4_mux_stage(stage: str) -> bool:
    text = (stage or "").lower()
    return "mux" in text or "合成音频" in text


def _fit_preview_bitmap(
    image: Image.Image,
    factor: float,
    stage_w: int,
    stage_h: int,
) -> Image.Image:
    """Scale a rendered preview bitmap into the stage (never overflowing).

    The bitmap preview never overflows the stage: 100 % (or fit) shows the
    whole frame, zooming out shrinks it further, zooming in stops at fit.  An
    area-average (BOX) filter is used for strong downscales and bilinear for
    mild ones: both are far cheaper than Lanczos on multi-megapixel renders
    and look the same at preview sizes.
    """
    fit = min(
        max(64, stage_w) / float(image.width),
        max(64, stage_h) / float(image.height),
        1.0,
    )
    scale = min(fit, max(0.05, factor))
    if scale < 0.999:
        size = (max(1, int(round(image.width * scale))), max(1, int(round(image.height * scale))))
        resample = Image.Resampling.BOX if scale <= 0.6 else Image.Resampling.BILINEAR
        image = image.resize(size, resample)
    return image


def _render_preview_bitmap(rgb, ctx: tuple):
    """Render one preview-resolution RGB frame to ``(frame, fitted_bitmap)``.

    ``ctx`` is an immutable ``(settings, zoom_factor, stage_w, stage_h)``
    snapshot taken on the UI thread, so this pure function is safe to run on
    a worker thread: the UI thread only has to wrap the finished bitmap in a
    ``PhotoImage``.
    """
    settings, factor, stage_w, stage_h = ctx
    frame = PreviewData.make_frame_from_rgb(rgb, settings)
    image = render_ascii_frame(frame, settings.charset, style=GIF_STYLE)
    return frame, _fit_preview_bitmap(image, factor, stage_w, stage_h)


def _pick_family(root: tk.Misc, candidates: tuple[str, ...], fallback: str) -> str:
    available = set(tkfont.families(root))
    for family in candidates:
        if family in available:
            return family
    return fallback


class ScrollableSidebar(tk.Frame):
    """Vertically scrollable sidebar whose scrollbar appears only when needed."""

    def __init__(self, parent: tk.Misc, *, bg: str):
        super().__init__(parent, bg=bg)
        self.bg = bg
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, relief="flat", takefocus=False)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
            style="Sidebar.Vertical.TScrollbar",
        )
        self.canvas.configure(yscrollcommand=self.vbar.set)

        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self._scroll_visible = False
        self._syncing = False

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.bind_all("<MouseWheel>", self._on_mousewheel, add="+")
        self.bind_all("<Button-4>", self._on_mousewheel_linux, add="+")
        self.bind_all("<Button-5>", self._on_mousewheel_linux, add="+")

    def _on_inner_configure(self, _event=None) -> None:
        self._sync_scroll()

    def _on_canvas_configure(self, event) -> None:
        self.canvas.itemconfigure(self._window_id, width=event.width)
        self._sync_scroll()

    def _sync_scroll(self) -> None:
        if self._syncing:
            return
        self._syncing = True
        try:
            bbox = self.canvas.bbox("all")
            if not bbox:
                return
            self.canvas.configure(scrollregion=bbox)
            canvas_h = self.canvas.winfo_height()
            content_h = bbox[3] - bbox[1]
            need = canvas_h > 1 and content_h > canvas_h + 1
            if need and not self._scroll_visible:
                self.vbar.grid(row=0, column=1, sticky="ns")
                self._scroll_visible = True
                bar_w = self.vbar.winfo_reqwidth()
                self.canvas.itemconfigure(self._window_id, width=max(1, self.canvas.winfo_width() - bar_w))
            elif not need and self._scroll_visible:
                self.vbar.grid_remove()
                self._scroll_visible = False
                self.canvas.itemconfigure(self._window_id, width=max(1, self.canvas.winfo_width()))
                self.canvas.yview_moveto(0.0)
        finally:
            self._syncing = False

    def _pointer_inside(self, x_root: int, y_root: int) -> bool:
        try:
            widget = self.winfo_containing(x_root, y_root)
        except (tk.TclError, KeyError):
            return False
        while widget is not None:
            if widget is self:
                return True
            widget = getattr(widget, "master", None)
        return False

    def _on_mousewheel(self, event):
        if not self._scroll_visible or not self._pointer_inside(event.x_root, event.y_root):
            return None
        delta = getattr(event, "delta", 0)
        if delta == 0:
            return None
        steps = -int(delta / 120) if abs(delta) >= 120 else (-1 if delta > 0 else 1)
        self.canvas.yview_scroll(steps, "units")
        return "break"

    def _on_mousewheel_linux(self, event):
        if not self._scroll_visible or not self._pointer_inside(event.x_root, event.y_root):
            return None
        self.canvas.yview_scroll(-1 if getattr(event, "num", 0) == 4 else 1, "units")
        return "break"


class AsciiAnimationApp:
    """Main application window."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("ASCII Animation Tools")

        # ---- DPI / scaling ------------------------------------------------
        self.dpi = float(self.root.winfo_fpixels("1i"))
        self.root.tk.call("tk", "scaling", self.dpi / 72.0)
        self.scale = max(1.0, min(1.5, self.dpi / 96.0))
        # Latin UI text uses Segoe UI (reference design); Windows font linking
        # supplies CJK glyphs, with YaHei / PingFang as explicit fallbacks.
        self.ui_family = _pick_family(
            root,
            ("Segoe UI", "Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "DejaVu Sans"),
            "TkDefaultFont",
        )
        self.mono_family = _pick_family(
            root,
            ("Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Menlo", "Courier New"),
            "TkFixedFont",
        )

        # ---- Window: fixed fullscreen, never resizable ---------------------
        # The app opens directly in fullscreen and cannot be shrunk, stretched
        # or resized in any way; the only way out is the Exit button / Alt+F4.
        self.screen_w = int(self.root.winfo_screenwidth())
        self.screen_h = int(self.root.winfo_screenheight())
        self.degraded = self.screen_w < 1920 or self.screen_h < 1080
        self.target_w = self.screen_w
        self.target_h = self.screen_h
        self.root.configure(bg=BG)
        self.root.resizable(False, False)
        self.root.minsize(self.screen_w, self.screen_h)
        self.root.maxsize(self.screen_w, self.screen_h)
        self._fullscreen = True
        try:
            self.root.attributes("-fullscreen", True)
        except tk.TclError:
            self.root.geometry(f"{self.screen_w}x{self.screen_h}+0+0")

        # ---- State --------------------------------------------------------
        self._preview_data: Optional[PreviewData] = None
        self._current_frame: Optional[ASCIIFrame] = None
        self._preview_job: Optional[str] = None
        self._preview_invalid = False
        self._current_path: Optional[Path] = None
        # Localisation registry: (widget, option, source string, format kwargs)
        self._i18n_widgets: list[tuple[tk.Misc, str, str, dict]] = []
        # Source of the current status-bar message (for live language switching)
        self._status_source: Optional[tuple[str, dict]] = None
        self._status_kind = "info"
        self._status_range = False
        # Background removal preference (the checkbox reflects the current frame's detection)
        self._remove_bg_pref = True
        # Manual erase rules ("clear the part I want" / "clear every cell of
        # this colour"): normalised grid rectangles and picked source colours.
        # They live in ConversionSettings, so preview, filmstrip, playback and
        # every export apply exactly the same erases; the source file is never
        # touched and the rules are cleared when another file is loaded.
        self._erase_rects: list[tuple[float, float, float, float]] = []
        self._erase_colors: list[tuple[int, int, int]] = []
        self._erase_history: list[tuple[str, object]] = []  # ("rect" | "color", value)
        self._erase_tool: Optional[str] = None  # None | "rect" | "color"
        self._erase_drag: Optional[tuple[int, int, int, int]] = None  # anchor row/col + current row/col

        # ---- Export / worker state ----------------------------------------
        self._exporting = False
        self._msg_queue: "queue.Queue[tuple]" = queue.Queue()
        self._cancel_event = threading.Event()
        self._poll_job: Optional[str] = None
        self._path_auto = True
        self._setting_path = False
        self._export_total = 0
        self._export_started = 0.0
        self._export_format = ""
        self._export_two_stage = False

        # ---- Timeline state ------------------------------------------------
        self._timeline_active = False
        self._playhead = 0  # 0-based frame index currently shown in the preview
        self._range_in = 0  # 0-based inclusive
        self._range_out = 0  # 0-based inclusive
        self._timeline_drag: Optional[str] = None  # "play" | "in" | "out" | "both"
        self._drag_anchor_frame = 0
        self._drag_anchor_x = 0.0
        self._thumbs: list = []  # ImageTk.PhotoImage references, one per filmstrip tile
        self._thumbs_sig = None
        self._thumbs_done = False  # every tile of the current signature is rendered
        self._thumb_gen = 0
        self._thumb_loading = False
        self._thumb_queue: "queue.Queue[tuple]" = queue.Queue()
        self._thumb_poll_job: Optional[str] = None
        self._strip_job: Optional[str] = None
        # Async preview frame loading (latest request wins)
        self._frame_queue: "queue.Queue[tuple]" = queue.Queue()
        self._frame_lock = threading.Lock()
        self._frame_request = 0
        self._frame_gen = 0
        self._frame_applied_gen = 0
        self._frame_worker: Optional[threading.Thread] = None
        self._frame_worker_data: Optional[PreviewData] = None
        self._frame_poll_job: Optional[str] = None
        # Playback of the selected range.  Decoding (decoder thread) and
        # ASCII rendering / bitmap scaling (render thread) both run off the UI
        # thread; the UI poll only swaps the finished bitmap into a PhotoImage.
        self._playing = False
        self._play_stop = threading.Event()
        self._play_gen = 0
        self._play_raw_queue: "queue.Queue[tuple]" = queue.Queue()
        self._play_queue: "queue.Queue[tuple]" = queue.Queue()
        self._play_poll_job: Optional[str] = None
        self._play_fps = 10.0
        self._play_render_ctx: Optional[tuple] = None
        self._frame_render_ctx: Optional[tuple] = None
        # Preview zoom (display only)
        self._stage_job: Optional[str] = None
        self._scrollbars_job: Optional[str] = None
        # Last pushed state of the background / erase widgets (skip no-op Tk
        # reconfigurations that would force a sidebar re-layout every frame).
        self._bg_widget_key: Optional[tuple] = None
        self._erase_widget_key: Optional[tuple] = None

        # ---- Tk variables -------------------------------------------------
        self.file_var = tk.StringVar(value="")
        self.file_info_var = tk.StringVar(
            value=t("尚未选择文件。支持 PNG / JPG / JPEG / WEBP / BMP / GIF 与 MP4 / MKV / AVI / MOV / WebM。")
            + " "
            + t("单个文件最大 {mb} MB。", mb=max_input_file_label())
        )
        self.charset_var = tk.StringVar(value=DEFAULT_CHARSET)
        self.brightness_var = tk.DoubleVar(value=0.0)
        self.contrast_var = tk.DoubleVar(value=100.0)
        self.width_var = tk.DoubleVar(value=float(DEFAULT_WIDTH))
        self.brightness_text = tk.StringVar(value="0")
        self.contrast_text = tk.StringVar(value="100%")
        self.width_text = tk.StringVar(value=t("{n} 列", n=DEFAULT_WIDTH))
        self.preview_meta_var = tk.StringVar(value=t("未加载"))
        self.status_var = tk.StringVar(value=t("就绪 · 请选择图片或视频文件"))
        self.counter_var = tk.StringVar(value=t("帧 {index} / {total}", index=0, total=0))
        self.format_var = tk.StringVar(value=EXPORT_FORMATS[0])
        self.format_hint_var = tk.StringVar(value=self._format_hint(EXPORT_FORMATS[0]))
        self.quality_var = tk.DoubleVar(value=float(DEFAULT_JPEG_QUALITY))
        self.quality_text = tk.StringVar(value=str(DEFAULT_JPEG_QUALITY))
        self.keep_audio_var = tk.BooleanVar(value=True)
        self.keep_audio_hint_var = tk.StringVar(value="")
        self.crf_var = tk.StringVar(value=str(DEFAULT_MP4_CRF))
        self.python_color_var = tk.BooleanVar(value=True)
        self.python_loop_var = tk.BooleanVar(value=False)
        self.python_window_var = tk.BooleanVar(value=True)
        self.python_size_var = tk.StringVar(value=t("预计文件大小：加载输入文件后可用"))
        self.color_mode_var = tk.StringVar(value="color")
        self.remove_bg_var = tk.BooleanVar(value=False)
        self.background_hint_var = tk.StringVar(value=t("加载输入文件后检测四周是否有大范围同色背景"))
        self.erase_rect_var = tk.BooleanVar(value=False)
        self.erase_color_var = tk.BooleanVar(value=False)
        self.erase_hint_var = tk.StringVar(
            value=t("加载文件后可在预览上框选区域或取色，把不需要的部分变成黑色空格")
        )
        # Internal zoom value stays stable (ZOOM_FIT); the combobox shows a
        # localised label through zoom_display_var.
        self.zoom_var = tk.StringVar(value=ZOOM_FIT)
        self.zoom_display_var = tk.StringVar(value=self._zoom_display(ZOOM_FIT))
        self.language_var = tk.StringVar(value=i18n.language_label(i18n.get_language()))
        self.timeline_info_var = tk.StringVar(value="")
        self.timeline_range_var = tk.StringVar(value="")
        self.export_path_var = tk.StringVar(value="")
        self.progress_value = tk.DoubleVar(value=0.0)
        self.progress_text = tk.StringVar(value=t("等待转换"))
        self.percent_var = tk.StringVar(value="")

        # ---- Styles & layout ---------------------------------------------
        self._setup_styles()
        self._build_layout()
        self._bind_events()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.bind("<Destroy>", self._on_root_destroy, add="+")
        self._show_placeholder()

    # ------------------------------------------------------------------
    # Fonts / ttk styling
    # ------------------------------------------------------------------

    def _font(self, pixels: float, bold: bool = False, family: Optional[str] = None, mono: bool = False):
        family = family or (self.mono_family if mono else self.ui_family)
        size = -max(1, int(round(pixels * self.scale)))
        return (family, size, "bold") if bold else (family, size)

    def _px(self, value: float) -> int:
        return max(1, int(round(value * self.scale)))

    # ------------------------------------------------------------------
    # Localisation helpers (live language switching)
    # ------------------------------------------------------------------

    def _reg_text(self, widget: tk.Misc, option: str, source: str, **kwargs) -> None:
        """Remember a widget text so it can be re-translated when the language changes."""
        self._i18n_widgets.append((widget, option, source, dict(kwargs)))

    @staticmethod
    def _format_hint(fmt: str) -> str:
        return t(FORMAT_HINTS.get(fmt, ""))

    def _zoom_display(self, value: str) -> str:
        """Localised label shown in the zoom combobox for an internal zoom value."""
        return t("适应窗口") if value == ZOOM_FIT else value

    def _zoom_internal(self, display: str) -> str:
        """Map a combobox label back to the internal zoom value."""
        return ZOOM_FIT if display == t("适应窗口") else display

    def _zoom_choices_display(self) -> tuple[str, ...]:
        return tuple(self._zoom_display(value) for value in ZOOM_CHOICES)

    def _on_language_selected(self, _event=None) -> None:
        label = self.language_var.get()
        code = next((item[0] for item in i18n.LANGUAGES if item[1] == label), None)
        if code is None:
            self.language_var.set(i18n.language_label(i18n.get_language()))
            return
        if code == i18n.get_language():
            return
        i18n.set_language(code)
        self._apply_language()

    def _apply_language(self) -> None:
        """Re-translate every visible string after the language has changed."""
        self._bg_widget_key = None
        self._erase_widget_key = None
        for widget, option, source, kwargs in list(self._i18n_widgets):
            try:
                widget.configure(**{option: t(source, **kwargs)})
            except tk.TclError:
                pass
        self.language_var.set(i18n.language_label(i18n.get_language()))
        try:
            self.screen_badge.configure(text=t("{w}×{h} 屏幕", w=self.screen_w, h=self.screen_h))
        except (AttributeError, tk.TclError):
            pass
        # Dynamic labels ---------------------------------------------------
        self.zoom_display_var.set(self._zoom_display(self.zoom_var.get()))
        try:
            self.zoom_combo.configure(values=self._zoom_choices_display())
        except (AttributeError, tk.TclError):
            pass
        self.color_mode_hint.configure(
            text=t("白字黑底 · 仅靠密度") if self.color_mode_var.get() == "mono" else t("字形取原图颜色")
        )
        self.format_hint_var.set(self._format_hint(self.format_var.get()))
        try:
            columns = int(round(float(self.width_var.get())))
        except (TypeError, ValueError):
            columns = DEFAULT_WIDTH
        self.width_text.set(t("{n} 列", n=columns))
        self.play_btn.configure(text=t("⏸ 暂停") if self._playing else t("▶ 播放所选"))
        self.convert_btn.configure(text=t("转换中…") if self._exporting else t("开始转换"))
        self.cancel_btn.configure(text=t("取消"))

        data = self._preview_data
        if data is None:
            self.preview_meta_var.set(t("未加载"))
            self.counter_var.set(t("帧 {index} / {total}", index=0, total=0))
            self.python_size_var.set(t("预计文件大小：加载输入文件后可用"))
            if not self._exporting:
                self.progress_text.set(t("等待转换"))
            self._update_background_state(None)
            if not self._playing:
                self._show_placeholder()
            if not self._exporting:
                if self._status_source is not None:
                    source, kwargs = self._status_source
                    self._set_status(t(source, **kwargs), self._status_kind, source=source, kwargs=kwargs)
                elif self._status_kind != "error":
                    self._set_status(t("就绪 · 请选择图片或视频文件"), "muted")
        else:
            if self._current_path is not None:
                self._update_file_info(data, self._current_path)
            if self._current_frame is not None:
                self.preview_meta_var.set(self._preview_meta_text(self._current_frame, self._playhead))
            self.counter_var.set(self._preview_counter_text())
            self._update_timeline_labels()
            self._update_quality_state()
            self._update_python_estimate()
            self._update_background_state(self._current_frame)
            if not self._exporting:
                if self._status_source is not None:
                    source, kwargs = self._status_source
                    self._set_status(t(source, **kwargs), self._status_kind, source=source, kwargs=kwargs)
                elif self._status_range:
                    self._set_range_status()
                elif self._status_kind != "error":
                    self._refresh_file_status()
        if self._status_source is not None and self._exporting:
            source, kwargs = self._status_source
            self._set_status(t(source, **kwargs), self._status_kind, source=source, kwargs=kwargs)

    def _setup_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.style = style

        style.configure(".", background=BG, foreground=TEXT, font=self._font(13))
        style.configure("App.TFrame", background=BG)
        style.configure("Card.TFrame", background=PANEL)
        style.configure("Preview.TFrame", background=PANEL)
        style.configure("Stage.TFrame", background=PREVIEW_BG)
        style.configure("Header.TFrame", background=BG)
        style.configure("Status.TFrame", background=PANEL)

        style.configure("Title.TLabel", background=BG, foreground=TEXT, font=self._font(24, bold=True))
        style.configure("Subtitle.TLabel", background=BG, foreground=MUTED, font=self._font(12))
        style.configure(
            "HeaderBadge.TLabel",
            background=PANEL,
            foreground=MUTED,
            font=self._font(11, bold=True),
            padding=(self._px(10), self._px(5)),
        )
        style.configure("HeaderHint.TLabel", background=BG, foreground=MUTED, font=self._font(12))

        style.configure("CardTitle.TLabel", background=PANEL, foreground=TEXT, font=self._font(14, bold=True))
        style.configure("CardHint.TLabel", background=PANEL, foreground=MUTED, font=self._font(11))
        style.configure("FieldLabel.TLabel", background=PANEL, foreground=MUTED, font=self._font(12))
        style.configure("FieldValue.TLabel", background=PANEL, foreground=TEXT, font=self._font(12, bold=True))
        style.configure("FileInfo.TLabel", background=PANEL, foreground=MUTED, font=self._font(11))
        style.configure("PreviewTitle.TLabel", background=PANEL, foreground=TEXT, font=self._font(15, bold=True))
        style.configure("PreviewMeta.TLabel", background=PANEL, foreground=MUTED, font=self._font(12))
        style.configure("Status.TLabel", background=PANEL, foreground=MUTED, font=self._font(12))
        style.configure("Counter.TLabel", background=PANEL, foreground=TEXT, font=self._font(12, bold=True))

        # Buttons: grey = clickable; hover lightens, press darkens; disabled is
        # a quiet outlined ghost.  A small factory keeps every button on the
        # same surface / hover / pressed / disabled tokens.
        def _button_style(
            name: str,
            *,
            background: str,
            foreground: str,
            bordercolor: str,
            active_bg: str,
            pressed_bg: str,
            disabled_bg: str,
            disabled_fg: str,
            font,
            padding: tuple[int, int],
        ) -> None:
            style.configure(
                name,
                background=background,
                foreground=foreground,
                bordercolor=bordercolor,
                lightcolor=background,
                darkcolor=background,
                focuscolor=background,
                font=font,
                padding=padding,
                relief="flat",
            )
            style.map(
                name,
                background=[("disabled", disabled_bg), ("pressed", pressed_bg), ("active", active_bg)],
                lightcolor=[("disabled", disabled_bg), ("pressed", pressed_bg), ("active", active_bg)],
                darkcolor=[("disabled", disabled_bg), ("pressed", pressed_bg), ("active", active_bg)],
                foreground=[("disabled", disabled_fg), ("active", foreground), ("pressed", foreground)],
                bordercolor=[
                    ("disabled", BORDER),
                    ("pressed", bordercolor),
                    ("active", bordercolor),
                ],
            )

        _button_style(
            "Secondary.TButton",
            background=SURFACE,
            foreground=TEXT,
            bordercolor=SURFACE,
            active_bg=SURFACE_HOVER,
            pressed_bg=SURFACE_ACTIVE,
            disabled_bg=PANEL,
            disabled_fg=DIM,
            font=self._font(12, bold=True),
            padding=(self._px(14), self._px(8)),
        )
        _button_style(
            "Header.TButton",
            background=SURFACE,
            foreground=TEXT,
            bordercolor=SURFACE,
            active_bg=SURFACE_HOVER,
            pressed_bg=SURFACE_ACTIVE,
            disabled_bg=PANEL,
            disabled_fg=DIM,
            font=self._font(12, bold=True),
            padding=(self._px(16), self._px(8)),
        )
        _button_style(
            "Accent.TButton",
            background=PRIMARY,
            foreground="#ffffff",
            bordercolor=PRIMARY_BORDER,
            active_bg=PRIMARY_HOVER,
            pressed_bg=PRIMARY_ACTIVE,
            disabled_bg=PANEL_ALT,
            disabled_fg=DIM,
            font=self._font(14, bold=True),
            padding=(self._px(16), self._px(11)),
        )
        _button_style(
            "Danger.TButton",
            background=SURFACE,
            foreground=TEXT,
            bordercolor=SURFACE,
            active_bg=SURFACE_HOVER,
            pressed_bg=SURFACE_ACTIVE,
            disabled_bg=PANEL,
            disabled_fg=DIM,
            font=self._font(12, bold=True),
            padding=(self._px(14), self._px(11)),
        )
        # Compact button used by the timeline toolbar and zoom controls -------
        _button_style(
            "Timeline.TButton",
            background=SURFACE,
            foreground=TEXT,
            bordercolor=SURFACE,
            active_bg=SURFACE_HOVER,
            pressed_bg=SURFACE_ACTIVE,
            disabled_bg=PANEL,
            disabled_fg=DIM,
            font=self._font(11, bold=True),
            padding=(self._px(10), self._px(6)),
        )

        # Checkbutton (background removal, erase tools, MP4 / Python options) --
        style.configure(
            "Panel.TCheckbutton",
            background=PANEL,
            foreground=TEXT,
            focuscolor=PANEL,
            font=self._font(12, bold=True),
            indicatorbackground=SURFACE,
            indicatorforeground=ACCENT_INK,
            upperbordercolor=SURFACE_ACTIVE,
            lowerbordercolor=SURFACE_ACTIVE,
            indicatorsize=self._px(15),
            indicatormargin=(0, 0, self._px(8), 0),
            padding=(0, 0),
            relief="flat",
        )
        style.map(
            "Panel.TCheckbutton",
            background=[("active", PANEL)],
            foreground=[("disabled", DIM), ("active", TEXT)],
            indicatorbackground=[("disabled", PANEL_ALT), ("selected", FOCUS)],
            indicatorforeground=[("disabled", DIM), ("selected", ACCENT_INK)],
            upperbordercolor=[("disabled", BORDER), ("selected", FOCUS)],
            lowerbordercolor=[("disabled", BORDER), ("selected", FOCUS)],
        )

        # Radiobutton (colour mode: colour / monochrome) ----------------------
        style.configure(
            "Panel.TRadiobutton",
            background=PANEL,
            foreground=TEXT,
            focuscolor=PANEL,
            font=self._font(12, bold=True),
            indicatorbackground=SURFACE,
            indicatorforeground=ACCENT_INK,
            upperbordercolor=SURFACE_ACTIVE,
            lowerbordercolor=SURFACE_ACTIVE,
            indicatorsize=self._px(15),
            indicatormargin=(0, 0, self._px(7), 0),
            padding=(0, 0),
            relief="flat",
        )
        style.map(
            "Panel.TRadiobutton",
            background=[("active", PANEL)],
            foreground=[("disabled", DIM), ("active", TEXT)],
            # Selected radio = solid light disc, unselected = grey disc.
            indicatorbackground=[("disabled", PANEL_ALT), ("selected", FOCUS)],
            indicatorforeground=[("disabled", DIM), ("selected", FOCUS)],
            upperbordercolor=[("disabled", BORDER), ("selected", FOCUS)],
            lowerbordercolor=[("disabled", BORDER), ("selected", FOCUS)],
        )

        # Inputs: editable fields are grey surfaces, read-only / disabled wells
        # sink into the panel; focus draws a light ring. ----------------------
        style.configure(
            "TEntry",
            fieldbackground=SURFACE,
            foreground=TEXT,
            insertcolor=TEXT,
            bordercolor=SURFACE,
            lightcolor=SURFACE,
            darkcolor=SURFACE,
            padding=(self._px(10), self._px(7)),
            relief="flat",
        )
        style.map(
            "TEntry",
            bordercolor=[("readonly", BORDER), ("disabled", BORDER), ("focus", FOCUS)],
            lightcolor=[("readonly", PANEL_ALT), ("disabled", PANEL_ALT), ("focus", FOCUS)],
            darkcolor=[("readonly", PANEL_ALT), ("disabled", PANEL_ALT), ("focus", FOCUS)],
            fieldbackground=[("readonly", PANEL_ALT), ("disabled", PANEL_ALT)],
            foreground=[("readonly", MUTED), ("disabled", DIM)],
        )
        style.configure(
            "TCombobox",
            fieldbackground=SURFACE,
            background=SURFACE,
            foreground=TEXT,
            arrowcolor=TEXT,
            bordercolor=SURFACE,
            lightcolor=SURFACE,
            darkcolor=SURFACE,
            selectbackground=SURFACE_ACTIVE,
            selectforeground="#ffffff",
            padding=(self._px(10), self._px(7)),
            arrowsize=self._px(13),
            relief="flat",
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", SURFACE), ("disabled", PANEL_ALT)],
            background=[("disabled", PANEL_ALT), ("pressed", SURFACE_HOVER), ("active", SURFACE_HOVER)],
            foreground=[("readonly", TEXT), ("disabled", DIM)],
            arrowcolor=[("disabled", DIM), ("active", "#ffffff")],
            bordercolor=[("disabled", BORDER), ("focus", FOCUS), ("active", SURFACE_HOVER)],
            lightcolor=[("disabled", PANEL_ALT), ("focus", FOCUS)],
            darkcolor=[("disabled", PANEL_ALT), ("focus", FOCUS)],
        )
        self.root.option_add("*TCombobox*Listbox.background", "#181818")
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", SURFACE_ACTIVE)
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        self.root.option_add("*TCombobox*Listbox.font", self._font(12))

        # Sliders: grey track, light thumb ------------------------------------
        style.configure(
            "Accent.Horizontal.TScale",
            troughcolor=SURFACE,
            background=FOCUS,
            darkcolor=FOCUS,
            lightcolor=FOCUS,
            bordercolor=SURFACE,
            troughrelief="flat",
            sliderrelief="flat",
            sliderlength=self._px(14),
            sliderthickness=self._px(14),
            borderwidth=0,
            gripcount=0,
        )
        style.map(
            "Accent.Horizontal.TScale",
            background=[("disabled", DIM), ("active", "#ffffff")],
            darkcolor=[("disabled", DIM), ("active", "#ffffff")],
            lightcolor=[("disabled", DIM), ("active", "#ffffff")],
        )

        # Progress bar: light fill on a grey track ------------------------------
        style.configure(
            "Accent.Horizontal.TProgressbar",
            troughcolor=SURFACE,
            background=FOCUS,
            bordercolor=PANEL,
            lightcolor=FOCUS,
            darkcolor=FOCUS,
            thickness=self._px(8),
            borderwidth=0,
            relief="flat",
        )
        style.map(
            "Accent.Horizontal.TProgressbar",
            background=[("disabled", DIM)],
        )

        # Scrollbars: grey thumb on a dark trough ------------------------------
        for orientation in ("Vertical", "Horizontal"):
            style.configure(
                f"{orientation}.TScrollbar",
                background=SURFACE,
                troughcolor=PANEL,
                bordercolor=PANEL,
                lightcolor=SURFACE,
                darkcolor=SURFACE,
                arrowcolor=MUTED,
                gripcount=0,
                arrowsize=self._px(12),
                relief="flat",
            )
            style.map(
                f"{orientation}.TScrollbar",
                background=[("active", SURFACE_HOVER), ("pressed", SURFACE_ACTIVE)],
                arrowcolor=[("active", TEXT)],
            )
        style.configure(
            "Sidebar.Vertical.TScrollbar",
            background=SURFACE,
            troughcolor=PANEL,
            bordercolor=PANEL,
            lightcolor=SURFACE,
            darkcolor=SURFACE,
            arrowcolor=MUTED,
            gripcount=0,
            arrowsize=self._px(11),
            relief="flat",
        )
        style.map(
            "Sidebar.Vertical.TScrollbar",
            background=[("active", SURFACE_HOVER), ("pressed", SURFACE_ACTIVE)],
        )

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def _build_layout(self) -> None:
        root = self.root
        root.grid_rowconfigure(0, weight=0)
        root.grid_rowconfigure(1, weight=1)
        root.grid_rowconfigure(2, weight=0)
        root.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_main()
        self._build_status_bar()

    def _build_header(self) -> None:
        outer = tk.Frame(self.root, bg=BG)
        outer.grid(row=0, column=0, sticky="ew")
        outer.grid_columnconfigure(0, weight=1)
        header = tk.Frame(outer, bg=BG)
        header.grid(row=0, column=0, sticky="ew", padx=self._px(24), pady=(self._px(16), self._px(13)))
        header.grid_columnconfigure(0, weight=1)
        # Hairline under the header, like the reference top bar.
        tk.Frame(outer, bg=BORDER, height=1).grid(row=1, column=0, sticky="ew")

        title_box = tk.Frame(header, bg=BG)
        title_box.grid(row=0, column=0, sticky="w")
        title_row = tk.Frame(title_box, bg=BG)
        title_row.pack(anchor="w")
        tk.Label(title_row, text="ASCII", bg=BG, fg=TEXT, font=self._font(24, bold=True)).pack(side="left")
        tk.Label(title_row, text=" Animation Tools", bg=BG, fg=TEXT, font=self._font(24, bold=True)).pack(side="left")
        self.subtitle_label = tk.Label(
            title_box,
            text=t("图片 / 视频 → 字符动画  ·  高清位图 · GIF · MP4 · HTML · Shell · Python"),
            bg=BG,
            fg=MUTED,
            font=self._font(12),
        )
        self.subtitle_label.pack(anchor="w", pady=(self._px(2), 0))
        self._reg_text(
            self.subtitle_label,
            "text",
            "图片 / 视频 → 字符动画  ·  高清位图 · GIF · MP4 · HTML · Shell · Python",
        )

        right_box = tk.Frame(header, bg=BG)
        right_box.grid(row=0, column=1, sticky="e")
        self.screen_badge = ttk.Label(
            right_box,
            text=t("{w}×{h} 屏幕", w=self.screen_w, h=self.screen_h),
            style="HeaderBadge.TLabel",
        )
        self.screen_badge.pack(side="left", padx=(0, self._px(14)))
        self.language_label = ttk.Label(right_box, text=t("语言"), style="HeaderHint.TLabel")
        self.language_label.pack(side="left", padx=(0, self._px(6)))
        self._reg_text(self.language_label, "text", "语言")
        self.language_combo = ttk.Combobox(
            right_box,
            textvariable=self.language_var,
            values=i18n.language_labels(),
            state="readonly",
            width=11,
            font=self._font(12),
            takefocus=False,
        )
        self.language_combo.pack(side="left", padx=(0, self._px(14)))
        self.language_combo.bind("<<ComboboxSelected>>", self._on_language_selected)
        self.exit_btn = ttk.Button(
            right_box,
            text=t("退出"),
            style="Header.TButton",
            command=self._on_close,
            takefocus=False,
        )
        self.exit_btn.pack(side="left")
        self._reg_text(self.exit_btn, "text", "退出")

    def _build_main(self) -> None:
        main = tk.Frame(self.root, bg=BG)
        main.grid(row=1, column=0, sticky="nsew", padx=self._px(24), pady=(0, self._px(12)))
        main.grid_rowconfigure(0, weight=1)
        main.grid_columnconfigure(0, weight=0, minsize=self._px(404))
        main.grid_columnconfigure(1, weight=1)
        self.main_frame = main

        # Sidebar sits on a near-black panel with a hairline on its right edge.
        self.sidebar_wrap = tk.Frame(main, bg=PANEL)
        self.sidebar_wrap.grid(row=0, column=0, sticky="nsew", padx=(0, self._px(18)))
        self.sidebar_wrap.grid_rowconfigure(0, weight=1)
        self.sidebar_wrap.grid_columnconfigure(0, weight=1)
        self.sidebar = ScrollableSidebar(self.sidebar_wrap, bg=PANEL)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        tk.Frame(self.sidebar_wrap, bg=BORDER, width=1).grid(row=0, column=1, sticky="ns")
        sidebar_body = self.sidebar.inner

        self._build_source_card(sidebar_body)
        self._build_charset_card(sidebar_body)
        self._build_adjust_card(sidebar_body)
        self._build_export_card(sidebar_body)

        right = tk.Frame(main, bg=BG)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(0, weight=1)
        right.grid_columnconfigure(0, weight=1)
        self.right_column = right
        self._build_preview(right)
        self._build_timeline(right)

    def _card(self, parent: tk.Misc, title: str) -> tk.Frame:
        card = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, bd=0)
        card.pack(fill="x", padx=self._px(12), pady=(0, self._px(10)))
        inner = tk.Frame(card, bg=PANEL)
        inner.pack(fill="both", expand=True, padx=self._px(16), pady=(self._px(13), self._px(14)))

        head = tk.Frame(inner, bg=PANEL)
        head.pack(fill="x")
        tk.Frame(head, bg=ACCENT, width=self._px(3), height=self._px(14)).pack(side="left", padx=(0, self._px(8)))
        title_label = ttk.Label(head, text=t(title), style="CardTitle.TLabel")
        title_label.pack(side="left")
        self._reg_text(title_label, "text", title)

        body = tk.Frame(inner, bg=PANEL)
        body.pack(fill="x", pady=(self._px(11), 0))
        return body

    def _build_source_card(self, parent: tk.Misc) -> None:
        body = self._card(parent, "输入文件")
        body.grid_columnconfigure(0, weight=1)

        row = tk.Frame(body, bg=PANEL)
        row.grid(row=0, column=0, sticky="ew")
        row.grid_columnconfigure(0, weight=1)
        self.file_entry = ttk.Entry(row, textvariable=self.file_var, state="readonly", font=self._font(11))
        self.file_entry.grid(row=0, column=0, sticky="ew")
        self.choose_btn = ttk.Button(row, text=t("选择文件"), style="Secondary.TButton", command=self.choose_file)
        self.choose_btn.grid(row=0, column=1, padx=(self._px(8), 0))
        self._reg_text(self.choose_btn, "text", "选择文件")

        self.file_info_label = ttk.Label(
            body,
            textvariable=self.file_info_var,
            style="FileInfo.TLabel",
            wraplength=self._px(326),
            justify="left",
        )
        self.file_info_label.grid(row=1, column=0, sticky="w", pady=(self._px(8), 0))

    def _build_charset_card(self, parent: tk.Misc) -> None:
        body = self._card(parent, "字符集")
        body.grid_columnconfigure(0, weight=1)
        self.charset_entry = ttk.Entry(body, textvariable=self.charset_var, font=self._font(14, mono=True))
        self.charset_entry.grid(row=0, column=0, sticky="ew")
        charset_hint = ttk.Label(
            body,
            text=t("字符由密到疏排列，默认 @%#*+=-:.；越亮的像素匹配墨迹越密的字符（按字形实测覆盖率）。"),
            style="CardHint.TLabel",
            wraplength=self._px(326),
            justify="left",
        )
        charset_hint.grid(row=1, column=0, sticky="w", pady=(self._px(7), 0))
        self._reg_text(
            charset_hint,
            "text",
            "字符由密到疏排列，默认 @%#*+=-:.；越亮的像素匹配墨迹越密的字符（按字形实测覆盖率）。",
        )

    def _build_adjust_card(self, parent: tk.Misc) -> None:
        body = self._card(parent, "画面调节")
        body.grid_columnconfigure(0, weight=1)

        self.brightness_scale = self._add_slider(
            body,
            row=0,
            title="亮度",
            value_text=self.brightness_text,
            from_=BRIGHTNESS_MIN * 100.0,
            to=BRIGHTNESS_MAX * 100.0,
            variable=self.brightness_var,
            command=self._on_brightness,
        )
        self.contrast_scale = self._add_slider(
            body,
            row=1,
            title="对比度",
            value_text=self.contrast_text,
            from_=CONTRAST_MIN * 100.0,
            to=CONTRAST_MAX * 100.0,
            variable=self.contrast_var,
            command=self._on_contrast,
        )
        self.width_scale = self._add_slider(
            body,
            row=2,
            title="宽度（字符列数）",
            value_text=self.width_text,
            from_=float(WIDTH_MIN),
            to=float(WIDTH_MAX),
            variable=self.width_var,
            command=self._on_width,
            last=True,
        )

        # Colour mode: coloured glyphs or classic white-on-black ------------
        mode_row = tk.Frame(body, bg=PANEL)
        mode_row.grid(row=6, column=0, sticky="ew", pady=(self._px(12), 0))
        mode_row.grid_columnconfigure(3, weight=1)
        color_label = ttk.Label(mode_row, text=t("色彩"), style="FieldLabel.TLabel")
        color_label.grid(row=0, column=0, sticky="w")
        self._reg_text(color_label, "text", "色彩")
        self.color_radio = ttk.Radiobutton(
            mode_row,
            text=t("彩色"),
            value="color",
            variable=self.color_mode_var,
            command=self._on_color_mode_changed,
            style="Panel.TRadiobutton",
            takefocus=False,
        )
        self.color_radio.grid(row=0, column=1, sticky="w", padx=(self._px(14), 0))
        self._reg_text(self.color_radio, "text", "彩色")
        self.mono_radio = ttk.Radiobutton(
            mode_row,
            text=t("黑白"),
            value="mono",
            variable=self.color_mode_var,
            command=self._on_color_mode_changed,
            style="Panel.TRadiobutton",
            takefocus=False,
        )
        self.mono_radio.grid(row=0, column=2, sticky="w", padx=(self._px(16), 0))
        self._reg_text(self.mono_radio, "text", "黑白")
        self.color_mode_hint = ttk.Label(mode_row, text=t("字形取原图颜色"), style="CardHint.TLabel")
        self.color_mode_hint.grid(row=0, column=3, sticky="e")

        # Background removal: only offered when the frame border is dominated
        # by one colour (solid or gently drifting) -----------------------------
        bg_row = tk.Frame(body, bg=PANEL)
        bg_row.grid(row=7, column=0, sticky="ew", pady=(self._px(12), 0))
        bg_row.grid_columnconfigure(2, weight=1)
        bg_label = ttk.Label(bg_row, text=t("背景"), style="FieldLabel.TLabel")
        bg_label.grid(row=0, column=0, sticky="w")
        self._reg_text(bg_label, "text", "背景")
        self.remove_bg_check = ttk.Checkbutton(
            bg_row,
            text=t("移除背景"),
            variable=self.remove_bg_var,
            command=self._on_remove_bg_toggled,
            style="Panel.TCheckbutton",
            takefocus=False,
        )
        self.remove_bg_check.grid(row=0, column=1, sticky="w", padx=(self._px(14), 0))
        self._reg_text(self.remove_bg_check, "text", "移除背景")
        self.background_hint = ttk.Label(
            body,
            textvariable=self.background_hint_var,
            style="CardHint.TLabel",
            wraplength=self._px(326),
            justify="left",
        )
        self.background_hint.grid(row=8, column=0, sticky="w", pady=(self._px(6), 0))

        # Manual erase: drag a box on the preview, or click a colour to erase
        # every cell of that colour family ------------------------------------
        erase_row = tk.Frame(body, bg=PANEL)
        erase_row.grid(row=9, column=0, sticky="ew", pady=(self._px(12), 0))
        erase_row.grid_columnconfigure(3, weight=1)
        erase_label = ttk.Label(erase_row, text=t("擦除"), style="FieldLabel.TLabel")
        erase_label.grid(row=0, column=0, sticky="w")
        self._reg_text(erase_label, "text", "擦除")
        self.erase_rect_check = ttk.Checkbutton(
            erase_row,
            text=t("框选清除"),
            variable=self.erase_rect_var,
            command=self._on_erase_rect_toggled,
            style="Panel.TCheckbutton",
            takefocus=False,
        )
        self.erase_rect_check.grid(row=0, column=1, sticky="w", padx=(self._px(14), 0))
        self._reg_text(self.erase_rect_check, "text", "框选清除")
        self.erase_color_check = ttk.Checkbutton(
            erase_row,
            text=t("取色清除"),
            variable=self.erase_color_var,
            command=self._on_erase_color_toggled,
            style="Panel.TCheckbutton",
            takefocus=False,
        )
        self.erase_color_check.grid(row=0, column=2, sticky="w", padx=(self._px(12), 0))
        self._reg_text(self.erase_color_check, "text", "取色清除")

        erase_actions = tk.Frame(body, bg=PANEL)
        erase_actions.grid(row=10, column=0, sticky="ew", pady=(self._px(8), 0))
        erase_actions.grid_columnconfigure(2, weight=1)
        self.erase_undo_btn = ttk.Button(
            erase_actions, text=t("撤销"), style="Timeline.TButton", command=self.undo_erase, takefocus=False
        )
        self.erase_undo_btn.grid(row=0, column=0, sticky="w", padx=(self._px(36), 0))
        self._reg_text(self.erase_undo_btn, "text", "撤销")
        self.erase_clear_btn = ttk.Button(
            erase_actions, text=t("清空"), style="Timeline.TButton", command=self.clear_erase, takefocus=False
        )
        self.erase_clear_btn.grid(row=0, column=1, sticky="w", padx=(self._px(8), 0))
        self._reg_text(self.erase_clear_btn, "text", "清空")

        self.erase_hint = ttk.Label(
            body,
            textvariable=self.erase_hint_var,
            style="CardHint.TLabel",
            wraplength=self._px(326),
            justify="left",
        )
        self.erase_hint.grid(row=11, column=0, sticky="w", pady=(self._px(6), 0))

    def _add_slider(
        self,
        parent: tk.Misc,
        *,
        row: int,
        title: str,
        value_text: tk.StringVar,
        from_: float,
        to: float,
        variable: tk.DoubleVar,
        command,
        last: bool = False,
    ):
        top = tk.Frame(parent, bg=PANEL)
        top.grid(row=row * 2, column=0, sticky="ew", pady=(0 if row == 0 else self._px(10), 0))
        top.grid_columnconfigure(0, weight=1)
        title_label = ttk.Label(top, text=t(title), style="FieldLabel.TLabel")
        title_label.grid(row=0, column=0, sticky="w")
        self._reg_text(title_label, "text", title)
        ttk.Label(top, textvariable=value_text, style="FieldValue.TLabel").grid(row=0, column=1, sticky="e")

        scale = ttk.Scale(
            parent,
            from_=from_,
            to=to,
            variable=variable,
            command=command,
            style="Accent.Horizontal.TScale",
            takefocus=False,
        )
        scale.grid(row=row * 2 + 1, column=0, sticky="ew", pady=(self._px(2), self._px(0 if last else 2)))
        return scale

    def _build_export_card(self, parent: tk.Misc) -> None:
        body = self._card(parent, "导出")
        body.grid_columnconfigure(0, weight=1)

        # Format row --------------------------------------------------------
        top = tk.Frame(body, bg=PANEL)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(0, weight=1)
        fmt_label = ttk.Label(top, text=t("输出格式"), style="FieldLabel.TLabel")
        fmt_label.grid(row=0, column=0, sticky="w")
        self._reg_text(fmt_label, "text", "输出格式")
        ttk.Label(top, textvariable=self.format_hint_var, style="CardHint.TLabel").grid(row=0, column=1, sticky="e")

        self.format_combo = ttk.Combobox(
            body,
            textvariable=self.format_var,
            values=EXPORT_FORMATS,
            state="readonly",
            font=self._font(13),
            takefocus=False,
        )
        self.format_combo.grid(row=1, column=0, sticky="ew", pady=(self._px(5), 0))
        self.format_combo.bind("<<ComboboxSelected>>", self._on_format_changed)

        # JPEG quality (only shown when JPEG is selected) ---------------------
        self.quality_box = tk.Frame(body, bg=PANEL)
        self.quality_box.grid(row=2, column=0, sticky="ew", pady=(self._px(10), 0))
        self.quality_box.grid_columnconfigure(0, weight=1)
        qtop = tk.Frame(self.quality_box, bg=PANEL)
        qtop.grid(row=0, column=0, sticky="ew")
        qtop.grid_columnconfigure(0, weight=1)
        self.quality_title = ttk.Label(qtop, text=t("JPEG 质量"), style="FieldLabel.TLabel")
        self.quality_title.grid(row=0, column=0, sticky="w")
        self._reg_text(self.quality_title, "text", "JPEG 质量")
        self.quality_value_label = ttk.Label(qtop, textvariable=self.quality_text, style="FieldValue.TLabel")
        self.quality_value_label.grid(row=0, column=1, sticky="e")
        self.quality_scale = ttk.Scale(
            self.quality_box,
            from_=1,
            to=100,
            variable=self.quality_var,
            command=self._on_quality,
            style="Accent.Horizontal.TScale",
            takefocus=False,
            state="disabled",
        )
        self.quality_scale.grid(row=1, column=0, sticky="ew", pady=(self._px(2), 0))
        self.quality_box.grid_remove()

        # MP4 options (only shown when MP4 is selected) -----------------------
        self.mp4_box = tk.Frame(body, bg=PANEL)
        self.mp4_box.grid(row=2, column=0, sticky="ew", pady=(self._px(10), 0))
        self.mp4_box.grid_columnconfigure(0, weight=1)

        audio_row = tk.Frame(self.mp4_box, bg=PANEL)
        audio_row.grid(row=0, column=0, sticky="ew")
        audio_row.grid_columnconfigure(0, weight=1)
        self.keep_audio_check = ttk.Checkbutton(
            audio_row,
            text=t("保留原声"),
            variable=self.keep_audio_var,
            command=self._on_keep_audio_toggled,
            style="Panel.TCheckbutton",
            takefocus=False,
        )
        self.keep_audio_check.grid(row=0, column=0, sticky="w")
        self._reg_text(self.keep_audio_check, "text", "保留原声")
        self.keep_audio_hint_label = ttk.Label(
            audio_row,
            textvariable=self.keep_audio_hint_var,
            style="CardHint.TLabel",
            anchor="e",
        )
        self.keep_audio_hint_label.grid(row=0, column=1, sticky="e", padx=(self._px(8), 0))

        crf_row = tk.Frame(self.mp4_box, bg=PANEL)
        crf_row.grid(row=1, column=0, sticky="ew", pady=(self._px(9), 0))
        crf_row.grid_columnconfigure(0, weight=1)
        crf_label = ttk.Label(crf_row, text=t("视频质量（CRF）"), style="FieldLabel.TLabel")
        crf_label.grid(row=0, column=0, sticky="w")
        self._reg_text(crf_label, "text", "视频质量（CRF）")
        self.crf_combo = ttk.Combobox(
            crf_row,
            textvariable=self.crf_var,
            values=[str(value) for value in MP4_CRF_CHOICES],
            state="readonly",
            width=5,
            font=self._font(12),
            takefocus=False,
        )
        self.crf_combo.grid(row=0, column=1, sticky="e")
        self.crf_combo.bind("<<ComboboxSelected>>", self._on_crf_changed)
        crf_hint = ttk.Label(
            self.mp4_box,
            text=t("H.264 / yuv420p + AAC；CRF 越小画质越高、体积越大。"),
            style="CardHint.TLabel",
            wraplength=self._px(326),
            justify="left",
        )
        crf_hint.grid(row=2, column=0, sticky="w", pady=(self._px(6), 0))
        self._reg_text(crf_hint, "text", "H.264 / yuv420p + AAC；CRF 越小画质越高、体积越大。")
        self.mp4_box.grid_remove()

        # Python script options (only shown when "Python Script" is selected) -
        self.python_box = tk.Frame(body, bg=PANEL)
        self.python_box.grid(row=2, column=0, sticky="ew", pady=(self._px(10), 0))
        self.python_box.grid_columnconfigure(0, weight=1)
        py_row = tk.Frame(self.python_box, bg=PANEL)
        py_row.grid(row=0, column=0, sticky="ew")
        py_row.grid_columnconfigure(0, weight=1)
        self.python_color_check = ttk.Checkbutton(
            py_row,
            text=t("彩色输出"),
            variable=self.python_color_var,
            command=self._on_python_color_toggled,
            style="Panel.TCheckbutton",
            takefocus=False,
        )
        self.python_color_check.grid(row=0, column=0, sticky="w")
        self._reg_text(self.python_color_check, "text", "彩色输出")
        self.python_loop_check = ttk.Checkbutton(
            py_row,
            text=t("循环播放"),
            variable=self.python_loop_var,
            command=self._on_python_loop_toggled,
            style="Panel.TCheckbutton",
            takefocus=False,
        )
        self.python_loop_check.grid(row=0, column=1, sticky="e")
        self._reg_text(self.python_loop_check, "text", "循环播放")
        py_window_row = tk.Frame(self.python_box, bg=PANEL)
        py_window_row.grid(row=1, column=0, sticky="ew", pady=(self._px(7), 0))
        py_window_row.grid_columnconfigure(0, weight=1)
        self.python_window_check = ttk.Checkbutton(
            py_window_row,
            text=t("窗口播放（Tk）"),
            variable=self.python_window_var,
            command=self._on_python_window_toggled,
            style="Panel.TCheckbutton",
            takefocus=False,
        )
        self.python_window_check.grid(row=0, column=0, sticky="w")
        self._reg_text(self.python_window_check, "text", "窗口播放（Tk）")
        term_hint = ttk.Label(py_window_row, text=t("--term 终端播放"), style="CardHint.TLabel")
        term_hint.grid(row=0, column=1, sticky="e")
        self._reg_text(term_hint, "text", "--term 终端播放")
        ttk.Label(
            self.python_box,
            textvariable=self.python_size_var,
            style="CardHint.TLabel",
            wraplength=self._px(326),
            justify="left",
        ).grid(row=2, column=0, sticky="w", pady=(self._px(6), 0))
        self.python_box.grid_remove()

        # Export path -------------------------------------------------------
        path_label = ttk.Label(body, text=t("导出路径"), style="FieldLabel.TLabel")
        path_label.grid(row=3, column=0, sticky="w", pady=(self._px(11), 0))
        self._reg_text(path_label, "text", "导出路径")
        path_row = tk.Frame(body, bg=PANEL)
        path_row.grid(row=4, column=0, sticky="ew", pady=(self._px(5), 0))
        path_row.grid_columnconfigure(0, weight=1)
        self.export_entry = ttk.Entry(path_row, textvariable=self.export_path_var, font=self._font(11))
        self.export_entry.grid(row=0, column=0, sticky="ew")
        self.browse_btn = ttk.Button(path_row, text=t("浏览"), style="Secondary.TButton", command=self.browse_output)
        self.browse_btn.grid(row=0, column=1, padx=(self._px(8), 0))
        self._reg_text(self.browse_btn, "text", "浏览")

        # Progress ----------------------------------------------------------
        self.progress_bar = ttk.Progressbar(
            body,
            orient="horizontal",
            mode="determinate",
            maximum=100.0,
            variable=self.progress_value,
            style="Accent.Horizontal.TProgressbar",
        )
        self.progress_bar.grid(row=5, column=0, sticky="ew", pady=(self._px(12), self._px(5)))
        ptext = tk.Frame(body, bg=PANEL)
        ptext.grid(row=6, column=0, sticky="ew")
        ptext.grid_columnconfigure(0, weight=1)
        ttk.Label(ptext, textvariable=self.progress_text, style="CardHint.TLabel", anchor="w").grid(row=0, column=0, sticky="w")
        ttk.Label(ptext, textvariable=self.percent_var, style="FieldValue.TLabel", anchor="e").grid(row=0, column=1, sticky="e")

        # Actions -----------------------------------------------------------
        actions = tk.Frame(body, bg=PANEL)
        actions.grid(row=7, column=0, sticky="ew", pady=(self._px(10), 0))
        actions.grid_columnconfigure(0, weight=1)
        self.convert_btn = ttk.Button(actions, text=t("开始转换"), style="Accent.TButton", command=self.start_export)
        self.convert_btn.grid(row=0, column=0, sticky="ew")
        self.cancel_btn = ttk.Button(actions, text=t("取消"), style="Danger.TButton", command=self.cancel_export, state="disabled")
        self.cancel_btn.grid(row=0, column=1, padx=(self._px(8), 0))

        self.export_path_var.trace_add("write", self._on_export_path_changed)

    def _build_preview(self, parent: tk.Misc) -> None:
        card = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, bd=0)
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)
        self.preview_card = card

        head = tk.Frame(card, bg=PANEL)
        head.grid(row=0, column=0, sticky="ew", padx=self._px(16), pady=(self._px(12), self._px(9)))
        head.grid_columnconfigure(0, weight=1)
        left = tk.Frame(head, bg=PANEL)
        left.grid(row=0, column=0, sticky="w")
        tk.Frame(left, bg=ACCENT, width=self._px(3), height=self._px(16)).pack(side="left", padx=(0, self._px(8)))
        preview_title = ttk.Label(left, text=t("实时预览"), style="PreviewTitle.TLabel")
        preview_title.pack(side="left")
        self._reg_text(preview_title, "text", "实时预览")

        zoom_box = tk.Frame(left, bg=PANEL)
        zoom_box.pack(side="left", padx=(self._px(20), 0))
        zoom_label = ttk.Label(zoom_box, text=t("预览缩放"), style="CardHint.TLabel")
        zoom_label.pack(side="left", padx=(0, self._px(6)))
        self._reg_text(zoom_label, "text", "预览缩放")
        self.zoom_out_btn = ttk.Button(
            zoom_box, text="−", width=2, style="Timeline.TButton", command=self.zoom_out, takefocus=False
        )
        self.zoom_out_btn.pack(side="left")
        self.zoom_combo = ttk.Combobox(
            zoom_box,
            textvariable=self.zoom_display_var,
            values=self._zoom_choices_display(),
            state="readonly",
            width=11,
            font=self._font(11),
        )
        self.zoom_combo.pack(side="left", padx=self._px(4))
        self.zoom_in_btn = ttk.Button(
            zoom_box, text="＋", width=2, style="Timeline.TButton", command=self.zoom_in, takefocus=False
        )
        self.zoom_in_btn.pack(side="left")
        self.zoom_combo.bind("<<ComboboxSelected>>", self._on_zoom_changed)
        self.zoom_combo.bind("<MouseWheel>", self._on_zoom_wheel)

        ttk.Label(head, textvariable=self.preview_meta_var, style="PreviewMeta.TLabel").grid(row=0, column=1, sticky="e")

        stage = tk.Frame(card, bg=PREVIEW_BG)
        stage.grid(row=1, column=0, sticky="nsew", padx=self._px(12), pady=(0, self._px(12)))
        stage.grid_rowconfigure(0, weight=1)
        stage.grid_columnconfigure(0, weight=1)
        self.preview_stage = stage

        self.preview_text = tk.Text(
            stage,
            bg=PREVIEW_BG,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            bd=0,
            highlightthickness=0,
            wrap="none",
            font=self._font(16, mono=True),
            padx=self._px(20),
            pady=self._px(18),
            spacing1=0,
            spacing2=0,
            spacing3=0,
            selectbackground=SURFACE_ACTIVE,
            selectforeground=TEXT,
            state="disabled",
            cursor="arrow",
            takefocus=False,
        )
        self.preview_text.grid(row=0, column=0, sticky="nsew")
        self.preview_vbar = ttk.Scrollbar(stage, orient="vertical", command=self.preview_text.yview, style="Vertical.TScrollbar")
        self.preview_vbar.grid(row=0, column=1, sticky="ns")
        self.preview_hbar = ttk.Scrollbar(stage, orient="horizontal", command=self.preview_text.xview, style="Horizontal.TScrollbar")
        self.preview_hbar.grid(row=1, column=0, sticky="ew")
        self.preview_text.configure(yscrollcommand=self.preview_vbar.set, xscrollcommand=self.preview_hbar.set)
        self.preview_text.bind("<Configure>", lambda _event: self._schedule_scrollbar_update())
        # Manual erase tools: press / drag / release map pixels to ASCII cells.
        self.preview_text.bind("<Button-1>", self._on_preview_press)
        self.preview_text.bind("<B1-Motion>", self._on_preview_drag)
        self.preview_text.bind("<ButtonRelease-1>", self._on_preview_release)

        # Image preview shown while scrubbing / playing: the frame rendered to
        # a bitmap with the same glyph atlas as the GIF/MP4 exporters, scaled to
        # fit the stage.  (Tk's Text widget needs ~0.6 s for a 100x89 coloured
        # frame, far too slow for real-time scrubbing.)
        self.preview_image = tk.Label(stage, bg=PREVIEW_BG, bd=0, highlightthickness=0)
        self.preview_image.grid(row=0, column=0, sticky="nsew")
        self.preview_image.grid_remove()
        self._preview_mode = "text"
        self._preview_photo = None
        stage.bind("<Configure>", self._on_stage_configure)
        for widget in (stage, self.preview_text, self.preview_image):
            widget.bind("<Control-MouseWheel>", self._on_zoom_wheel)

        # Colour tags are created lazily; placeholder / hint tags are static.
        self.preview_text.tag_configure("placeholder", foreground=DIM, font=self._font(14))
        self.preview_text.tag_configure("placeholder_accent", foreground=ACCENT, font=self._font(15, bold=True, mono=True))
        self.preview_text.tag_configure("frame", justify="center")
        self.preview_text.tag_configure("erase_sel", background=SURFACE_HOVER)

    def _build_timeline(self, parent: tk.Misc) -> None:
        """CapCut-like strip under the preview: ASCII filmstrip, playhead, in/out trim."""
        card = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, bd=0)
        card.grid(row=1, column=0, sticky="ew", pady=(self._px(10), 0))
        card.grid_columnconfigure(0, weight=1)
        self.timeline_card = card

        body = tk.Frame(card, bg=PANEL)
        body.grid(row=0, column=0, sticky="ew", padx=self._px(14), pady=(self._px(9), self._px(10)))
        body.grid_columnconfigure(0, weight=1)

        head = tk.Frame(body, bg=PANEL)
        head.grid(row=0, column=0, sticky="ew")
        head.grid_columnconfigure(1, weight=1)
        title = tk.Frame(head, bg=PANEL)
        title.grid(row=0, column=0, sticky="w")
        tk.Frame(title, bg=ACCENT, width=self._px(3), height=self._px(14)).pack(side="left", padx=(0, self._px(8)))
        timeline_title = ttk.Label(title, text=t("时间线 · 选帧与裁剪"), style="CardTitle.TLabel")
        timeline_title.pack(side="left")
        self._reg_text(timeline_title, "text", "时间线 · 选帧与裁剪")
        ttk.Label(head, textvariable=self.timeline_info_var, style="PreviewMeta.TLabel").grid(row=0, column=1, sticky="e")

        controls = tk.Frame(body, bg=PANEL)
        controls.grid(row=1, column=0, sticky="ew", pady=(self._px(8), self._px(6)))
        self.play_btn = ttk.Button(
            controls, text=t("▶ 播放所选"), style="Timeline.TButton", command=self.toggle_play, takefocus=False
        )
        self.play_btn.pack(side="left")
        self.set_in_btn = ttk.Button(
            controls, text=t("设为入点  I"), style="Timeline.TButton", command=self.set_in_at_playhead, takefocus=False
        )
        self.set_in_btn.pack(side="left", padx=(self._px(6), 0))
        self._reg_text(self.set_in_btn, "text", "设为入点  I")
        self.set_out_btn = ttk.Button(
            controls, text=t("设为出点  O"), style="Timeline.TButton", command=self.set_out_at_playhead, takefocus=False
        )
        self.set_out_btn.pack(side="left", padx=(self._px(6), 0))
        self._reg_text(self.set_out_btn, "text", "设为出点  O")
        self.single_btn = ttk.Button(
            controls, text=t("仅当前帧"), style="Timeline.TButton", command=self.use_only_current_frame, takefocus=False
        )
        self.single_btn.pack(side="left", padx=(self._px(6), 0))
        self._reg_text(self.single_btn, "text", "仅当前帧")
        self.reset_btn = ttk.Button(
            controls, text=t("重置范围"), style="Timeline.TButton", command=self.reset_range, takefocus=False
        )
        self.reset_btn.pack(side="left", padx=(self._px(6), 0))
        self._reg_text(self.reset_btn, "text", "重置范围")
        ttk.Label(controls, textvariable=self.timeline_range_var, style="FieldValue.TLabel").pack(side="right")

        self.timeline_canvas = tk.Canvas(
            body,
            height=self._px(106),
            bg=TIMELINE_BG,
            highlightthickness=1,
            highlightbackground=BORDER,
            bd=0,
            takefocus=1,
            cursor="hand2",
        )
        self.timeline_canvas.grid(row=2, column=0, sticky="ew")
        self.timeline_canvas.bind("<Configure>", self._on_timeline_configure)
        self.timeline_canvas.bind("<Button-1>", self._on_timeline_press)
        self.timeline_canvas.bind("<B1-Motion>", self._on_timeline_motion)
        self.timeline_canvas.bind("<ButtonRelease-1>", self._on_timeline_release)
        self.timeline_canvas.bind("<Motion>", self._on_timeline_hover)
        self.timeline_canvas.bind("<Leave>", lambda _e: self.timeline_canvas.configure(cursor="hand2"))
        self.timeline_canvas.bind("<MouseWheel>", self._on_timeline_wheel)

        timeline_hint = ttk.Label(
            body,
            text=t("拖动胶片条选帧 · 拖动两端手柄裁剪范围 · ←/→ 逐帧（Shift 跳 10 帧）· 空格播放 · I / O 设入点 / 出点 · R 重置"),
            style="CardHint.TLabel",
            justify="left",
        )
        timeline_hint.grid(row=3, column=0, sticky="w", pady=(self._px(6), 0))
        self._reg_text(
            timeline_hint,
            "text",
            "拖动胶片条选帧 · 拖动两端手柄裁剪范围 · ←/→ 逐帧（Shift 跳 10 帧）· 空格播放 · I / O 设入点 / 出点 · R 重置",
        )

        card.grid_remove()

    def _build_status_bar(self) -> None:
        bar = tk.Frame(self.root, bg=PANEL)
        bar.grid(row=2, column=0, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)
        tk.Frame(bar, bg=BORDER, height=1).grid(row=0, column=0, sticky="ew")
        inner = tk.Frame(bar, bg=PANEL)
        inner.grid(row=1, column=0, sticky="ew", padx=self._px(24), pady=self._px(9))
        inner.grid_columnconfigure(0, weight=1)
        self.status_label = ttk.Label(inner, textvariable=self.status_var, style="Status.TLabel", anchor="w")
        self.status_label.grid(row=0, column=0, sticky="w")
        self.counter_label = ttk.Label(inner, textvariable=self.counter_var, style="Counter.TLabel", anchor="e")
        self.counter_label.grid(row=0, column=1, sticky="e", padx=(self._px(16), 0))

    # ------------------------------------------------------------------
    # Bindings
    # ------------------------------------------------------------------

    def _bind_events(self) -> None:
        self.root.bind_all("<Escape>", self._on_escape, add="+")
        self.charset_var.trace_add("write", lambda *_: self._schedule_preview())
        # Timeline shortcuts (ignored while a text field, slider or button has focus).
        for sequence, action in (
            ("<Left>", "prev"),
            ("<Right>", "next"),
            ("<Home>", "home"),
            ("<End>", "end"),
            ("<space>", "play"),
            ("<KeyPress-i>", "in"),
            ("<KeyPress-o>", "out"),
            ("<KeyPress-r>", "reset"),
        ):
            self.root.bind(sequence, lambda event, act=action: self._on_timeline_key(event, act), add="+")

    # ------------------------------------------------------------------
    # Slider callbacks
    # ------------------------------------------------------------------

    def _on_brightness(self, value: str) -> None:
        self.brightness_text.set(f"{int(round(float(value))):+d}")
        self._schedule_preview()

    def _on_contrast(self, value: str) -> None:
        self.contrast_text.set(f"{int(round(float(value)))}%")
        self._schedule_preview()

    def _on_width(self, value: str) -> None:
        self.width_text.set(t("{n} 列", n=int(round(float(value)))))
        self._schedule_preview()

    def _on_quality(self, value: str) -> None:
        self.quality_text.set(str(int(round(float(value)))))

    # ------------------------------------------------------------------
    # Export options
    # ------------------------------------------------------------------

    def _on_format_changed(self, _event=None) -> None:
        if self._exporting:
            return
        fmt = self.format_var.get()
        self.format_hint_var.set(self._format_hint(fmt))
        self._update_quality_state()
        if self._path_auto:
            self._set_auto_output_path()
        self._set_status_t("输出格式：{fmt}（{ext}）", "muted", fmt=fmt, ext=FORMAT_EXTENSIONS.get(fmt, ""))

    def _input_has_audio(self) -> Optional[bool]:
        """True/False for the loaded input's audio track, None when unknown."""
        if self._preview_data is None:
            return None
        info = self._preview_data.info
        if info.kind != "video":
            return False
        return info.has_audio

    def _keep_audio_available(self) -> bool:
        """Whether the loaded input is a video that may carry an audio track."""
        if self._preview_data is None:
            return False
        return self._input_has_audio() is not False

    def _on_keep_audio_toggled(self) -> None:
        if self._exporting:
            return
        self._update_quality_state()
        if self.format_var.get() == "MP4":
            if self.keep_audio_var.get():
                self._set_status_t("MP4 将保留原声（音频编码为 AAC）。", "info")
            else:
                self._set_status_t("已关闭“保留原声”，MP4 将输出无声视频。", "info")

    def _on_crf_changed(self, _event=None) -> None:
        if self._exporting:
            return
        if self.format_var.get() == "MP4":
            self._set_status_t(
                "MP4 视频质量：CRF {crf}（越小画质越高、文件越大）。", "info", crf=self.crf_var.get()
            )

    def _on_python_color_toggled(self) -> None:
        if self._exporting or self.format_var.get() != "Python Script":
            return
        if self.python_color_var.get():
            self._set_status_t(
                "Python 脚本默认输出 24 位彩色字符（窗口与终端均生效，运行时可用 --no-color 关闭）。", "info"
            )
        else:
            self._set_status_t(
                "已关闭“彩色输出”：Python 脚本默认只输出无色字符（运行时可用 --color 开启）。", "info"
            )

    def _on_python_loop_toggled(self) -> None:
        if self._exporting or self.format_var.get() != "Python Script":
            return
        if self.python_loop_var.get():
            self._set_status_t("Python 脚本默认循环播放（运行时可用 --once 只播放一次）。", "info")
        else:
            self._set_status_t("Python 脚本默认播放一次（运行时可用 --loop 循环播放）。", "info")

    def _on_python_window_toggled(self) -> None:
        if self._exporting or self.format_var.get() != "Python Script":
            return
        if self.python_window_var.get():
            self._set_status_t(
                "Python 脚本默认弹出 Tk 窗口播放（Esc 关闭、空格暂停、F11 全屏）；运行时可用 --term 改用终端。",
                "info",
            )
        else:
            self._set_status_t(
                "已关闭“窗口播放”：Python 脚本默认在终端播放（运行时可用 --window 打开 Tk 窗口）。",
                "info",
            )

    def _on_color_mode_changed(self) -> None:
        mono = self.color_mode_var.get() == "mono"
        self.color_mode_hint.configure(text=t("白字黑底 · 仅靠密度") if mono else t("字形取原图颜色"))
        if mono:
            self._set_status_t("已切换为黑白输出：所有字形为白色，明暗只由字符密度表现（适合经典字符画）。", "info")
        else:
            self._set_status_t("已切换为彩色输出：字形颜色取原图像素颜色。", "info")
        self._update_quality_state()
        self._schedule_preview()

    # -- background removal (solid or textured border colour) ---------------

    def _on_remove_bg_toggled(self) -> None:
        if str(self.remove_bg_check.cget("state")) == "disabled":
            return
        self._remove_bg_pref = bool(self.remove_bg_var.get())
        self._update_background_state()
        if not self._remove_bg_pref:
            self._set_status_t("已关闭背景移除：保留原始背景（以字符形式显示）。", "info")
        else:
            self._set_status_t("已开启背景移除：与四周背景色相近的区域替换为黑色空格，只保留主体字符。", "info")
        self._schedule_preview()

    def _update_background_state(self, frame: Optional[ASCIIFrame] = None) -> None:
        """Enable / tick the background checkbox for the current preview frame."""
        self._update_erase_state()
        frame = frame if frame is not None else self._current_frame
        if frame is None:
            self._apply_background_widgets(
                t("加载输入文件后检测四周是否有大范围同色背景"), False, "disabled"
            )
            return
        info = frame.background_info
        if info is None:
            self._apply_background_widgets(
                t("未检测到四周同色背景（边缘颜色不统一，保持原样）"), False, "disabled"
            )
            return
        remove = bool(self._remove_bg_pref)
        state = "disabled" if self._exporting else "normal"
        red, green, blue = info.color
        kind = t("渐变/纹理背景") if info.textured else t("纯色背景")
        percent = f"{info.border_fraction * 100:.0f}"
        if remove:
            hint = t(
                "检测到{kind} rgb({r},{g},{b})（占边缘 {percent}%），已替换为黑色空格",
                kind=kind, r=red, g=green, b=blue, percent=percent,
            )
        else:
            hint = t(
                "检测到{kind} rgb({r},{g},{b})（占边缘 {percent}%），当前未移除",
                kind=kind, r=red, g=green, b=blue, percent=percent,
            )
        self._apply_background_widgets(hint, remove, state)

    def _apply_background_widgets(self, hint: str, checked: bool, state: str) -> None:
        """Push the background checkbox state to Tk only when it changed.

        Reconfiguring ttk widgets and text variables on every playback frame
        triggers a full sidebar re-layout each time, which stalls the Tk event
        loop (and therefore the preview) even though the state is identical.
        """
        key = (hint, checked, state)
        if key == self._bg_widget_key:
            return
        self._bg_widget_key = key
        self.background_hint_var.set(hint)
        self.remove_bg_var.set(checked)
        self.remove_bg_check.configure(state=state)

    # -- manual erase: box selection + colour picker -------------------------

    def _update_erase_state(self) -> None:
        """Sync the erase tool toggles, buttons, hint and preview cursor."""
        if not hasattr(self, "erase_rect_check"):
            return
        has_file = self._current_frame is not None and self._preview_data is not None
        has_rules = bool(self._erase_rects or self._erase_colors)
        if not has_file:
            self._erase_tool = None
            self._erase_drag = None
        tool_state = "normal" if (has_file and not self._exporting) else "disabled"
        rect_checked = self._erase_tool == "rect"
        color_checked = self._erase_tool == "color"
        action_state = "normal" if (has_file and has_rules and not self._exporting) else "disabled"
        if not has_file:
            hint = t("加载文件后可在预览上框选区域或取色，把不需要的部分变成黑色空格")
        elif not has_rules:
            hint = t(
                "框选清除：在预览上拖动框选；取色清除：在预览上点击颜色。清除只作用于所选区域或颜色，可随时撤销。"
            )
        else:
            hint = t(
                "已手动清除 {rects} 个区域、{colors} 种颜色：预览、时间线与导出同步生效，原文件不会被修改。",
                rects=len(self._erase_rects),
                colors=len(self._erase_colors),
            )
        cursor = "crosshair" if (self._erase_tool is not None and self._preview_mode == "text" and has_file) else "arrow"
        # Skip redundant Tk updates (they force a sidebar re-layout per frame).
        key = (tool_state, action_state, rect_checked, color_checked, hint, cursor)
        if key == self._erase_widget_key:
            return
        self._erase_widget_key = key
        self.erase_rect_check.configure(state=tool_state)
        self.erase_color_check.configure(state=tool_state)
        self.erase_rect_var.set(rect_checked)
        self.erase_color_var.set(color_checked)
        self.erase_undo_btn.configure(state=action_state)
        self.erase_clear_btn.configure(state=action_state)
        self.erase_hint_var.set(hint)
        try:
            self.preview_text.configure(cursor=cursor)
        except tk.TclError:
            pass

    def _on_erase_rect_toggled(self) -> None:
        if str(self.erase_rect_check.cget("state")) == "disabled":
            self.erase_rect_var.set(self._erase_tool == "rect")
            return
        self._set_erase_tool("rect" if self.erase_rect_var.get() else None)

    def _on_erase_color_toggled(self) -> None:
        if str(self.erase_color_check.cget("state")) == "disabled":
            self.erase_color_var.set(self._erase_tool == "color")
            return
        self._set_erase_tool("color" if self.erase_color_var.get() else None)

    def _deactivate_erase_tool(self) -> None:
        """Turn the erase tool off without touching the status bar."""
        if self._erase_tool is None and self._erase_drag is None:
            return
        self._erase_tool = None
        self._erase_drag = None
        self._clear_erase_selection()
        self._update_erase_state()

    def _set_erase_tool(self, tool: Optional[str]) -> None:
        if tool is not None and (
            self._current_frame is None or self._preview_data is None or self._exporting
        ):
            tool = None
        if tool == self._erase_tool and self._erase_drag is None:
            self._update_erase_state()
            return
        self._erase_tool = None
        self._erase_drag = None
        self._clear_erase_selection()
        if tool is not None:
            if self._playing:
                self._stop_playback()
            if self._preview_mode != "text":
                self._show_preview_mode("text")
                if self._current_frame is not None:
                    self._render_preview_text(self._current_frame)
                    self._apply_preview_zoom(self._current_frame)
            self._erase_tool = tool
        self._update_erase_state()
        if tool == "rect":
            self._set_status_t("框选清除：在预览画面上按住并拖动选择要清除的区域（Esc 取消）。", "info")
        elif tool == "color":
            self._set_status_t(
                "取色清除：在预览画面上点击要清除的颜色，所有相近颜色的字符格会一起清除（Esc 取消）。", "info"
            )
        else:
            self._set_status_t("已退出手动清除模式。", "info")

    def _preview_cell_at(self, x: int, y: int) -> Optional[tuple[int, int]]:
        """Map preview-text pixel coordinates to a (row, col) ASCII cell.

        ``Text.index("@x,y")`` misreports columns that are scrolled off to the
        left of a centred line (it returns column 0 for the hidden part), so
        the column is computed from the display line geometry instead.
        """
        frame = self._current_frame
        if frame is None or self._preview_mode != "text":
            return None
        widget = self.preview_text
        try:
            index = widget.index(f"@{int(x)},{int(y)}")
        except tk.TclError:
            return None
        line_text, _, char_text = index.partition(".")
        try:
            line = int(line_text)
            fallback_col = int(char_text)
        except ValueError:
            return None
        row = max(0, min(frame.rows - 1, line - 1))
        info = widget.dlineinfo(f"{line}.0")
        if info is not None and frame.cols > 0:
            line_x, _line_y, line_w, _line_h, _baseline = info
            cell_w = float(line_w) / float(frame.cols)
            if cell_w > 0.0:
                col = int(math.floor((float(x) - float(line_x)) / cell_w))
            else:
                col = fallback_col
        else:
            col = fallback_col
        col = max(0, min(frame.cols - 1, col))
        return row, col

    def _clear_erase_selection(self) -> None:
        try:
            self.preview_text.tag_remove("erase_sel", "1.0", "end")
        except tk.TclError:
            pass

    def _paint_erase_selection(self) -> None:
        widget = self.preview_text
        self._clear_erase_selection()
        drag = self._erase_drag
        if drag is None:
            return
        r0, c0, r1, c1 = drag
        r0, r1 = sorted((r0, r1))
        c0, c1 = sorted((c0, c1))
        state = str(widget.cget("state"))
        try:
            if state != "normal":
                widget.configure(state="normal")
            for row in range(r0, r1 + 1):
                widget.tag_add("erase_sel", f"{row + 1}.{c0}", f"{row + 1}.{c1 + 1}")
        except tk.TclError:
            pass
        finally:
            if state != "normal":
                try:
                    widget.configure(state="disabled")
                except tk.TclError:
                    pass

    def _on_preview_press(self, event):
        if self._erase_tool is None or self._preview_mode != "text":
            return None
        cell = self._preview_cell_at(event.x, event.y)
        if cell is None:
            return None
        row, col = cell
        if self._erase_tool == "color":
            self._pick_erase_color(row, col)
            return "break"
        self._erase_drag = (row, col, row, col)
        self._paint_erase_selection()
        return "break"

    def _on_preview_drag(self, event):
        if self._erase_tool != "rect" or self._erase_drag is None:
            return None
        cell = self._preview_cell_at(event.x, event.y)
        if cell is None:
            return "break"
        r0, c0, _r1, _c1 = self._erase_drag
        self._erase_drag = (r0, c0, cell[0], cell[1])
        self._paint_erase_selection()
        return "break"

    def _on_preview_release(self, event):
        if self._erase_tool != "rect" or self._erase_drag is None:
            return None
        r0, c0, r1, c1 = self._erase_drag
        cell = self._preview_cell_at(event.x, event.y)
        if cell is not None:
            r1, c1 = cell
        self._erase_drag = None
        self._clear_erase_selection()
        r0, r1 = sorted((r0, r1))
        c0, c1 = sorted((c0, c1))
        self._apply_erase_rect(r0, c0, r1, c1)
        return "break"

    def _apply_erase_rect(self, r0: int, c0: int, r1: int, c1: int) -> None:
        frame = self._current_frame
        if frame is None or self._exporting:
            return
        rows, cols = max(1, frame.rows), max(1, frame.cols)
        r0 = max(0, min(rows - 1, int(r0)))
        r1 = max(0, min(rows - 1, int(r1)))
        c0 = max(0, min(cols - 1, int(c0)))
        c1 = max(0, min(cols - 1, int(c1)))
        if r1 < r0:
            r0, r1 = r1, r0
        if c1 < c0:
            c0, c1 = c1, c0
        rect = (c0 / cols, r0 / rows, (c1 + 1) / cols, (r1 + 1) / rows)
        if rect not in self._erase_rects:
            self._erase_rects.append(rect)
            self._erase_history.append(("rect", rect))
        cells = (r1 - r0 + 1) * (c1 - c0 + 1)
        self._set_status_t(
            "已清除框选区域：第 {r0}–{r1} 行、第 {c0}–{c1} 列（共 {cells} 格），仅这些格子变为黑色空格。",
            "success",
            r0=r0 + 1,
            r1=r1 + 1,
            c0=c0 + 1,
            c1=c1 + 1,
            cells=cells,
        )
        self._on_erase_changed()

    def _pick_erase_color(self, row: int, col: int) -> None:
        frame = self._current_frame
        if frame is None or self._exporting:
            return
        rgb: Optional[tuple[int, int, int]] = None
        source = frame.source_rgb
        if source is not None and 0 <= row < source.shape[0] and 0 <= col < source.shape[1]:
            rgb = (int(source[row, col, 0]), int(source[row, col, 1]), int(source[row, col, 2]))
        elif 0 <= row < frame.rows and 0 <= col < frame.cols:
            rgb = (
                int(frame.colors[row, col, 0]),
                int(frame.colors[row, col, 1]),
                int(frame.colors[row, col, 2]),
            )
        if rgb is None:
            return
        red, green, blue = rgb
        if rgb in self._erase_colors:
            self._set_status_t(
                "该颜色已在清除列表中：rgb({r},{g},{b})，无需重复添加。",
                "info",
                r=red,
                g=green,
                b=blue,
            )
            return
        self._erase_colors.append(rgb)
        self._erase_history.append(("color", rgb))
        count = int(erase_color_mask(source, [rgb]).sum()) if source is not None else 0
        self._set_status_t(
            "已清除颜色 rgb({r},{g},{b})：画面中 {count} 个相近颜色的字符格一起变为黑色空格。",
            "success",
            r=red,
            g=green,
            b=blue,
            count=count,
        )
        self._on_erase_changed()

    def _on_erase_changed(self) -> None:
        """Re-render preview + filmstrip after an erase rule was added or removed."""
        self._update_erase_state()
        self._schedule_preview()

    def undo_erase(self) -> None:
        if self._exporting:
            return
        if not self._erase_history:
            self._set_status_t("没有可撤销的手动清除。", "warning")
            return
        kind, value = self._erase_history.pop()
        target = self._erase_rects if kind == "rect" else self._erase_colors
        try:
            target.remove(value)
        except ValueError:
            pass
        self._set_status_t("已撤销上一次手动清除，画面已恢复该部分。", "info")
        self._on_erase_changed()

    def clear_erase(self) -> None:
        if self._exporting:
            return
        if not self._erase_rects and not self._erase_colors:
            self._set_status_t("没有手动清除可清空。", "warning")
            return
        self._erase_rects.clear()
        self._erase_colors.clear()
        self._erase_history.clear()
        self._set_status_t("已清空全部手动清除，画面恢复为自动处理结果。", "info")
        self._on_erase_changed()

    def _update_python_estimate(self) -> None:
        """Show the estimated Python script size before exporting."""
        if self.format_var.get() != "Python Script":
            return
        if self._preview_data is None or self._current_frame is None:
            self.python_size_var.set(t("预计文件大小：加载输入文件后可用"))
            return
        data = self._preview_data
        frames = max(1, int(data.total_frames))
        if self._timeline_active:
            frames = max(1, self._selected_count())
        fps = float(data.info.fps) if data.info.kind == "video" else 0.0
        try:
            size = estimate_script_size(
                self._current_frame, frames, fps, charset=self.charset_var.get()
            )
        except Exception:
            self.python_size_var.set(t("预计文件大小：暂无法估算"))
            return
        self.python_size_var.set(
            t(
                "预计文件大小：约 {size}（{frames} 帧，按当前预览帧估算；重复帧去重后可能更小）",
                size=human_size(size), frames=frames,
            )
        )

    def _update_quality_state(self) -> None:
        """Show/enable the option widgets that belong to the selected format."""
        fmt = self.format_var.get()
        is_jpeg = fmt == "JPEG"
        is_mp4 = fmt == "MP4"
        is_python = fmt == "Python Script"

        # JPEG quality
        if is_jpeg:
            self.quality_box.grid()
        else:
            self.quality_box.grid_remove()
        self.quality_scale.configure(state="normal" if (is_jpeg and not self._exporting) else "disabled")

        # MP4 options: keep-audio checkbox + CRF dropdown
        if is_mp4:
            self.mp4_box.grid()
        else:
            self.mp4_box.grid_remove()
        audio_available = self._keep_audio_available()
        has_audio = self._input_has_audio()
        if not audio_available:
            self.keep_audio_var.set(False)
        self.keep_audio_check.configure(
            state="normal" if (audio_available and not self._exporting) else "disabled"
        )
        self.crf_combo.configure(state="disabled" if self._exporting else "readonly")

        if self._preview_data is None:
            hint = t("加载输入文件后可用")
        elif has_audio is False:
            if self._preview_data.info.kind == "image":
                hint = t("静态图片无音轨，输出无声 MP4")
            else:
                hint = t("输入无音轨，已禁用（输出无声 MP4）")
        elif has_audio is True:
            hint = t("检测到音轨，保留原声") if self.keep_audio_var.get() else t("已关闭：输出无声 MP4")
        else:
            hint = t("音轨未知，导出时由 FFmpeg 检测")
        self.keep_audio_hint_var.set(hint)

        # Python script options: colour / loop / window defaults + estimated size
        if is_python:
            self.python_box.grid()
        else:
            self.python_box.grid_remove()
        py_state = "disabled" if self._exporting else "normal"
        mono = self.color_mode_var.get() == "mono"
        # Monochrome frames carry white glyphs only, so the colour switch is moot.
        self.python_color_check.configure(state="disabled" if (self._exporting or mono) else "normal")
        self.python_loop_check.configure(state=py_state)
        self.python_window_check.configure(state=py_state)
        self._update_python_estimate()
        self._update_background_state()

    def _set_auto_output_path(self) -> None:
        if self._current_path is None:
            return
        ext = FORMAT_EXTENSIONS.get(self.format_var.get(), ".png")
        target = self._current_path.with_name(f"{self._current_path.stem}_ascii{ext}")
        self._setting_path = True
        try:
            self.export_path_var.set(str(target))
        finally:
            self._setting_path = False
        self._path_auto = True

    def _on_export_path_changed(self, *_args) -> None:
        if self._setting_path:
            return
        self._path_auto = False

    def browse_output(self) -> None:
        if self._exporting:
            return
        fmt = self.format_var.get()
        ext = FORMAT_EXTENSIONS.get(fmt, ".png")
        current_text = self.export_path_var.get().strip()
        if current_text:
            initial = Path(current_text)
            initial_dir = str(initial.parent) if initial.parent.exists() else (
                str(self._current_path.parent) if self._current_path else str(Path.home())
            )
            initial_file = initial.name
        elif self._current_path:
            initial_dir = str(self._current_path.parent)
            initial_file = f"{self._current_path.stem}_ascii{ext}"
        else:
            initial_dir = str(Path.home())
            initial_file = f"ascii_output{ext}"
        selected = filedialog.asksaveasfilename(
            parent=self.root,
            title=t("选择导出路径"),
            initialdir=initial_dir,
            initialfile=initial_file,
            defaultextension=ext,
            filetypes=[(t("{fmt} 文件", fmt=fmt), f"*{ext}"), (t("所有文件"), "*.*")],
        )
        if selected:
            self._setting_path = True
            try:
                self.export_path_var.set(selected)
            finally:
                self._setting_path = False
            self._path_auto = False
            self._set_status_t("导出路径已设置为：{path}", "info", path=selected)

    # ------------------------------------------------------------------
    # Status helpers
    # ------------------------------------------------------------------

    def _set_status(
        self,
        message: str,
        kind: str = "info",
        *,
        source: Optional[str] = None,
        kwargs: Optional[dict] = None,
    ) -> None:
        self.status_var.set(message)
        self._status_kind = kind
        self._status_source = (source, dict(kwargs or {})) if source is not None else None
        self._status_range = False
        self.status_label.configure(foreground=STATUS_COLORS.get(kind, TEXT))

    def _set_status_t(self, source: str, kind: str = "info", **kwargs) -> None:
        """Show a translated status message and remember its key for live switching."""
        self._set_status(t(source, **kwargs), kind, source=source, kwargs=kwargs)

    def _set_range_status(self) -> None:
        """Status-bar message describing the selected frame range."""
        self._set_status(self._range_status_text(), "info")
        self._status_range = True

    # ------------------------------------------------------------------
    # File loading / preview
    # ------------------------------------------------------------------

    def choose_file(self) -> None:
        initial_dir = str(self._current_path.parent) if self._current_path else str(Path.home())
        patterns = " ".join(f"*{ext}" for ext in sorted(IMAGE_EXTENSIONS | VIDEO_EXTENSIONS))
        image_patterns = " ".join(f"*{ext}" for ext in sorted(IMAGE_EXTENSIONS))
        video_patterns = " ".join(f"*{ext}" for ext in sorted(VIDEO_EXTENSIONS))
        path = filedialog.askopenfilename(
            parent=self.root,
            title=t("选择图片或视频文件"),
            initialdir=initial_dir,
            filetypes=[
                (t("所有支持的格式"), patterns),
                (t("图片 (PNG / JPG / JPEG / WEBP / BMP / GIF)"), image_patterns),
                (t("视频 (MP4 / MKV / AVI / MOV / WebM)"), video_patterns),
                (t("所有文件"), "*.*"),
            ],
        )
        if path:
            self.load_file(path)

    def load_file(self, path: str | os.PathLike[str]) -> bool:
        path_obj = Path(path)
        try:
            media_kind(path_obj)
        except Exception as exc:
            detail = localize_runtime(str(exc))
            messagebox.showerror(t("无法打开文件"), detail, parent=self.root)
            self._set_status(detail, "error")
            return False

        try:
            settings = self._read_settings()
        except ValueError as exc:
            detail = localize_runtime(str(exc))
            messagebox.showerror(t("参数无效"), detail, parent=self.root)
            self._set_status(detail, "error")
            return False

        self._cancel_preview_job()
        self._stop_playback()
        self._timeline_active = False
        self._set_status_t("正在读取 {name} …", "info", name=path_obj.name)
        self.root.configure(cursor="watch")
        self.root.update_idletasks()
        try:
            data = load_preview(path_obj, settings)
        except Exception as exc:
            self.root.configure(cursor="")
            detail = localize_runtime(str(exc))
            self._set_status_t("打开失败：{detail}", "error", detail=detail)
            messagebox.showerror(t("无法打开文件"), detail, parent=self.root)
            return False
        self.root.configure(cursor="")

        previous = self._preview_data
        self._current_path = path_obj
        self._preview_data = data
        if previous is not None and previous is not data and previous.grabber is not None:
            previous.grabber.close()
        self._preview_invalid = False
        self.file_var.set(str(path_obj.resolve()))
        # Manual erases belong to the previous picture: never leak them into
        # another file (the source file itself was never modified).
        self._erase_rects.clear()
        self._erase_colors.clear()
        self._erase_history.clear()
        self._deactivate_erase_tool()
        self.root.after_idle(lambda: self.file_entry.xview_moveto(1.0))
        self._path_auto = True
        self._set_auto_output_path()
        # "保留原声" defaults to checked for videos that can carry audio and is
        # disabled automatically when the input has no audio track (or is an image).
        self.keep_audio_var.set(data.info.kind == "video" and data.info.has_audio is not False)
        self._current_frame = None  # never estimate from the previous file's frame
        self._setup_timeline_for(data)
        self._update_file_info(data, path_obj)
        self._update_quality_state()
        self._refresh_preview_now()

        self.counter_var.set(self._preview_counter_text())
        self._refresh_file_status()
        return True

    def _refresh_file_status(self) -> None:
        """Status-bar message describing the loaded file (notes first, then 'loaded')."""
        data = self._preview_data
        if data is None or self._current_path is None:
            return
        if data.notes:
            # Surface the most actionable notice first: truncation > VFR > no audio.
            if data.truncated:
                notice = next((note for note in data.notes if "帧数上限" in note), data.notes[-1])
                self._set_status(localize_runtime(notice), "warning")
            elif data.info.is_vfr:
                notice = next((note for note in data.notes if "可变帧率" in note), data.notes[0])
                self._set_status(localize_runtime(notice), "warning")
            elif data.info.has_audio is False:
                notice = next((note for note in data.notes if "没有音轨" in note), data.notes[0])
                self._set_status(localize_runtime(notice), "info")
            else:
                self._set_status(localize_runtime(data.notes[0]), "info")
        else:
            self._set_status_t(
                "已加载 {name} · 后端 {backend}",
                "success",
                name=self._current_path.name,
                backend=localize_runtime(data.info.backend),
            )

    def _update_file_info(self, data: PreviewData, path: Path) -> None:
        info = data.info
        lines = [f"{path.name}"]
        if info.kind == "image":
            lines.append(f"{info.width}×{info.height} · {t('静态图片 · Pillow 读取')}")
        else:
            if info.frame_count > 0:
                frame_text = t("约 {n} 帧", n=info.frame_count)
            else:
                frame_text = t("帧数未知")
            if data.truncated:
                frame_text += t("（超过上限，仅处理前 {n} 帧）", n=data.total_frames)
            if info.has_audio is True:
                audio_text = t("有音轨（MP4 可保留原声）")
            elif info.has_audio is False:
                audio_text = t("无音轨")
            else:
                audio_text = t("音轨未知（MP4 导出时由 FFmpeg 检测）")
            duration_text = f"{info.duration:.2f} s" if info.duration > 0 else t("时长未知")
            lines.append(f"{info.width}×{info.height} · {info.fps:.2f} fps · {duration_text} · {frame_text}")
            lines.append(t("后端：{backend} · {audio}", backend=localize_runtime(info.backend), audio=audio_text))
        for note in data.notes:
            lines.append(t("提示：{note}", note=localize_runtime(note)))
        self.file_info_var.set("\n".join(lines))

    def _read_settings(self) -> ConversionSettings:
        try:
            crf = int(str(self.crf_var.get()).strip())
        except (TypeError, ValueError) as exc:
            raise ValueError(t("视频质量（CRF）必须是整数。")) from exc
        monochrome = self.color_mode_var.get() == "mono"
        trim_start, trim_end = (0, None)
        if self._timeline_active and self._preview_data is not None:
            start, end = self._selected_range()
            trim_start, trim_end = start, end
        return ConversionSettings(
            charset=self.charset_var.get(),
            width=int(round(float(self.width_var.get()))),
            brightness=float(self.brightness_var.get()) / 100.0,
            contrast=float(self.contrast_var.get()) / 100.0,
            jpeg_quality=int(round(float(self.quality_var.get()))),
            max_frames=DEFAULT_MAX_FRAMES,
            keep_audio=bool(self.keep_audio_var.get()) and self._keep_audio_available(),
            crf=crf,
            python_color=bool(self.python_color_var.get()) and not monochrome,
            python_loop=bool(self.python_loop_var.get()),
            python_window=bool(self.python_window_var.get()),
            monochrome=monochrome,
            trim_start=trim_start,
            trim_end=trim_end,
            remove_background=bool(self._remove_bg_pref),
            erase_rects=tuple(self._erase_rects),
            erase_colors=tuple(self._erase_colors),
        ).validated()

    def _cancel_preview_job(self) -> None:
        if self._preview_job is not None:
            try:
                self.root.after_cancel(self._preview_job)
            except tk.TclError:
                pass
            self._preview_job = None

    def _schedule_preview(self, delay_ms: int = 130) -> None:
        self._cancel_preview_job()
        if self._preview_data is None:
            return
        self._preview_job = self.root.after(delay_ms, self._refresh_preview_now)
        if self._timeline_active:
            self._schedule_filmstrip(480)

    def _refresh_preview_now(self) -> None:
        self._preview_job = None
        if self._preview_data is None:
            return
        try:
            settings = self._read_settings()
        except ValueError as exc:
            self._preview_invalid = True
            self._set_status(localize_runtime(str(exc)), "error")
            return
        try:
            frame = self._preview_data.make_frame(settings, self._playhead)
        except Exception as exc:
            self._preview_invalid = True
            self._set_status_t("预览失败：{detail}", "error", detail=localize_runtime(str(exc)))
            return
        self._current_frame = frame
        if self._playing:
            # Playback keeps the fast bitmap preview; an idle settings change
            # returns to the selectable text preview.
            self._show_preview_mode("image")
            self._show_preview_image(frame, settings.charset)
        else:
            if self._preview_mode == "image":
                self._show_preview_mode("text")
            self._render_preview_text(frame)
        self._update_background_state(frame)
        self._apply_preview_zoom(frame)
        self._update_python_estimate()
        self._update_play_render_ctx()
        self.preview_meta_var.set(self._preview_meta_text(frame, self._playhead))
        if self._preview_invalid:
            self._preview_invalid = False
            self._set_status_t("预览已更新 · {cols}×{rows} 字符", "info", cols=frame.cols, rows=frame.rows)

    def _render_preview_text(self, frame: ASCIIFrame) -> None:
        runs_by_row = frame_color_runs(frame, levels=16)
        widget = self.preview_text
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        for row_index, runs in enumerate(runs_by_row):
            for red, green, blue, text in runs:
                tag = f"rgb_{red:02x}{green:02x}{blue:02x}"
                widget.tag_configure(tag, foreground=f"#{red:02x}{green:02x}{blue:02x}")
                widget.insert("end", text, (tag, "frame"))
            if row_index != len(runs_by_row) - 1:
                widget.insert("end", "\n", ("frame",))
        widget.configure(state="disabled")
        widget.xview_moveto(0.0)
        widget.yview_moveto(0.0)
        self._schedule_scrollbar_update()

    def _schedule_scrollbar_update(self) -> None:
        """Coalesce preview scrollbar refreshes into one idle callback (cancellable)."""
        if self._scrollbars_job is not None:
            try:
                self.root.after_cancel(self._scrollbars_job)
            except tk.TclError:
                pass
            self._scrollbars_job = None
        try:
            self._scrollbars_job = self.root.after_idle(self._update_preview_scrollbars)
        except tk.TclError:
            self._scrollbars_job = None

    def _update_preview_scrollbars(self) -> None:
        """Show preview scrollbars only when the current ASCII frame overflows."""
        self._scrollbars_job = None
        if self._preview_mode != "text":
            return
        try:
            y_first, y_last = self.preview_text.yview()
            x_first, x_last = self.preview_text.xview()
        except tk.TclError:
            return
        need_v = not (y_first <= 0.0 and y_last >= 0.999)
        need_h = not (x_first <= 0.0 and x_last >= 0.999)
        if need_v:
            self.preview_vbar.grid()
        else:
            self.preview_vbar.grid_remove()
        if need_h:
            self.preview_hbar.grid()
        else:
            self.preview_hbar.grid_remove()

    def _show_placeholder(self) -> None:
        self._show_preview_mode("text")
        self._current_frame = None
        self._update_background_state(None)
        self.preview_text.configure(font=self._font(PREVIEW_BASE_FONT_PX, mono=True))
        widget = self.preview_text
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        lines = [
            ("ASCII  PREVIEW\n\n", "placeholder_accent"),
            (t("从左侧选择图片或视频文件开始预览\n\n"), "placeholder"),
            (t("图片：PNG / JPG / JPEG / WEBP / BMP / GIF\n"), "placeholder"),
            (t("视频：MP4 / MKV / AVI / MOV / WebM\n\n"), "placeholder"),
            (t("调整字符集、亮度、对比度与宽度，预览会实时刷新。\n"), "placeholder"),
            (t("全屏显示中：Esc 停止预览播放，Alt+F4 或右上角“退出”关闭程序。\n"), "placeholder"),
        ]
        for text, tag in lines:
            widget.insert("end", text, (tag,))
        widget.configure(state="disabled")
        self._schedule_scrollbar_update()

    # ------------------------------------------------------------------
    # Timeline: ASCII filmstrip, playhead, in/out range, playback
    # ------------------------------------------------------------------

    TIMELINE_PAD_X = 10

    def _last_frame(self) -> int:
        if self._preview_data is None:
            return 0
        return max(0, int(self._preview_data.total_frames) - 1)

    def _timeline_geometry(self) -> dict:
        """Geometry of the filmstrip canvas (recomputed from its current size)."""
        canvas = self.timeline_canvas
        width = max(1, canvas.winfo_width())
        height = max(1, canvas.winfo_height())
        pad = self._px(self.TIMELINE_PAD_X)
        top = self._px(16)
        bottom = max(top + 16, height - self._px(20))
        strip_h = bottom - top
        aspect = 1.0
        if self._preview_data is not None and self._preview_data.info.height > 0:
            aspect = self._preview_data.info.width / float(self._preview_data.info.height)
        tile_w = int(round(strip_h * aspect))
        tile_w = max(self._px(36), min(self._px(140), tile_w))
        last = self._last_frame()
        gap = self._px(3)
        n = 1
        if last > 0:
            n = int((width - 2 * pad) // (tile_w + gap)) + 1
            n = max(2, min(last + 1, n, 24))
        if n == 1:
            ax0 = ax1 = width / 2.0
            centers = [width / 2.0]
            frames = [0]
        else:
            ax0 = pad + tile_w / 2.0
            ax1 = max(ax0 + 1.0, width - pad - tile_w / 2.0)
            centers = [ax0 + i * (ax1 - ax0) / (n - 1) for i in range(n)]
            frames = [int(round(i * last / (n - 1))) for i in range(n)]
        return {
            "width": width,
            "height": height,
            "pad": pad,
            "top": top,
            "bottom": bottom,
            "strip_h": strip_h,
            "tile_w": tile_w,
            "axis": (ax0, ax1),
            "centers": centers,
            "frames": frames,
            "count": n,
        }

    def _frame_to_x(self, frame: int, geom: Optional[dict] = None) -> float:
        g = geom or self._timeline_geometry()
        ax0, ax1 = g["axis"]
        last = self._last_frame()
        if last <= 0:
            return (ax0 + ax1) / 2.0
        return ax0 + (max(0, min(last, int(frame))) / last) * (ax1 - ax0)

    def _x_to_frame(self, x: float, geom: Optional[dict] = None) -> int:
        g = geom or self._timeline_geometry()
        ax0, ax1 = g["axis"]
        last = self._last_frame()
        if last <= 0 or ax1 <= ax0:
            return 0
        ratio = (x - ax0) / (ax1 - ax0)
        return int(round(max(0.0, min(1.0, ratio)) * last))

    def _format_seconds(self, seconds: float) -> str:
        seconds = max(0.0, float(seconds))
        minutes = int(seconds // 60)
        return f"{minutes:02d}:{seconds - minutes * 60:05.2f}"

    def _format_time(self, frame: int) -> str:
        data = self._preview_data
        fps = float(data.info.fps) if data is not None and data.info.kind == "video" and data.info.fps > 0 else 0.0
        if fps <= 0:
            return t("第 {frame} 帧", frame=frame + 1)
        return self._format_seconds(max(0, frame) / fps)

    def _selected_range(self) -> tuple[int, int]:
        last = self._last_frame()
        start = max(0, min(last, self._range_in))
        end = max(start, min(last, self._range_out))
        return start, end

    def _selected_count(self) -> int:
        data = self._preview_data
        if data is None:
            return 0
        if not self._timeline_active:
            return max(0, int(data.total_frames))
        start, end = self._selected_range()
        return end - start + 1

    def _setup_timeline_for(self, data: PreviewData) -> None:
        """Reset the timeline state after a new file has been loaded."""
        self._stop_playback()
        self._timeline_active = bool(data.info.kind == "video" and data.total_frames > 1)
        self._playhead = 0
        self._range_in = 0
        self._range_out = max(0, int(data.total_frames) - 1)
        self._timeline_drag = None
        self._thumbs = []
        self._thumbs_sig = None
        self._thumbs_done = False
        self._thumb_gen += 1
        self._thumb_loading = False
        self._frame_gen += 1  # invalidate in-flight preview frame requests
        self._frame_applied_gen = 0
        while True:
            try:
                self._frame_queue.get_nowait()
            except queue.Empty:
                break
        self._show_preview_mode("text")
        self.timeline_canvas.delete("all")
        if self._timeline_active:
            self.timeline_card.grid()
            self._draw_timeline()
            self._update_timeline_labels()
            self._schedule_filmstrip(80)
        else:
            self.timeline_info_var.set("")
            self.timeline_range_var.set("")
            self.timeline_card.grid_remove()

    # -- drawing ---------------------------------------------------------

    def _draw_timeline(self) -> None:
        canvas = self.timeline_canvas
        canvas.delete("all")
        if not self._timeline_active:
            return
        g = self._timeline_geometry()
        ax0, ax1 = g["axis"]
        top, bottom = g["top"], g["bottom"]
        pad = g["pad"]
        canvas.create_rectangle(
            ax0 - pad * 0.6, top, ax1 + pad * 0.6, bottom, fill=TIMELINE_STRIP, outline="", tags=("rail",)
        )
        self._place_thumbs(g)
        self._draw_range()
        self._draw_playhead()

    def _place_thumbs(self, geom: Optional[dict] = None) -> None:
        canvas = self.timeline_canvas
        g = geom or self._timeline_geometry()
        canvas.delete("thumb")
        valid = bool(self._thumbs) and self._thumbs_sig == self._filmstrip_signature()
        tile_w = g["tile_w"]
        top, bottom = g["top"], g["bottom"]
        for i, frame in enumerate(g["frames"]):
            cx = g["centers"][i]
            photo = self._thumbs[i] if valid and i < len(self._thumbs) else None
            if photo is not None:
                canvas.create_image(cx, top, image=photo, anchor="n", tags=("thumb",))
            else:
                canvas.create_rectangle(
                    cx - tile_w / 2 + 1, top, cx + tile_w / 2 - 1, bottom,
                    fill=TIMELINE_TILE, outline=TIMELINE_TILE_LINE, tags=("thumb",),
                )
                canvas.create_text(
                    cx, (top + bottom) / 2, text=str(frame + 1), fill=DIM,
                    font=self._font(10, bold=True), tags=("thumb",),
                )
        canvas.tag_lower("rail")
        canvas.tag_raise("dyn_range")
        canvas.tag_raise("dyn_play")

    def _draw_range(self) -> None:
        canvas = self.timeline_canvas
        canvas.delete("dyn_range")
        if not self._timeline_active:
            return
        g = self._timeline_geometry()
        ax0, ax1 = g["axis"]
        top, bottom, pad = g["top"], g["bottom"], g["pad"]
        x_in = self._frame_to_x(self._range_in, g)
        x_out = self._frame_to_x(self._range_out, g)
        # Dim what will NOT be exported.
        if x_in > ax0 + 0.5:
            canvas.create_rectangle(
                ax0 - pad * 0.6, top, x_in, bottom, fill=TIMELINE_DIM, outline="", stipple="gray50", tags=("dyn_range",)
            )
        if x_out < ax1 - 0.5:
            canvas.create_rectangle(
                x_out, top, ax1 + pad * 0.6, bottom, fill=TIMELINE_DIM, outline="", stipple="gray50", tags=("dyn_range",)
            )
        canvas.create_rectangle(
            x_in, top - 2, x_out, bottom + 2, outline=TIMELINE_RANGE, width=max(1, self._px(1)), tags=("dyn_range",)
        )
        handle_w = self._px(7)
        handle_top = top - self._px(13)
        for x, colour in ((x_in, TIMELINE_IN), (x_out, TIMELINE_OUT)):
            canvas.create_rectangle(x - handle_w / 2, top, x + handle_w / 2, bottom, fill=colour, outline="", tags=("dyn_range",))
            canvas.create_rectangle(x - handle_w / 2, handle_top, x + handle_w / 2, top + 1, fill=colour, outline="", tags=("dyn_range",))
            for k in (-1, 0, 1):
                canvas.create_line(
                    x + k * self._px(2), handle_top + self._px(3), x + k * self._px(2), top - self._px(2),
                    fill=TIMELINE_BG, width=1, tags=("dyn_range",),
                )

    def _draw_playhead(self) -> None:
        canvas = self.timeline_canvas
        canvas.delete("dyn_play")
        if not self._timeline_active:
            return
        g = self._timeline_geometry()
        top, bottom = g["top"], g["bottom"]
        x = self._frame_to_x(self._playhead, g)
        canvas.create_line(
            x, top - self._px(10), x, bottom + self._px(3), fill=TIMELINE_PLAYHEAD,
            width=max(2, self._px(2)), tags=("dyn_play",),
        )
        hw = self._px(7)
        canvas.create_polygon(
            x - hw, top - self._px(15), x + hw, top - self._px(15), x + hw, top - self._px(6),
            x, top - self._px(2), x - hw, top - self._px(6),
            fill=TIMELINE_PLAYHEAD, outline="", tags=("dyn_play",),
        )
        canvas.create_text(
            x, bottom + self._px(11), text=str(self._playhead + 1), fill=TIMELINE_PLAYHEAD,
            font=self._font(10, bold=True), anchor="center", tags=("dyn_play",),
        )

    def _on_timeline_configure(self, _event=None) -> None:
        if not self._timeline_active:
            return
        self._draw_timeline()
        self._schedule_filmstrip(180)

    # -- filmstrip thumbnails (ASCII-rendered, built off the UI thread) ----

    def _filmstrip_signature(self):
        if not self._timeline_active or self._preview_data is None:
            return None
        g = self._timeline_geometry()
        try:
            s = self._read_settings()
            render_key = (
                s.charset,
                round(s.brightness, 3),
                round(s.contrast, 3),
                s.monochrome,
                s.remove_background,
                s.erase_rects,
                s.erase_colors,
            )
        except ValueError:
            render_key = None
        return (g["tile_w"], g["strip_h"], tuple(g["frames"]), render_key)

    def _schedule_filmstrip(self, delay_ms: int = 150) -> None:
        if not self._timeline_active:
            return
        if self._strip_job is not None:
            try:
                self.root.after_cancel(self._strip_job)
            except tk.TclError:
                pass
        self._strip_job = self.root.after(delay_ms, self._start_filmstrip)

    def _start_filmstrip(self) -> None:
        self._strip_job = None
        data = self._preview_data
        if not self._timeline_active or data is None or data.grabber is None or self._playing:
            # Playback gets the CPU to itself; _stop_playback reschedules.
            return
        sig = self._filmstrip_signature()
        if sig is None or sig[3] is None:
            return
        tile_w, tile_h, frames, _render_key = sig
        if sig == self._thumbs_sig and len(self._thumbs) == len(frames):
            pending = [i for i in range(len(frames)) if self._thumbs[i] is None]
        else:
            pending = list(range(len(frames)))
        if not pending:
            self._thumbs_done = True
            return
        try:
            settings = self._read_settings()
        except ValueError:
            return
        grabber = data.grabber
        if sig != self._thumbs_sig or len(self._thumbs) != len(frames):
            self._thumbs = [None] * len(frames)
            self._thumbs_sig = sig
        self._thumbs_done = False
        self._thumb_gen += 1
        gen = self._thumb_gen
        self._place_thumbs()
        self._draw_range()
        self._draw_playhead()
        cols, rows = compute_grid(data.info.width, data.info.height, 30)
        self._thumb_loading = True
        pending_frames = [frames[i] for i in pending]

        def make_tile(rgb) -> Optional[object]:
            try:
                small = fit_array_to_grid(rgb, cols, rows)
                ascii_frame = settings_to_ascii(small, settings)
                image = render_ascii_frame(ascii_frame, settings.charset, style=GIF_STYLE)
                if image.size != (tile_w, tile_h):
                    image = image.resize((tile_w, tile_h), Image.Resampling.BOX)
                return image
            except Exception:
                return None

        def work() -> None:
            try:
                last_index = pending_frames[-1]
                # Some containers promise more frames than the decoder can
                # deliver: verify the last pending frame first and report it so
                # the timeline can self-correct before rendering the whole
                # strip.  Animations report their exact frame count in their
                # header, and reaching the last frame of a large GIF through
                # Pillow means decoding every frame before it, so skip the
                # check there.
                is_animation = bool(getattr(grabber, "is_animation", False))
                if not is_animation:
                    try:
                        grabber.rgb(last_index)
                    except Exception:
                        if last_index > 0 and gen == self._thumb_gen:
                            self._thumb_queue.put((gen, "missing", last_index))
                        return
                span = pending_frames[-1] - pending_frames[0] + 1 if len(pending_frames) >= 2 else 0
                if span and (is_animation or span <= 8 * len(pending_frames)):
                    # Dense sampling: one sequential decode pass is much faster
                    # than seeking once per thumbnail (one FFmpeg process total).
                    wanted = {frame_index: i for i, frame_index in zip(pending, pending_frames)}
                    try:
                        for offset, rgb in enumerate(grabber.iter_range(pending_frames[0], span)):
                            if gen != self._thumb_gen:
                                break
                            tile_index = wanted.get(pending_frames[0] + offset)
                            if tile_index is None:
                                continue
                            image = make_tile(rgb)
                            if image is not None:
                                self._thumb_queue.put((gen, tile_index, image))
                    except Exception:
                        pass
                else:
                    for i, frame_index in zip(pending, pending_frames):
                        if gen != self._thumb_gen:
                            break
                        try:
                            rgb = grabber.rgb(frame_index)
                        except Exception:
                            continue
                        image = make_tile(rgb)
                        if image is not None:
                            self._thumb_queue.put((gen, i, image))
            finally:
                self._thumb_queue.put((gen, "done", None))

        threading.Thread(target=work, name="ascii-filmstrip", daemon=True).start()
        self._ensure_thumb_poll()

    def _ensure_thumb_poll(self) -> None:
        if self._thumb_poll_job is None:
            self._thumb_poll_job = self.root.after(25, self._poll_thumbs)

    def _poll_thumbs(self) -> None:
        self._thumb_poll_job = None
        changed = False
        while True:
            try:
                gen, index, image = self._thumb_queue.get_nowait()
            except queue.Empty:
                break
            if gen != self._thumb_gen:
                continue
            if index == "done":
                self._thumb_loading = False
                self._thumbs_done = True
                continue
            if index == "missing":
                # Last frame cannot be decoded: shrink the timeline to reality.
                if self._timeline_active and isinstance(image, int) and image > 0 and image >= self._last_frame():
                    self._shrink_timeline(image - 1)
                continue
            if 0 <= index < len(self._thumbs):
                try:
                    self._thumbs[index] = ImageTk.PhotoImage(image)
                    changed = True
                except Exception:
                    pass
        if changed:
            self._place_thumbs()
        if self._thumb_loading:
            self._thumb_poll_job = self.root.after(25, self._poll_thumbs)

    # -- async preview frame loading ---------------------------------------

    def _render_ctx(self) -> Optional[tuple]:
        """Snapshot ``(settings, zoom, stage_w, stage_h)`` for off-thread rendering."""
        data = self._preview_data
        if data is None:
            return None
        try:
            settings = self._read_settings()
            cols, rows = compute_grid(data.info.width, data.info.height, settings.width)
            factor = self._zoom_factor(cols, rows)
        except Exception:
            return None
        stage_w = max(64, self.preview_stage.winfo_width() - self._px(8))
        stage_h = max(64, self.preview_stage.winfo_height() - self._px(8))
        return (settings, factor, stage_w, stage_h)

    def _request_frame(self, frame: int) -> None:
        data = self._preview_data
        if data is None or data.grabber is None:
            return
        # The bitmap preview (scrub / step) is rendered off the UI thread as
        # well: snapshot everything the renderer needs from Tk right here.
        self._frame_render_ctx = self._render_ctx() if self._preview_mode == "image" else None
        with self._frame_lock:
            self._frame_request = int(frame)
            self._frame_gen += 1
            worker = self._frame_worker
            if worker is not None and worker.is_alive() and self._frame_worker_data is data:
                return  # the running worker will pick up the latest request
            self._frame_worker_data = data
            self._frame_worker = threading.Thread(
                target=self._frame_worker_main, args=(data,), name="ascii-preview-frame", daemon=True
            )
            self._frame_worker.start()
        self._ensure_frame_poll()

    def _frame_worker_main(self, data: PreviewData) -> None:
        grabber = data.grabber
        if grabber is None:
            return
        while True:
            if self._preview_data is not data:
                return
            with self._frame_lock:
                index = self._frame_request
                gen = self._frame_gen
            try:
                rgb = grabber.rgb(index)
            except Exception as exc:
                self._frame_queue.put(("frame_error", gen, index, str(exc), data))
                return
            ctx = self._frame_render_ctx
            if ctx is not None:
                try:
                    frame, image = _render_preview_bitmap(rgb, ctx)
                except Exception:
                    frame = image = None
                if frame is not None:
                    self._frame_queue.put(("frame_bitmap", gen, index, rgb, frame, image, data))
                    with self._frame_lock:
                        if self._frame_gen == gen:
                            return
                    continue
            self._frame_queue.put(("frame", gen, index, rgb, data))
            with self._frame_lock:
                if self._frame_gen == gen:
                    return

    def _ensure_frame_poll(self) -> None:
        if self._frame_poll_job is None:
            self._frame_poll_job = self.root.after(12, self._poll_frame_queue)

    def _apply_frame_rgb(self, rgb, index: int) -> bool:
        """Render one preview-resolution RGB frame and show it in the preview."""
        try:
            settings = self._read_settings()
            frame = PreviewData.make_frame_from_rgb(rgb, settings)
        except Exception as exc:
            self._set_status_t("预览失败：{detail}", "error", detail=localize_runtime(str(exc)))
            return False
        self._current_frame = frame
        if self._preview_mode == "image":
            self._show_preview_image(frame, settings.charset)
        else:
            self._render_preview_text(frame)
        self._update_background_state(frame)
        self._update_python_estimate()
        self.preview_meta_var.set(self._preview_meta_text(frame, index))
        self._preview_invalid = False
        return True

    def _apply_rendered_frame(self, frame: ASCIIFrame, image, index: int, *, playback: bool = False) -> bool:
        """Show a frame whose bitmap was already rendered off the UI thread."""
        self._current_frame = frame
        self._show_preview_bitmap(image)
        self._update_background_state(frame)
        if not playback:
            # The Python-size estimate only changes with settings, not between
            # playback frames; it is refreshed when playback stops.
            self._update_python_estimate()
        self.preview_meta_var.set(self._preview_meta_text(frame, index))
        self._preview_invalid = False
        return True

    def _show_preview_mode(self, mode: str) -> None:
        """Switch the stage between the selectable text preview and the image preview."""
        if mode == self._preview_mode:
            return
        self._preview_mode = mode
        if mode == "image":
            self._erase_tool = None
            self._erase_drag = None
            self._clear_erase_selection()
            self.preview_text.grid_remove()
            self.preview_vbar.grid_remove()
            self.preview_hbar.grid_remove()
            self.preview_image.grid()
        else:
            self.preview_image.grid_remove()
            self.preview_photo = None
            self.preview_text.grid()
            self._schedule_scrollbar_update()
            self._update_erase_state()

    def _show_preview_image(self, frame: ASCIIFrame, charset: str, zoom: Optional[float] = None) -> None:
        """Render ``frame`` like the bitmap exporters and fit it into the stage."""
        try:
            image = render_ascii_frame(frame, charset, style=GIF_STYLE)
        except Exception:
            return
        stage_w = max(64, self.preview_stage.winfo_width() - self._px(8))
        stage_h = max(64, self.preview_stage.winfo_height() - self._px(8))
        factor = self._zoom_factor(frame.cols, frame.rows) if zoom is None else zoom
        self._show_preview_bitmap(_fit_preview_bitmap(image, factor, stage_w, stage_h))

    def _show_preview_bitmap(self, image) -> None:
        """Swap an already rendered and scaled PIL bitmap into the preview."""
        try:
            self._preview_photo = ImageTk.PhotoImage(image)
            self.preview_image.configure(image=self._preview_photo)
        except Exception:
            self._preview_photo = None

    # -- preview zoom (display only) -----------------------------------------

    def _base_text_cell(self) -> tuple[int, int]:
        """(cell width, line height) in pixels of the mono preview font at 100 %."""
        font = tkfont.Font(root=self.root, family=self.mono_family, size=-max(1, self._px(PREVIEW_BASE_FONT_PX)))
        return max(1, int(font.measure("M"))), max(1, int(font.metrics("linespace")))

    def _fit_zoom_factor(self, cols: int, rows: int) -> float:
        cell_w, line_h = self._base_text_cell()
        stage_w = max(64, self.preview_stage.winfo_width() - self._px(48))
        stage_h = max(64, self.preview_stage.winfo_height() - self._px(44))
        factor = min(stage_w / float(max(1, cols) * cell_w), stage_h / float(max(1, rows) * line_h))
        return max(0.12, min(1.6, factor))

    def _zoom_factor(self, cols: int = 0, rows: int = 0) -> float:
        value = self.zoom_var.get()
        if value == ZOOM_FIT:
            if cols <= 0 or rows <= 0:
                data = self._preview_data
                if data is None:
                    return 1.0
                try:
                    cols, rows = compute_grid(
                        data.info.width, data.info.height, int(round(float(self.width_var.get())))
                    )
                except Exception:
                    return 1.0
            return self._fit_zoom_factor(cols, rows)
        try:
            return max(0.1, min(3.0, float(value.rstrip("%")) / 100.0))
        except ValueError:
            return 1.0

    def _apply_preview_zoom(self, frame: Optional[ASCIIFrame] = None, refresh_image: bool = False) -> None:
        """Apply the preview zoom to the text preview (display only; width untouched)."""
        frame = frame or self._current_frame
        if frame is None:
            return
        factor = self._zoom_factor(frame.cols, frame.rows)
        px = max(4.0, PREVIEW_BASE_FONT_PX * factor)
        try:
            self.preview_text.configure(font=self._font(px, mono=True))
        except tk.TclError:
            return
        self._schedule_scrollbar_update()
        if refresh_image and self._preview_mode == "image":
            try:
                self._show_preview_image(frame, self._read_settings().charset, zoom=factor)
            except Exception:
                pass

    def zoom_in(self) -> None:
        if self._current_frame is None:
            return
        current = self._zoom_factor(self._current_frame.cols, self._current_frame.rows)
        larger = [z for z in ZOOM_PRESETS if z / 100.0 > current + 1e-6]
        self.zoom_var.set(f"{min(larger) if larger else max(ZOOM_PRESETS)}%")
        self._on_zoom_changed()

    def zoom_out(self) -> None:
        if self._current_frame is None:
            return
        current = self._zoom_factor(self._current_frame.cols, self._current_frame.rows)
        smaller = [z for z in ZOOM_PRESETS if z / 100.0 < current - 1e-6]
        self.zoom_var.set(f"{max(smaller) if smaller else min(ZOOM_PRESETS)}%")
        self._on_zoom_changed()

    def _on_zoom_changed(self, _event=None) -> None:
        if _event is not None:
            # Selection from the combobox, which displays a localised label.
            self.zoom_var.set(self._zoom_internal(self.zoom_display_var.get()))
        self.zoom_display_var.set(self._zoom_display(self.zoom_var.get()))
        if self._current_frame is None:
            return
        self._apply_preview_zoom(refresh_image=True)
        self._update_play_render_ctx()
        try:
            columns = int(round(float(self.width_var.get())))
        except (TypeError, ValueError):
            columns = DEFAULT_WIDTH
        factor = self._zoom_factor(self._current_frame.cols, self._current_frame.rows)
        self._set_status_t(
            "预览缩放：{value}（实际 {percent}% · 仅影响显示，不改变字符宽度 {columns} 列）。",
            "muted",
            value=self._zoom_display(self.zoom_var.get()),
            percent=f"{factor * 100:.0f}",
            columns=columns,
        )

    def _on_zoom_wheel(self, event):
        if getattr(event, "delta", 0) > 0:
            self.zoom_in()
        else:
            self.zoom_out()
        return "break"

    def _on_stage_configure(self, _event=None) -> None:
        if self.zoom_var.get() != ZOOM_FIT or self._current_frame is None:
            return
        if self._stage_job is not None:
            try:
                self.root.after_cancel(self._stage_job)
            except tk.TclError:
                pass
        self._stage_job = self.root.after(120, self._apply_stage_zoom)

    def _apply_stage_zoom(self) -> None:
        self._stage_job = None
        if self.zoom_var.get() == ZOOM_FIT and self._current_frame is not None:
            self._apply_preview_zoom(self._current_frame, refresh_image=True)
            self._update_play_render_ctx()

    def _update_play_render_ctx(self) -> None:
        """Refresh the snapshot used by the playback render thread."""
        if self._playing:
            self._play_render_ctx = self._render_ctx()

    def _poll_frame_queue(self) -> None:
        self._frame_poll_job = None
        while True:
            try:
                message = self._frame_queue.get_nowait()
            except queue.Empty:
                break
            data = message[-1]
            if data is not self._preview_data:
                continue
            if message[0] == "frame_bitmap":
                _, gen, index, rgb, frame, image, _data = message
                if gen <= self._frame_applied_gen:
                    continue
                self._frame_applied_gen = gen
                if self._preview_mode == "image":
                    self._apply_rendered_frame(frame, image, index)
                else:
                    self._apply_frame_rgb(rgb, index)
            elif message[0] == "frame":
                _, gen, index, rgb, _data = message
                # Accept results that are newer than what is already shown, even
                # when a newer request is still in flight: during playback or
                # fast scrubbing the worker coalesces requests, so the current
                # generation may already be ahead of this frame.
                if gen <= self._frame_applied_gen:
                    continue
                self._frame_applied_gen = gen
                self._apply_frame_rgb(rgb, index)
            elif message[0] == "frame_error":
                _, gen, index, text, _data = message
                if gen > self._frame_applied_gen:
                    self._frame_applied_gen = gen
                    if self._timeline_active and index > 0 and index >= self._last_frame():
                        # Container metadata promised more frames than the
                        # decoder can deliver: trim the timeline to reality.
                        self._shrink_timeline(index - 1)
                    else:
                        self._set_status_t("预览失败：{detail}", "error", detail=localize_runtime(text))
        worker = self._frame_worker
        if (worker is not None and worker.is_alive()) or not self._frame_queue.empty():
            self._frame_poll_job = self.root.after(12, self._poll_frame_queue)

    def _shrink_timeline(self, new_last: int) -> None:
        """Drop trailing frames the decoder cannot deliver (probe over-reports)."""
        data = self._preview_data
        if data is None:
            return
        new_last = max(0, int(new_last))
        data.total_frames = new_last + 1
        data.info.frame_count = new_last + 1
        self._range_out = min(self._range_out, new_last)
        self._range_in = min(self._range_in, self._range_out)
        self._playhead = min(self._playhead, new_last)
        self._thumb_gen += 1  # drop in-flight filmstrip results for the old range
        self._thumb_loading = False
        self._thumbs_done = False
        self._draw_timeline()
        self._update_timeline_labels()
        self._update_python_estimate()
        if self._current_path is not None:
            try:
                self._update_file_info(data, self._current_path)
            except Exception:
                pass
        self.counter_var.set(self._preview_counter_text())
        self._schedule_filmstrip(120)
        self._set_status_t("末尾有无法解码的帧，时间线已修正为 {n} 帧。", "warning", n=new_last + 1)
        self._request_frame(self._playhead)

    def _preview_meta_text(self, frame: ASCIIFrame, index: int) -> str:
        colour_text = t("黑白") if self.color_mode_var.get() == "mono" else t("彩色")
        data = self._preview_data
        if data is not None and data.info.kind == "video" and data.total_frames > 1:
            return t(
                "{cols} × {rows} 字符 · 第 {index} / {total} 帧 · {colour}",
                cols=frame.cols, rows=frame.rows, index=index + 1, total=data.total_frames, colour=colour_text,
            )
        return t(
            "{cols} × {rows} 字符 · 第 1 帧 · {colour}",
            cols=frame.cols, rows=frame.rows, colour=colour_text,
        )

    # -- timeline labels ----------------------------------------------------

    def _update_timeline_labels(self) -> None:
        data = self._preview_data
        if data is None or not self._timeline_active:
            self.timeline_info_var.set("")
            self.timeline_range_var.set("")
            return
        total = data.total_frames
        fps = float(data.info.fps) if data.info.fps > 0 else 0.0
        head = t(
            "第 {index} / {total} 帧 · {time}",
            index=self._playhead + 1, total=total, time=self._format_time(self._playhead),
        )
        if fps > 0:
            head += f" / {self._format_seconds(total / fps)}"
        self.timeline_info_var.set(head)
        self.timeline_range_var.set(self._range_short_text())

    def _range_short_text(self) -> str:
        start, end = self._selected_range()
        count = end - start + 1
        data = self._preview_data
        fps = float(data.info.fps) if data is not None and data.info.kind == "video" and data.info.fps > 0 else 0.0
        if count <= 1:
            return t("仅第 {n} 帧", n=start + 1)
        if fps > 0:
            return t(
                "已选 第 {start}–{end} 帧 · {count} 帧 · {seconds} s",
                start=start + 1, end=end + 1, count=count, seconds=f"{count / fps:.2f}",
            )
        return t("已选 第 {start}–{end} 帧 · {count} 帧", start=start + 1, end=end + 1, count=count)

    def _range_status_text(self) -> str:
        start, end = self._selected_range()
        count = end - start + 1
        data = self._preview_data
        fps = float(data.info.fps) if data is not None and data.info.kind == "video" and data.info.fps > 0 else 0.0
        if count <= 1:
            return t("已选择单帧：第 {n} 帧（PNG / JPEG 导出该帧；动画格式只含 1 帧）。", n=start + 1)
        if fps > 0:
            return t(
                "已选择第 {start}–{end} 帧（共 {count} 帧，约 {seconds} 秒）；导出只使用该范围。",
                start=start + 1, end=end + 1, count=count, seconds=f"{count / fps:.2f}",
            )
        return t(
            "已选择第 {start}–{end} 帧（共 {count} 帧）；导出只使用该范围。",
            start=start + 1, end=end + 1, count=count,
        )

    # -- playhead / range operations ----------------------------------------

    def _set_playhead(self, frame: int) -> None:
        frame = max(0, min(self._last_frame(), int(frame)))
        changed = frame != self._playhead
        self._playhead = frame
        self._draw_playhead()
        self._update_timeline_labels()
        self.counter_var.set(self._preview_counter_text())
        if changed:
            self._request_frame(frame)

    def _step_playhead(self, delta: int) -> None:
        if not self._timeline_active or self._exporting:
            return
        self._stop_playback()
        self._set_playhead(self._playhead + delta)

    def _step_playhead_to(self, frame: int) -> None:
        if not self._timeline_active or self._exporting:
            return
        self._stop_playback()
        self._set_playhead(frame)

    def _set_range(self, start: int, end: int) -> None:
        last = self._last_frame()
        start = max(0, min(last, int(start)))
        end = max(0, min(last, int(end)))
        if end < start:
            end = start
        if (start, end) == (self._range_in, self._range_out):
            return
        self._range_in, self._range_out = start, end
        self._draw_range()
        self._draw_playhead()
        self._update_timeline_labels()
        self._update_python_estimate()

    def set_in_at_playhead(self) -> None:
        if not self._timeline_active or self._exporting:
            return
        self._stop_playback()
        self._set_range(self._playhead, max(self._playhead, self._range_out))
        self._set_range_status()

    def set_out_at_playhead(self) -> None:
        if not self._timeline_active or self._exporting:
            return
        self._stop_playback()
        self._set_range(min(self._playhead, self._range_in), self._playhead)
        self._set_range_status()

    def use_only_current_frame(self) -> None:
        if not self._timeline_active or self._exporting:
            return
        self._stop_playback()
        self._set_range(self._playhead, self._playhead)
        self._set_range_status()

    def reset_range(self) -> None:
        if not self._timeline_active or self._exporting:
            return
        self._stop_playback()
        self._set_range(0, self._last_frame())
        self._set_range_status()

    # -- mouse / keyboard -----------------------------------------------------

    def _on_timeline_key(self, event, action: str):
        if not self._timeline_active or self._exporting:
            return None
        try:
            widget = self.root.focus_get()
        except (KeyError, tk.TclError):
            widget = None
        if isinstance(
            widget,
            (
                tk.Entry, ttk.Entry, tk.Text, ttk.Combobox, tk.Scale, ttk.Scale,
                tk.Button, ttk.Button, tk.Checkbutton, ttk.Checkbutton, tk.Radiobutton, ttk.Radiobutton,
            ),
        ):
            return None
        if action == "prev":
            self._step_playhead(-(10 if event.state & 0x1 else 1))
        elif action == "next":
            self._step_playhead(10 if event.state & 0x1 else 1)
        elif action == "home":
            self._step_playhead_to(0)
        elif action == "end":
            self._step_playhead_to(self._last_frame())
        elif action == "play":
            self.toggle_play()
        elif action == "in":
            self.set_in_at_playhead()
        elif action == "out":
            self.set_out_at_playhead()
        elif action == "reset":
            self.reset_range()
        else:
            return None
        return "break"

    def _on_timeline_wheel(self, event):
        if not self._timeline_active or self._exporting:
            return "break"
        notches = int(-event.delta / 120) if getattr(event, "delta", 0) else 0
        if notches:
            self._step_playhead(notches)
        return "break"

    def _on_timeline_hover(self, event) -> None:
        if not self._timeline_active or self._timeline_drag is not None:
            return
        g = self._timeline_geometry()
        x_in = self._frame_to_x(self._range_in, g)
        x_out = self._frame_to_x(self._range_out, g)
        hit = self._px(10)
        if abs(event.x - x_in) <= hit or abs(event.x - x_out) <= hit:
            self.timeline_canvas.configure(cursor="sb_h_double_arrow")
        else:
            self.timeline_canvas.configure(cursor="hand2")

    def _enter_image_preview(self) -> None:
        """Switch to the fast bitmap preview (used while scrubbing / playing)."""
        if self._preview_mode == "image":
            return
        self._show_preview_mode("image")
        if self._current_frame is not None:
            try:
                self._show_preview_image(self._current_frame, self._read_settings().charset)
            except Exception:
                pass

    def _on_timeline_press(self, event) -> None:
        if not self._timeline_active or self._exporting:
            return
        self._deactivate_erase_tool()
        self.timeline_canvas.focus_set()
        self._stop_playback()
        self._enter_image_preview()
        g = self._timeline_geometry()
        x_in = self._frame_to_x(self._range_in, g)
        x_out = self._frame_to_x(self._range_out, g)
        hit = self._px(10)
        near_in = abs(event.x - x_in) <= hit
        near_out = abs(event.x - x_out) <= hit
        if near_in and near_out:
            self._timeline_drag = "both"
            self._drag_anchor_frame = self._range_in
            self._drag_anchor_x = x_in
        elif near_in:
            self._timeline_drag = "in"
        elif near_out:
            self._timeline_drag = "out"
        else:
            self._timeline_drag = "play"
        self._on_timeline_motion(event)

    def _on_timeline_motion(self, event) -> None:
        mode = self._timeline_drag
        if mode is None or not self._timeline_active:
            return
        g = self._timeline_geometry()
        frame = self._x_to_frame(event.x, g)
        if mode == "play":
            self._set_playhead(frame)
        elif mode == "in":
            self._set_range(min(frame, self._range_out), self._range_out)
        elif mode == "out":
            self._set_range(self._range_in, max(frame, self._range_in))
        elif mode == "both":
            anchor = self._drag_anchor_frame
            if event.x >= self._drag_anchor_x:
                self._set_range(anchor, max(anchor, frame))
            else:
                self._set_range(min(anchor, frame), anchor)

    def _on_timeline_release(self, _event) -> None:
        mode = self._timeline_drag
        if mode is None:
            return
        self._timeline_drag = None
        if not self._timeline_active:
            return
        start, end = self._selected_range()
        if mode in ("in", "out", "both"):
            if self._playhead < start:
                self._set_playhead(start)
            elif self._playhead > end:
                self._set_playhead(end)
            self._set_range_status()
        elif mode == "play":
            self._set_status_t(
                "已定位到第 {index} / {total} 帧（{time}）。",
                "muted",
                index=self._playhead + 1,
                total=self._last_frame() + 1,
                time=self._format_time(self._playhead),
            )

    # -- playback of the selected range ---------------------------------------

    def toggle_play(self) -> None:
        if not self._timeline_active or self._exporting:
            return
        if self._playing:
            self._stop_playback()
            self._set_status_t("已暂停预览播放。", "info")
        else:
            self._start_playback()

    def _start_playback(self) -> None:
        data = self._preview_data
        if data is None or data.grabber is None:
            return
        start, end = self._selected_range()
        if self._playhead < start or self._playhead > end:
            self._set_playhead(start)
        self._deactivate_erase_tool()
        self._stop_playback()
        # Filmstrip decoding competes with playback for CPU: pause it while
        # playing; stopping playback resumes the missing tiles.
        if self._strip_job is not None:
            try:
                self.root.after_cancel(self._strip_job)
            except tk.TclError:
                pass
            self._strip_job = None
        if self._thumb_loading:
            self._thumb_gen += 1
            self._thumb_loading = False
            self._thumbs_done = False
        self._enter_image_preview()
        fps = float(data.info.fps) if data.info.kind == "video" and data.info.fps > 0 else 10.0
        self._play_fps = max(1.0, min(fps, PREVIEW_PLAY_MAX_FPS))
        self._play_render_ctx = self._render_ctx()
        # Play from the current frame to the out point, then wrap to the in point
        # and keep looping over the selected range (CapCut-like preview loop).
        first = self._playhead
        segments: list[tuple[int, int]] = []
        if first <= end:
            segments.append((first, end - first + 1))
        if start < first:
            segments.append((start, first - start))
        self._playing = True
        self._play_stop.clear()
        self._play_gen += 1
        gen = self._play_gen
        self._drain_play_queue()
        try:
            self.play_btn.configure(text=t("⏸ 暂停"))
        except tk.TclError:
            pass
        self._set_status_t(
            "正在预览所选范围：第 {start}–{end} 帧（{count} 帧，{fps} fps，循环播放；空格 / Esc 停止）。",
            "info",
            start=start + 1,
            end=end + 1,
            count=end - start + 1,
            fps=f"{self._play_fps:.2f}",
        )
        threading.Thread(
            target=self._playback_worker,
            args=(data, segments, gen),
            name="ascii-playback",
            daemon=True,
        ).start()
        threading.Thread(
            target=self._play_render_worker,
            args=(data, gen),
            name="ascii-play-render",
            daemon=True,
        ).start()
        self._ensure_play_poll()

    def _playback_worker(self, data: PreviewData, segments: list[tuple[int, int]], gen: int) -> None:
        """Decode the selected range sequentially and pace frames in real time."""
        grabber = data.grabber
        if grabber is None:
            return
        period = 1.0 / max(1.0, self._play_fps)
        t0 = time.perf_counter()
        produced = 0
        try:
            while not self._play_stop.is_set() and gen == self._play_gen and self._preview_data is data:
                for seg_start, seg_count in segments:
                    for offset, rgb in enumerate(grabber.iter_range(seg_start, seg_count, self._play_stop)):
                        if self._play_stop.is_set() or gen != self._play_gen or self._preview_data is not data:
                            return
                        due = t0 + produced * period
                        delay = due - time.perf_counter()
                        if delay > 0 and self._play_stop.wait(min(delay, 0.2)):
                            return
                        # Keep only the freshest frame pending so the render
                        # thread never builds a backlog (drop-frame pacing
                        # keeps real time).
                        self._drain_raw_play_queue()
                        self._play_raw_queue.put((gen, seg_start + offset, rgb))
                        produced += 1
        except Exception:
            return

    def _play_render_worker(self, data: PreviewData, gen: int) -> None:
        """Render decoded playback frames off the UI thread (latest frame wins)."""
        while True:
            if self._play_stop.is_set() or gen != self._play_gen or self._preview_data is not data:
                return
            try:
                item = self._play_raw_queue.get(timeout=0.05)
            except queue.Empty:
                continue
            # Skip stale frames: only the newest decoded frame is rendered.
            while True:
                try:
                    item = self._play_raw_queue.get_nowait()
                except queue.Empty:
                    break
            if item is None:
                continue
            item_gen, index, rgb = item
            if item_gen != gen:
                continue
            ctx = self._play_render_ctx
            if ctx is None:
                continue
            try:
                frame, image = _render_preview_bitmap(rgb, ctx)
            except Exception:
                continue
            if self._play_stop.is_set() or gen != self._play_gen or self._preview_data is not data:
                return
            self._drain_play_queue()
            self._play_queue.put((gen, index, frame, image))

    def _drain_raw_play_queue(self) -> None:
        while True:
            try:
                self._play_raw_queue.get_nowait()
            except queue.Empty:
                return

    def _drain_play_queue(self) -> None:
        while True:
            try:
                self._play_queue.get_nowait()
            except queue.Empty:
                return

    def _ensure_play_poll(self) -> None:
        if self._play_poll_job is None:
            self._play_poll_job = self.root.after(12, self._poll_play_queue)

    def _poll_play_queue(self) -> None:
        self._play_poll_job = None
        latest = None
        while True:
            try:
                latest = self._play_queue.get_nowait()
            except queue.Empty:
                break
        if not self._playing or latest is None:
            if self._playing:
                self._play_poll_job = self.root.after(12, self._poll_play_queue)
            return
        gen, index, frame, image = latest
        if gen != self._play_gen or self._preview_data is None:
            if self._playing:
                self._play_poll_job = self.root.after(12, self._poll_play_queue)
            return
        # The playhead follows the frame that is actually shown.
        if index != self._playhead:
            self._playhead = index
            self._draw_playhead()
            self._update_timeline_labels()
            self.counter_var.set(self._preview_counter_text())
        self._apply_rendered_frame(frame, image, index, playback=True)
        if self._playing:
            self._play_poll_job = self.root.after(12, self._poll_play_queue)

    def _stop_playback(self) -> None:
        self._play_stop.set()
        self._play_gen += 1
        if self._play_poll_job is not None:
            try:
                self.root.after_cancel(self._play_poll_job)
            except tk.TclError:
                pass
            self._play_poll_job = None
        if self._playing:
            self._playing = False
            try:
                self.play_btn.configure(text=t("▶ 播放所选"))
            except tk.TclError:
                pass
            self._update_python_estimate()
        self._drain_play_queue()
        self._drain_raw_play_queue()
        if self._timeline_active and not self._playing:
            try:
                self._schedule_filmstrip(200)
            except tk.TclError:
                pass

    # ------------------------------------------------------------------
    # Export execution (background thread + queue polling)
    # ------------------------------------------------------------------

    def _preview_counter_text(self) -> str:
        if self._preview_data is None:
            return t("帧 {index} / {total}", index=0, total=0)
        total = self._preview_data.total_frames if self._preview_data.total_frames > 0 else "?"
        return t("帧 {index} / {total}", index=self._playhead + 1, total=total)

    def _drain_queue(self) -> None:
        while True:
            try:
                self._msg_queue.get_nowait()
            except queue.Empty:
                return

    def start_export(self) -> None:
        if self._exporting:
            return
        if self._current_path is None or self._preview_data is None:
            messagebox.showwarning(t("尚未选择文件"), t("请先选择一个图片或视频文件。"), parent=self.root)
            return
        try:
            settings = self._read_settings()
        except ValueError as exc:
            messagebox.showerror(t("参数无效"), localize_runtime(str(exc)), parent=self.root)
            self._set_status(localize_runtime(str(exc)), "error")
            return

        fmt = self.format_var.get()
        ext = FORMAT_EXTENSIONS.get(fmt)
        if ext is None:
            messagebox.showerror(
                t("输出格式无效"), t("不支持的输出格式：{fmt}", fmt=fmt), parent=self.root
            )
            return
        try:
            out_path = ensure_output_path(self.export_path_var.get(), ext).expanduser().resolve()
        except AsciiAnimationError as exc:
            detail = localize_runtime(str(exc))
            messagebox.showerror(t("导出路径无效"), detail, parent=self.root)
            self._set_status(detail, "error")
            return
        self._setting_path = True
        try:
            self.export_path_var.set(str(out_path))
        finally:
            self._setting_path = False

        data = self._preview_data
        if data.truncated:
            proceed = messagebox.askokcancel(
                t("超长视频提示"),
                t(
                    "检测到视频约 {frames} 帧，超过帧数上限 {max} 帧。\n\n本次只转换前 {max} 帧，是否继续？",
                    frames=data.info.frame_count,
                    max=settings.max_frames,
                ),
                parent=self.root,
            )
            if not proceed:
                self._set_status_t("已取消：超长视频未确认。", "warning")
                return

        self._drain_queue()
        self._stop_playback()
        self._deactivate_erase_tool()
        self._cancel_event.clear()
        self._exporting = True
        self._export_total = self._selected_count() if data.info.kind == "video" else 1
        self._export_started = time.perf_counter()
        self._export_format = fmt
        # MP4 with audio runs in two stages (render frames -> audio mux); the
        # progress bar reserves the last 10 % for the mux stage.
        self._export_two_stage = bool(
            fmt == "MP4"
            and settings.keep_audio
            and data.info.kind == "video"
            and data.info.has_audio is True
        )
        self.progress_value.set(0.0)
        self.percent_var.set("")
        self.progress_text.set(t("准备中…"))
        self.counter_var.set(
            t("帧 {index} / {total}", index=0, total=self._export_total) if self._export_total > 0 else t("帧 {index} / {total}", index=0, total="?")
        )
        self._set_exporting(True)
        self._set_status_t("开始转换：{fmt} → {name}", "info", fmt=fmt, name=out_path.name)

        worker = threading.Thread(
            target=self._export_worker,
            args=(self._current_path, out_path, fmt, settings, self._cancel_event, self._msg_queue),
            name="ascii-export",
            daemon=True,
        )
        worker.start()
        self._poll_job = self.root.after(40, self._poll_export_queue)

    @staticmethod
    def _export_worker(
        path: Path,
        out_path: Path,
        fmt: str,
        settings: ConversionSettings,
        cancel_event: threading.Event,
        msg_queue: "queue.Queue[tuple]",
    ) -> None:
        """Runs off the Tk thread; never touches widgets directly."""
        try:
            if cancel_event.is_set():
                raise ConversionCancelled("转换已取消。")
            msg_queue.put(("progress", 0, 0, "正在分析输入…"))
            source = prepare_source(path, settings)
            msg_queue.put(("meta", source.total_frames))

            def progress_cb(current: int, total: int, stage: str) -> None:
                msg_queue.put(("progress", current, total or source.total_frames, stage))

            result = export_media(
                fmt,
                out_path,
                source,
                settings,
                progress_cb=progress_cb,
                cancel_event=cancel_event,
            )
            msg_queue.put(("done", result))
        except ConversionCancelled as exc:
            msg_queue.put(("cancelled", str(exc)))
        except Exception as exc:  # surfaced in the UI thread
            msg_queue.put(("error", str(exc), traceback.format_exc()))

    def _poll_export_queue(self) -> None:
        self._poll_job = None
        finished = False
        try:
            while True:
                message = self._msg_queue.get_nowait()
                kind = message[0]
                if kind == "meta":
                    total = int(message[1])
                    self._export_total = total
                    self.counter_var.set(
                        t("帧 {index} / {total}", index=0, total=total if total > 0 else "?")
                    )
                elif kind == "progress":
                    _, current, total, stage = message
                    total = int(total) or self._export_total
                    stage_text = localize_runtime(stage)
                    mux_stage = self._export_format == "MP4" and _is_mp4_mux_stage(stage)
                    if mux_stage:
                        # Stage 2 of MP4: audio mux (video stream is copied).
                        bar_percent = MP4_MUX_BAR_PERCENT if self._export_two_stage else 100.0
                        self.progress_value.set(bar_percent)
                        self.percent_var.set(f"{bar_percent:.0f}%")
                        self.progress_text.set(stage_text)
                        if total > 0:
                            self.counter_var.set(t("帧 {index} / {total}", index=total, total=total))
                    elif current <= 0:
                        self.progress_text.set(stage_text)
                        self.percent_var.set("0%" if total > 0 else "")
                        self.counter_var.set(
                            t("帧 {index} / {total}", index=0, total=total if total > 0 else "?")
                        )
                    elif total > 0:
                        scale = MP4_RENDER_BAR_PERCENT if self._export_two_stage else 100.0
                        percent = min(scale, max(0.0, scale * current / total))
                        self.progress_value.set(percent)
                        self.percent_var.set(f"{percent:.0f}%")
                        self.progress_text.set(
                            t("{stage} · {current} / {total}", stage=stage_text, current=current, total=total)
                        )
                        self.counter_var.set(t("帧 {index} / {total}", index=current, total=total))
                    else:
                        self.progress_text.set(
                            t("{stage} · 已处理 {current} 帧", stage=stage_text, current=current)
                        )
                        self.counter_var.set(t("帧 {index} / {total}", index=current, total="?"))
                    self._set_status_t("正在转换：{stage}", "info", stage=stage_text)
                elif kind == "done":
                    self._handle_export_done(message[1])
                    finished = True
                    break
                elif kind == "cancelled":
                    self._handle_export_cancelled()
                    finished = True
                    break
                elif kind == "error":
                    self._handle_export_error(message[1], message[2] if len(message) > 2 else "")
                    finished = True
                    break
        except queue.Empty:
            pass
        if not finished and self._exporting:
            self._poll_job = self.root.after(45, self._poll_export_queue)

    def _handle_export_done(self, result: ExportResult) -> None:
        elapsed = time.perf_counter() - self._export_started
        self._set_exporting(False)
        message = localize_runtime(result.message)
        notes = [localize_runtime(note) for note in result.notes]
        self.progress_value.set(100.0)
        self.percent_var.set("100%")
        self.progress_text.set(
            t("完成 · {frames} 帧 · {size}", frames=result.frames, size=human_size(result.bytes_written))
        )
        self.counter_var.set(t("帧 {index} / {total}", index=result.frames, total=result.frames))
        self._set_status_t("{message} 已保存到 {path}", "success", message=message, path=result.path)
        details = [
            message,
            "",
            t("输出：{path}", path=result.path),
            t("大小：{size}", size=human_size(result.bytes_written)),
            t("帧数：{frames}", frames=result.frames),
            t("耗时：{seconds} 秒", seconds=f"{elapsed:.2f}"),
        ]
        if notes:
            details.append("")
            details.extend(t("提示：{note}", note=note) for note in notes)
        messagebox.showinfo(t("转换完成"), "\n".join(details), parent=self.root)

    def _handle_export_cancelled(self) -> None:
        self._set_exporting(False)
        self.progress_value.set(0.0)
        self.percent_var.set("")
        self.progress_text.set(t("已取消"))
        self.counter_var.set(self._preview_counter_text())
        self._set_status_t("转换已取消，未写入输出文件。", "warning")

    def _handle_export_error(self, message: str, tb: str = "") -> None:
        self._set_exporting(False)
        self.progress_value.set(0.0)
        self.percent_var.set("")
        self.progress_text.set(t("转换失败"))
        self.counter_var.set(self._preview_counter_text())
        detail = localize_runtime(message)
        self._set_status_t("转换失败：{message}", "error", message=detail)
        if tb:
            print(tb, file=sys.stderr)
        messagebox.showerror(t("转换失败"), detail, parent=self.root)

    def cancel_export(self) -> None:
        if not self._exporting:
            return
        self._cancel_event.set()
        self.cancel_btn.configure(state="disabled")
        self.progress_text.set(t("正在取消…"))
        self._set_status_t("正在取消转换…", "warning")

    def _set_exporting(self, busy: bool) -> None:
        self._exporting = busy
        normal = "disabled" if busy else "normal"
        for widget in (
            self.choose_btn,
            self.export_entry,
            self.browse_btn,
            self.charset_entry,
            self.brightness_scale,
            self.contrast_scale,
            self.width_scale,
        ):
            try:
                widget.configure(state=normal)
            except tk.TclError:
                pass
        self.format_combo.configure(state="disabled" if busy else "readonly")
        self.convert_btn.configure(
            state="disabled" if busy else "normal", text=t("转换中…") if busy else t("开始转换")
        )
        self.cancel_btn.configure(state="normal" if busy else "disabled")
        for widget in (self.play_btn, self.set_in_btn, self.set_out_btn, self.single_btn, self.reset_btn):
            try:
                widget.configure(state="disabled" if busy else "normal")
            except tk.TclError:
                pass
        self._update_quality_state()

    # ------------------------------------------------------------------
    # Keyboard: Escape stops preview playback (window is always fullscreen)
    # ------------------------------------------------------------------

    def _on_escape(self, _event=None):
        if self._erase_tool is not None:
            self._deactivate_erase_tool()
            self._set_status_t("已取消手动清除工具。", "info")
            return "break"
        if self._playing:
            self._stop_playback()
            self._set_status_t("已停止预览播放。", "info")
            return "break"
        return None

    # ------------------------------------------------------------------
    # Shutdown
    # ------------------------------------------------------------------

    def _cancel_async_jobs(self) -> None:
        """Stop playback/workers and cancel every pending Tk timer."""
        self._play_stop.set()
        self._play_gen += 1
        self._thumb_gen += 1
        self._frame_gen += 1
        for job_attr in (
            "_preview_job", "_poll_job", "_frame_poll_job", "_thumb_poll_job", "_strip_job", "_play_poll_job", "_stage_job",
            "_scrollbars_job",
        ):
            job = getattr(self, job_attr, None)
            if job is not None:
                try:
                    self.root.after_cancel(job)
                except tk.TclError:
                    pass
                setattr(self, job_attr, None)
        # Release the persistent Pillow handle so the source file is unlocked.
        if self._preview_data is not None and self._preview_data.grabber is not None:
            try:
                self._preview_data.grabber.close()
            except Exception:
                pass

    def _on_root_destroy(self, event) -> None:
        if event.widget is self.root:
            self._cancel_async_jobs()

    def _on_close(self) -> None:
        self._cancel_async_jobs()
        if self._exporting:
            self._cancel_event.set()
        self.root.destroy()


def run(input_file: Optional[str] = None, language: Optional[str] = None) -> None:
    """Create the root window and start the Tk main loop."""
    if language:
        i18n.set_language(language)
    root = tk.Tk()
    app = AsciiAnimationApp(root)
    if input_file:
        root.after(150, lambda: app.load_file(input_file))
    root.mainloop()
