"""Core conversion engine for ascii-animation-tools.

The module is deliberately UI-agnostic: it loads static images with Pillow,
decodes animations (animated GIF / APNG / animated WebP) with Pillow, decodes
videos through FFmpeg (with OpenCV / imageio fallbacks), maps luminance to
characters with NumPy, and renders ASCII frames to bitmaps through a
pre-rendered glyph atlas.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from typing import Callable, Iterator, Optional, Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm"}
SUPPORTED_EXTENSIONS = IMAGE_EXTENSIONS | VIDEO_EXTENSIONS

DEFAULT_CHARSET = "@%#*+=-:."
DEFAULT_WIDTH = 100
WIDTH_MIN = 10
WIDTH_MAX = 240
BRIGHTNESS_MIN = -1.0
BRIGHTNESS_MAX = 1.0
CONTRAST_MIN = 0.2
CONTRAST_MAX = 3.0
DEFAULT_JPEG_QUALITY = 90
DEFAULT_MAX_FRAMES = 1800
MAX_CHARSET_LENGTH = 96
MAX_ROWS = 400

#: Largest input file accepted by the app.  Bigger files are refused before any
#: decoding starts so a huge upload cannot freeze the preview; set the
#: ``ASCII_ANIMATION_MAX_INPUT_MB`` environment variable to change the limit.
MAX_INPUT_FILE_MB = 5

# MP4 (H.264 + AAC) export defaults.  CRF is x264's constant-rate-factor:
# lower = better quality / bigger file (18 high, 23 standard, 28 small).
DEFAULT_MP4_CRF = 23
MP4_CRF_MIN = 0
MP4_CRF_MAX = 51
MP4_CRF_CHOICES = (18, 23, 28)
MP4_PRESET = "medium"
MP4_VIDEO_CODEC = "libx264"
MP4_PIX_FMT = "yuv420p"
MP4_AUDIO_CODEC = "aac"
MP4_AUDIO_BITRATE = "192k"
#: Maximum tolerated |video duration - audio duration| of an exported MP4.
MP4_AV_TOLERANCE = 0.1

#: Terminal cells are roughly twice as tall as they are wide.  The same ratio
#: is used for bitmap rendering (cell_width=16, cell_height=32), so the output
#: keeps the source aspect ratio.
CHAR_ASPECT = 0.5
GIF_MAX_FPS = 50.0
PREVIEW_BASE_WIDTH = 480
#: Canvas colour behind the glyphs.  Rendering never paints per-cell
#: backgrounds: brightness and colour come from the glyph density and the
#: glyph colour (the source pixel colour) alone.  The canvas is pure black so
#: background cells (rendered as spaces) merge into a black background, like a
#: dark terminal.
BACKGROUND_RGB = (0, 0, 0)
#: Automatic background removal.  A background colour is estimated from the
#: border cells of every frame.  Two tiers are recognised:
#:
#: * **Solid background** - the border median and at least
#:   ``BG_MIN_BORDER_FRACTION`` of the border cells are within ``BG_TOLERANCE``
#:   of it (refined to the median of all cells close to it so dark margins
#:   around a slightly lighter canvas are handled too).  Every cell within
#:   ``BG_TOLERANCE`` per channel of that colour becomes a black space.  The
#:   tolerance is kept small on purpose: glyph cells of dark-background ASCII
#:   sources only deviate a little from their background after cell averaging
#:   and must survive.
#: * **Textured / gradient background** (e.g. a toy on a softly lit table) -
#:   the border is dominated by one colour family whose tones drift with the
#:   lighting.  When the solid tier does not describe the border cleanly, the
#:   dominant border colour cluster (bin size ``BG_BIN_SIZE``) is grown with
#:   the wider ``BG_SOFT_TOLERANCE``; if that still covers at least
#:   ``BG_MIN_BORDER_FRACTION`` of the border, only cells **connected to the
#:   border** and within ``BG_SOFT_TOLERANCE`` of the cluster colour are
#:   removed, so same-coloured areas inside the subject survive.
#:
#: A frame only gets a background when at least ``BG_MIN_BORDER_FRACTION`` of
#: its border cells belong to it (photos / full-bleed scenes keep every cell
#: as a glyph).
BG_TOLERANCE = 6
BG_REFINE_RADIUS = 32
BG_MIN_BORDER_FRACTION = 0.6
BG_SOFT_TOLERANCE = 32
BG_BIN_SIZE = 8
#: A solid-looking border is re-classified as textured when the wider
#: tolerance covers at least ``BG_TEXTURED_MIN_BORDER_FRACTION`` of the border
#: and adds at least ``BG_TEXTURED_MIN_GAIN`` over the solid fraction.
BG_TEXTURED_MIN_BORDER_FRACTION = 0.85
BG_TEXTURED_MIN_GAIN = 0.12

# Manual erase ("clear the part I want" / "clear every cell of this colour").
# Rectangles are stored normalised to the ASCII grid - (left, top, right,
# bottom) in 0..1 with right / bottom exclusive - so the same picture region
# stays selected when the character width changes.  Picked colours erase every
# grid cell whose source RGB is within ERASE_COLOR_TOLERANCE per channel.
ERASE_COLOR_TOLERANCE = 24

ProgressCallback = Callable[[int, int, str], None]


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------

class AsciiAnimationError(RuntimeError):
    """Base class for all expected, user-facing conversion errors."""


class UnsupportedFormatError(AsciiAnimationError):
    pass


class VideoBackendError(AsciiAnimationError):
    pass


class ConversionCancelled(AsciiAnimationError):
    """Raised when a running export is cancelled by the user."""


# ---------------------------------------------------------------------------
# Settings / data containers
# ---------------------------------------------------------------------------

def normalize_charset(charset: str) -> str:
    """Validate a character ramp while preserving meaningful spaces."""
    if not isinstance(charset, str):
        raise ValueError("字符集必须是文本。")
    if len(charset) == 0:
        raise ValueError("字符集不能为空。")
    if len(charset) > MAX_CHARSET_LENGTH:
        raise ValueError(f"字符集过长（最多 {MAX_CHARSET_LENGTH} 个字符）。")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in charset):
        raise ValueError("字符集不能包含换行、制表符或其他控制字符。")
    if not charset.strip():
        raise ValueError("字符集不能全是空白字符。")
    return charset


@dataclass
class ConversionSettings:
    """Snapshot of every parameter that influences rendering/export."""

    charset: str = DEFAULT_CHARSET
    width: int = DEFAULT_WIDTH
    brightness: float = 0.0  # -1.0 .. 1.0
    contrast: float = 1.0  # 0.2 .. 3.0
    jpeg_quality: int = DEFAULT_JPEG_QUALITY
    max_frames: int = DEFAULT_MAX_FRAMES
    keep_audio: bool = True  # MP4: mux the source audio track back in
    crf: int = DEFAULT_MP4_CRF  # MP4: libx264 quality (0..51, lower = better)
    python_color: bool = True  # Python script: default to 24-bit ANSI colour output
    python_loop: bool = False  # Python script: default to looping playback
    python_window: bool = True  # Python script: default to a Tk window player
    monochrome: bool = False  # paint every glyph white instead of its source colour
    trim_start: int = 0  # first frame to process (0-based, inclusive)
    trim_end: Optional[int] = None  # last frame to process (0-based, inclusive; None = last frame)
    remove_background: bool = True  # replace the detected background with black spaces
    #: Manual erases: normalised (left, top, right, bottom) rectangles in 0..1,
    #: right / bottom exclusive.  Every cell inside becomes a black space.
    erase_rects: tuple[tuple[float, float, float, float], ...] = ()
    #: Manual erases: picked source RGB colours; every cell of that colour
    #: family (within ``ERASE_COLOR_TOLERANCE``) becomes a black space.
    erase_colors: tuple[tuple[int, int, int], ...] = ()

    def validated(self) -> "ConversionSettings":
        charset = normalize_charset(self.charset)
        width = int(round(float(self.width)))
        if not (WIDTH_MIN <= width <= WIDTH_MAX):
            raise ValueError(f"宽度必须在 {WIDTH_MIN}–{WIDTH_MAX} 之间。")
        brightness = float(self.brightness)
        if not math.isfinite(brightness):
            raise ValueError("亮度参数无效。")
        brightness = min(BRIGHTNESS_MAX, max(BRIGHTNESS_MIN, brightness))
        contrast = float(self.contrast)
        if not math.isfinite(contrast):
            raise ValueError("对比度参数无效。")
        contrast = min(CONTRAST_MAX, max(CONTRAST_MIN, contrast))
        jpeg_quality = int(round(float(self.jpeg_quality)))
        if not (1 <= jpeg_quality <= 100):
            raise ValueError("JPEG 质量必须在 1–100 之间。")
        max_frames = int(self.max_frames)
        if max_frames < 1:
            raise ValueError("帧数上限必须大于 0。")
        try:
            crf = int(round(float(self.crf)))
        except (TypeError, ValueError) as exc:
            raise ValueError("视频质量（CRF）参数无效。") from exc
        if not (MP4_CRF_MIN <= crf <= MP4_CRF_MAX):
            raise ValueError(f"视频质量（CRF）必须在 {MP4_CRF_MIN}–{MP4_CRF_MAX} 之间。")
        try:
            trim_start = int(round(float(self.trim_start)))
        except (TypeError, ValueError) as exc:
            raise ValueError("裁剪起始帧无效。") from exc
        trim_start = max(0, trim_start)
        trim_end: Optional[int]
        if self.trim_end is None:
            trim_end = None
        else:
            try:
                trim_end = int(round(float(self.trim_end)))
            except (TypeError, ValueError) as exc:
                raise ValueError("裁剪结束帧无效。") from exc
            trim_end = max(trim_start, trim_end)
        erase_rects: list[tuple[float, float, float, float]] = []
        for rect in self.erase_rects or ():
            try:
                left, top, right, bottom = (float(value) for value in rect)
            except (TypeError, ValueError):
                continue
            if not all(math.isfinite(value) for value in (left, top, right, bottom)):
                continue
            left, right = sorted((min(1.0, max(0.0, left)), min(1.0, max(0.0, right))))
            top, bottom = sorted((min(1.0, max(0.0, top)), min(1.0, max(0.0, bottom))))
            if right - left <= 1e-9 or bottom - top <= 1e-9:
                continue
            erase_rects.append((left, top, right, bottom))
        erase_colors: list[tuple[int, int, int]] = []
        for color in self.erase_colors or ():
            try:
                red, green, blue = (int(round(float(value))) for value in color)
            except (TypeError, ValueError):
                continue
            rgb = (min(255, max(0, red)), min(255, max(0, green)), min(255, max(0, blue)))
            if rgb not in erase_colors:
                erase_colors.append(rgb)
        return ConversionSettings(
            charset=charset,
            width=width,
            brightness=brightness,
            contrast=contrast,
            jpeg_quality=jpeg_quality,
            max_frames=max_frames,
            keep_audio=bool(self.keep_audio),
            crf=crf,
            python_color=bool(self.python_color),
            python_loop=bool(self.python_loop),
            python_window=bool(self.python_window),
            monochrome=bool(self.monochrome),
            trim_start=trim_start,
            trim_end=trim_end,
            remove_background=bool(self.remove_background),
            erase_rects=tuple(erase_rects),
            erase_colors=tuple(erase_colors),
        )


@dataclass
class MediaInfo:
    path: str
    kind: str  # "image" | "video"
    width: int
    height: int
    fps: float = 0.0
    duration: float = 0.0
    frame_count: int = 1
    has_audio: Optional[bool] = None
    is_vfr: bool = False
    backend: str = "Pillow"
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class BackgroundInfo:
    """How the background of a frame was detected (see :func:`detect_background`)."""

    color: tuple[int, int, int]
    tolerance: int  # per-channel tolerance used to match background cells
    border_fraction: float  # share of border cells that belong to the background
    textured: bool = False  # True for a gradient / textured background

    @property
    def kind_text(self) -> str:
        return "渐变/纹理背景" if self.textured else "纯色背景"


@dataclass
class ASCIIFrame:
    """One ASCII frame: characters, RGB color per cell and charset indices."""

    chars: np.ndarray  # (rows, cols) unicode, one character per cell
    colors: np.ndarray  # (rows, cols, 3) uint8
    char_indices: np.ndarray  # (rows, cols) int32, index into charset
    #: (rows, cols) bool mask, True where the cell belongs to the background
    #: and is drawn as a black space (no glyph).  ``None`` means "no background".
    background: Optional[np.ndarray] = None
    #: Detection result for this frame, also set when the background was kept
    #: (``remove_background=False``) so the UI can offer the removal option.
    background_info: Optional[BackgroundInfo] = None
    #: Grid-sized source RGB (rows, cols, 3) *before* glyph mapping, brightness
    #: / contrast and erasing.  The UI colour picker reads it so picking a
    #: colour always refers to the original picture, not to an erased cell.
    source_rgb: Optional[np.ndarray] = None

    @property
    def rows(self) -> int:
        return int(self.chars.shape[0])

    @property
    def cols(self) -> int:
        return int(self.chars.shape[1])

    def to_text(self) -> str:
        return "\n".join("".join(row.tolist()) for row in self.chars)


# ---------------------------------------------------------------------------
# Vectorised ASCII conversion
# ---------------------------------------------------------------------------

def compute_grid(src_w: int, src_h: int, width: int, char_aspect: float = CHAR_ASPECT) -> tuple[int, int]:
    """Return (cols, rows) for a source of ``src_w`` x ``src_h``."""
    if src_w <= 0 or src_h <= 0:
        raise ValueError("源尺寸必须大于 0。")
    cols = max(1, int(width))
    rows = int(round(cols * (float(src_h) / float(src_w)) * char_aspect))
    rows = max(1, min(MAX_ROWS, rows))
    return cols, rows


def rgb_to_luminance(rgb: np.ndarray) -> np.ndarray:
    """Rec.709 luminance in 0..255 using float32 vectorised operations."""
    arr = np.asarray(rgb, dtype=np.float32)
    return 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]


def _border_cells(arr16: np.ndarray) -> np.ndarray:
    """Outermost row/column cells of a grid as an ``(N, 3)`` array."""
    rows, cols = arr16.shape[0], arr16.shape[1]
    if rows == 1 or cols == 1:
        return arr16.reshape(-1, 3)
    return np.concatenate(
        (arr16[0, :, :], arr16[-1, :, :], arr16[1:-1, 0, :], arr16[1:-1, -1, :]),
        axis=0,
    )


def detect_background(rgb: np.ndarray) -> Optional[BackgroundInfo]:
    """Detect whether the border of a grid-sized frame is one background colour.

    Two tiers are recognised (see the module constants for details):

    * a **solid** background: the border median covers at least
      ``BG_MIN_BORDER_FRACTION`` of the border within ``BG_TOLERANCE``;
    * a **textured / gradient** background: the dominant border colour cluster
      covers at least ``BG_MIN_BORDER_FRACTION`` of the border within
      ``BG_SOFT_TOLERANCE`` (used when the solid tier does not describe the
      border cleanly, e.g. a softly lit table whose tones drift by ~20/255).

    Returns ``None`` when the border is not dominated by one colour family
    (photos, full-bleed scenes, strong gradients), so those frames keep every
    cell as a glyph.
    """
    arr = np.asarray(rgb)
    if arr.ndim != 3 or arr.shape[2] != 3 or arr.shape[0] < 1 or arr.shape[1] < 1:
        return None
    arr16 = arr.astype(np.int16)
    border = _border_cells(arr16)
    median = np.rint(np.median(border, axis=0)).astype(np.int16)
    dist = np.abs(border - median).max(axis=1)
    frac_solid = float((dist <= BG_TOLERANCE).mean())
    frac_near = float((dist <= BG_SOFT_TOLERANCE).mean())
    textured = frac_near >= BG_TEXTURED_MIN_BORDER_FRACTION and frac_near - frac_solid >= BG_TEXTURED_MIN_GAIN
    if frac_solid >= BG_MIN_BORDER_FRACTION and not textured:
        # Solid background: refine the colour to the median of every cell
        # close to it (screen recordings whose outer margin is pure black
        # while the canvas inside is slightly lighter).
        flat = arr16.reshape(-1, 3)
        near = flat[np.abs(flat - median).max(axis=1) <= BG_REFINE_RADIUS]
        if near.size:
            median = np.rint(np.median(near, axis=0)).astype(np.int16)
        return BackgroundInfo(
            color=(int(median[0]), int(median[1]), int(median[2])),
            tolerance=BG_TOLERANCE,
            border_fraction=frac_solid,
            textured=False,
        )

    # Textured / gradient background: find the dominant border colour cluster.
    bins = np.clip(border // BG_BIN_SIZE, 0, 31).astype(np.int64)
    codes = (bins[:, 0] << 10) | (bins[:, 1] << 5) | bins[:, 2]
    values, counts = np.unique(codes, return_counts=True)
    dominant = values[int(np.argmax(counts))]
    seed = np.median(border[codes == dominant], axis=0)
    inliers = np.abs(border - seed).max(axis=1) <= BG_SOFT_TOLERANCE
    if float(inliers.mean()) < BG_MIN_BORDER_FRACTION:
        return None
    color = np.rint(np.median(border[inliers], axis=0)).astype(np.int16)
    frac = float((np.abs(border - color).max(axis=1) <= BG_SOFT_TOLERANCE).mean())
    if frac < BG_MIN_BORDER_FRACTION:
        return None
    return BackgroundInfo(
        color=(int(color[0]), int(color[1]), int(color[2])),
        tolerance=BG_SOFT_TOLERANCE,
        border_fraction=frac,
        textured=True,
    )


def detect_background_color(
    rgb: np.ndarray,
    tolerance: int = BG_TOLERANCE,
    min_fraction: float = BG_MIN_BORDER_FRACTION,
    refine_radius: int = BG_REFINE_RADIUS,
) -> Optional[tuple[int, int, int]]:
    """Return the detected background colour of a grid-sized frame (or ``None``).

    Convenience wrapper around :func:`detect_background` that only exposes the
    colour; ``tolerance``, ``min_fraction`` and ``refine_radius`` are kept for
    backwards compatibility with callers of the old solid-only detector.
    """
    info = detect_background(rgb)
    if info is None:
        return None
    if (tolerance, min_fraction, refine_radius) == (BG_TOLERANCE, BG_MIN_BORDER_FRACTION, BG_REFINE_RADIUS):
        return info.color
    # Custom thresholds: run the original solid-only estimation.
    arr = np.asarray(rgb)
    if arr.ndim != 3 or arr.shape[2] != 3 or arr.shape[0] < 1 or arr.shape[1] < 1:
        return None
    arr16 = arr.astype(np.int16)
    border = _border_cells(arr16)
    median = np.rint(np.median(border, axis=0)).astype(np.int16)
    close = np.abs(border - median).max(axis=1) <= int(tolerance)
    if float(close.mean()) < float(min_fraction):
        return None
    flat = arr16.reshape(-1, 3)
    near = flat[np.abs(flat - median).max(axis=1) <= int(refine_radius)]
    if near.size:
        median = np.rint(np.median(near, axis=0)).astype(np.int16)
    return int(median[0]), int(median[1]), int(median[2])


def _border_connected(mask: np.ndarray) -> np.ndarray:
    """Cells of ``mask`` that are 4-connected to the border of the frame."""
    mask = np.asarray(mask, dtype=bool)
    rows, cols = mask.shape
    reached = np.zeros((rows, cols), dtype=bool)
    if not mask.any():
        return reached
    stack: list[tuple[int, int]] = []
    for c in range(cols):
        for r in (0, rows - 1):
            if mask[r, c] and not reached[r, c]:
                reached[r, c] = True
                stack.append((r, c))
    for r in range(rows):
        for c in (0, cols - 1):
            if mask[r, c] and not reached[r, c]:
                reached[r, c] = True
                stack.append((r, c))
    while stack:
        r, c = stack.pop()
        if r > 0 and mask[r - 1, c] and not reached[r - 1, c]:
            reached[r - 1, c] = True
            stack.append((r - 1, c))
        if r + 1 < rows and mask[r + 1, c] and not reached[r + 1, c]:
            reached[r + 1, c] = True
            stack.append((r + 1, c))
        if c > 0 and mask[r, c - 1] and not reached[r, c - 1]:
            reached[r, c - 1] = True
            stack.append((r, c - 1))
        if c + 1 < cols and mask[r, c + 1] and not reached[r, c + 1]:
            reached[r, c + 1] = True
            stack.append((r, c + 1))
    return reached


def background_mask(rgb: np.ndarray, info: BackgroundInfo) -> np.ndarray:
    """Boolean mask of the cells that belong to the detected background.

    Solid backgrounds remove every cell within ``info.tolerance`` of the
    background colour; textured backgrounds only remove cells of that colour
    family that are connected to the border (so same-coloured areas inside the
    subject survive).
    """
    arr = np.asarray(rgb)
    diff = np.abs(arr.astype(np.int16) - np.array(info.color, dtype=np.int16)).max(axis=2)
    candidates = diff <= int(info.tolerance)
    return _border_connected(candidates) if info.textured else candidates


def erase_rect_mask(shape: tuple[int, int], rects: Sequence[Sequence[float]]) -> np.ndarray:
    """Boolean mask of the grid cells covered by normalised erase rectangles.

    Each rect is ``(left, top, right, bottom)`` in 0..1 with right / bottom
    exclusive.  A rect covering cells ``c0..c1`` / ``r0..r1`` is stored as
    ``(c0 / cols, r0 / rows, (c1 + 1) / cols, (r1 + 1) / rows)``, so it keeps
    covering the same picture region after a width change.
    """
    rows, cols = int(shape[0]), int(shape[1])
    mask = np.zeros((rows, cols), dtype=bool)
    for rect in rects or ():
        try:
            left, top, right, bottom = (float(value) for value in rect)
        except (TypeError, ValueError):
            continue
        c0 = int(math.floor(left * cols + 1e-6))
        c1 = int(math.ceil(right * cols - 1e-6)) - 1
        r0 = int(math.floor(top * rows + 1e-6))
        r1 = int(math.ceil(bottom * rows - 1e-6)) - 1
        c0 = min(max(c0, 0), cols - 1)
        c1 = min(max(c1, c0), cols - 1)
        r0 = min(max(r0, 0), rows - 1)
        r1 = min(max(r1, r0), rows - 1)
        mask[r0 : r1 + 1, c0 : c1 + 1] = True
    return mask


def erase_color_mask(
    rgb: np.ndarray,
    colors: Sequence[Sequence[int]],
    tolerance: int = ERASE_COLOR_TOLERANCE,
) -> np.ndarray:
    """Boolean mask of cells whose source colour matches one of ``colors``.

    A cell matches when every channel differs by at most ``tolerance`` from a
    picked colour.  Matching is global (not connected to the border): the
    caller explicitly asked for *every* cell of that colour to be removed.
    """
    arr = np.asarray(rgb)
    rows, cols = int(arr.shape[0]), int(arr.shape[1])
    mask = np.zeros((rows, cols), dtype=bool)
    if not colors:
        return mask
    arr16 = arr.astype(np.int16)
    for color in colors:
        try:
            target = np.array([int(value) for value in color], dtype=np.int16)
        except (TypeError, ValueError):
            continue
        if target.shape != (3,):
            continue
        diff = np.abs(arr16 - target).max(axis=2)
        mask |= diff <= int(tolerance)
    return mask


def erase_mask(
    rgb: np.ndarray,
    rects: Sequence[Sequence[float]] = (),
    colors: Sequence[Sequence[int]] = (),
    tolerance: int = ERASE_COLOR_TOLERANCE,
) -> np.ndarray:
    """Combined manual-erase mask for a grid-sized RGB frame."""
    arr = np.asarray(rgb)
    mask = erase_rect_mask(arr.shape[:2], rects)
    if colors:
        mask |= erase_color_mask(arr, colors, tolerance)
    return mask


def frame_to_ascii(
    rgb: np.ndarray,
    charset: str = DEFAULT_CHARSET,
    brightness: float = 0.0,
    contrast: float = 1.0,
    remove_background: bool = True,
    monochrome: bool = False,
    erase_rects: Sequence[Sequence[float]] = (),
    erase_colors: Sequence[Sequence[int]] = (),
) -> ASCIIFrame:
    """Map a small, already-grid-sized RGB array to an :class:`ASCIIFrame`.

    ``charset`` is a character ramp ordered from visually dense to visually
    sparse.  Glyphs are drawn in their source colour on a black canvas, so
    bright cells map to dense characters (``@`` by default) and dark cells to
    sparse ones (``.`` by default): dense bright glyphs read as light areas,
    sparse dark ones fade into the canvas.

    The ramp index is *not* assumed to be linear in brightness.  Every glyph
    is measured instead: its ink coverage is the fraction of a cell it really
    paints (in the bold bitmap styles ``@`` inks ~47%, ``%`` ~30%, ``+`` ~16%
    and ``.`` ~5%).  Each cell picks the glyph whose measured coverage is
    closest to its target brightness, so a mid-tone cell lands on a glyph
    that really inks about half of its cell instead of on a sparse symbol
    three times dimmer than the source.  Dark, low-contrast footage therefore
    stays as readable as its source instead of collapsing into dim dots.

    When ``monochrome`` is true every glyph is painted white (background
    cells stay black), giving classic black-and-white ASCII art whose tones
    come from glyph density alone.

    The background is always detected (:func:`detect_background`) and stored
    in ``ASCIIFrame.background_info``.  When ``remove_background`` is true
    (the default) the detected background - a solid colour or a gently
    drifting colour family around the border - becomes black spaces
    (``" "`` with colour ``(0, 0, 0)``), so the output is empty black behind
    the subject instead of being filled with glyphs.  Frames without a
    uniform border are left untouched.

    Manual erases are applied on top of the automatic background and
    independently of ``remove_background``: cells inside ``erase_rects`` and
    cells whose source colour matches ``erase_colors`` become black spaces.
    Nothing else changes - other cells keep their glyph and colour, and
    ``ASCIIFrame.source_rgb`` keeps the original grid colours so the UI can
    pick colours from the unmodified picture.
    """
    charset = normalize_charset(charset)
    arr = np.asarray(rgb)
    if arr.ndim != 3 or arr.shape[2] != 3:
        raise ValueError("frame_to_ascii 需要形状为 (rows, cols, 3) 的 RGB 数组。")
    if arr.shape[0] < 1 or arr.shape[1] < 1:
        raise ValueError("RGB 数组不能为空。")
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)

    lum = rgb_to_luminance(arr)
    if brightness != 0.0 or contrast != 1.0:
        lum = (lum - 127.5) * float(contrast) + 127.5 + float(brightness) * 255.0
        np.clip(lum, 0.0, 255.0, out=lum)

    n = len(charset)
    # Raising brightness increases luminance, moving cells toward denser glyphs.
    target = lum / 255.0
    idx = glyph_index_for_luminance(target, glyph_coverages(charset))

    lookup = np.array(list(charset), dtype="<U1")
    chars = lookup[idx]
    if monochrome:
        colors = np.full(arr.shape, 255, dtype=np.uint8)
    else:
        colors = np.array(arr, dtype=np.uint8, copy=True)

    bg_info = detect_background(arr)
    bg_mask: Optional[np.ndarray] = None
    mask: Optional[np.ndarray] = None
    if remove_background and bg_info is not None:
        auto_mask = background_mask(arr, bg_info)
        if auto_mask.any():
            mask = auto_mask
    if erase_rects or erase_colors:
        manual_mask = erase_mask(arr, erase_rects, erase_colors)
        if manual_mask.any():
            mask = manual_mask if mask is None else (mask | manual_mask)
    if mask is not None:
        chars[mask] = " "
        colors[mask] = (0, 0, 0)
        idx[mask] = n - 1  # valid atlas index; the glyph mask is zeroed when rendering
        bg_mask = mask

    return ASCIIFrame(
        chars=chars,
        colors=colors,
        char_indices=idx,
        background=bg_mask,
        background_info=bg_info,
        source_rgb=arr.copy(),
    )


def fit_array_to_grid(rgb: np.ndarray, cols: int, rows: int) -> np.ndarray:
    """Resize a full RGB array to the ASCII grid (area average when shrinking)."""
    arr = np.asarray(rgb, dtype=np.uint8)
    image = Image.fromarray(arr, "RGB")
    if image.size == (cols, rows):
        return arr
    if cols <= image.width and rows <= image.height:
        resample = Image.Resampling.BOX
    else:
        resample = Image.Resampling.BILINEAR
    return np.asarray(image.resize((cols, rows), resample), dtype=np.uint8)


def array_to_ascii(rgb: np.ndarray, settings: ConversionSettings) -> ASCIIFrame:
    """Convert an arbitrary RGB array to ASCII using ``settings``."""
    s = settings.validated()
    arr = np.asarray(rgb)
    if arr.ndim != 3 or arr.shape[2] != 3:
        raise ValueError("array_to_ascii 需要形状为 (H, W, 3) 的 RGB 数组。")
    cols, rows = compute_grid(arr.shape[1], arr.shape[0], s.width)
    small = fit_array_to_grid(arr, cols, rows)
    return settings_to_ascii(small, s)


def settings_to_ascii(rgb: np.ndarray, settings: ConversionSettings) -> ASCIIFrame:
    """Map an already grid-sized RGB array with validated ``settings``.

    Single place where the rendering options (ramp, brightness, contrast,
    background removal and monochrome mode) are handed to
    :func:`frame_to_ascii`, shared by the preview and every exporter.
    """
    return frame_to_ascii(
        rgb,
        settings.charset,
        settings.brightness,
        settings.contrast,
        remove_background=settings.remove_background,
        monochrome=settings.monochrome,
        erase_rects=settings.erase_rects,
        erase_colors=settings.erase_colors,
    )


def quantize_colors(colors: np.ndarray, levels: int = 32) -> np.ndarray:
    """Reduce RGB colours to ``levels`` steps per channel for compact output."""
    levels = int(levels)
    if not (2 <= levels <= 256):
        raise ValueError("levels 必须在 2–256 之间。")
    arr = np.asarray(colors, dtype=np.uint8)
    if levels == 256:
        return arr.copy()
    step = 256 // levels
    bins = np.minimum(arr.astype(np.uint16) // step, levels - 1)
    table = np.rint(np.arange(levels, dtype=np.float64) * 255.0 / (levels - 1)).astype(np.uint8)
    return table[bins]


def frame_color_runs(frame: ASCIIFrame, levels: int = 32) -> list[list[tuple[int, int, int, str]]]:
    """Run-length encode each row as ``[(r, g, b, text), ...]``.

    Colours are quantised first so neighbouring similar cells merge into one
    run.  Used by the preview, HTML and Shell exporters.
    """
    q = quantize_colors(frame.colors, levels)
    codes = (
        (q[..., 0].astype(np.uint32) << 16)
        | (q[..., 1].astype(np.uint32) << 8)
        | q[..., 2].astype(np.uint32)
    )
    runs_by_row: list[list[tuple[int, int, int, str]]] = []
    for r in range(frame.rows):
        row_codes = codes[r]
        row_chars = frame.chars[r]
        changes = np.flatnonzero(row_codes[1:] != row_codes[:-1]) + 1
        bounds = np.concatenate(([0], changes, [frame.cols]))
        runs: list[tuple[int, int, int, str]] = []
        for start, end in zip(bounds[:-1], bounds[1:]):
            code = int(row_codes[start])
            text = "".join(row_chars[start:end].tolist())
            runs.append(((code >> 16) & 255, (code >> 8) & 255, code & 255, text))
        runs_by_row.append(runs)
    return runs_by_row


# ---------------------------------------------------------------------------
# Bitmap rendering with a pre-rendered glyph atlas
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RenderStyle:
    name: str
    cell_width: int
    cell_height: int
    font_size: int
    bold: bool = False


# Font sizes are chosen so the widest glyph just fills the cell width without
# clipping; bold glyphs raise the maximum ink coverage from ~0.23 to ~0.47,
# so dense glyphs in bright areas render noticeably brighter.
HD_STYLE = RenderStyle("hd", 16, 32, 30, bold=True)
GIF_STYLE = RenderStyle("gif", 9, 18, 16, bold=True)


@dataclass(frozen=True)
class GlyphAtlas:
    charset: str
    style: RenderStyle
    masks: np.ndarray  # (tiles, cell_height, cell_width) uint8 coverage
    tile_for_charset_index: np.ndarray  # (len(charset),) int32
    font_path: Optional[str]
    font_name: str


@lru_cache(maxsize=2)
def _find_monospace_font(bold: bool = False) -> tuple[Optional[str], str]:
    """Locate a monospace TrueType font across Windows/macOS/Linux.

    With ``bold=True`` a bold face is preferred (thicker strokes give much
    denser glyph coverage); when none is installed the regular face is used.
    """
    override = os.environ.get("ASCII_ANIMATION_FONT")
    candidates: list[Path] = []
    if override:
        candidates.append(Path(override))
    windir = Path(os.environ.get("WINDIR", "C:/Windows"))
    fonts_dir = windir / "Fonts"
    regular = [
        fonts_dir / "consola.ttf",
        fonts_dir / "CascadiaMono.ttf",
        fonts_dir / "DejaVuSansMono.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf"),
        Path("/usr/share/fonts/noto/NotoSansMono-Regular.ttf"),
        Path("/System/Library/Fonts/Menlo.ttc"),
        Path("/Library/Fonts/DejaVuSansMono.ttf"),
        fonts_dir / "cour.ttf",
    ]
    if bold:
        candidates += [
            fonts_dir / "consolab.ttf",
            fonts_dir / "CascadiaMono-Bold.ttf",
            fonts_dir / "DejaVuSansMono-Bold.ttf",
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"),
            Path("/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"),
            Path("/usr/share/fonts/truetype/noto/NotoSansMono-Bold.ttf"),
            fonts_dir / "courbd.ttf",
        ]
    candidates += regular
    for candidate in candidates:
        try:
            if candidate.is_file():
                return str(candidate), candidate.name
        except OSError:
            continue
    return None, "Pillow default"


def _load_font(font_path: Optional[str], size: int) -> ImageFont.ImageFont:
    if font_path:
        try:
            return ImageFont.truetype(font_path, size=size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # very old Pillow
        return ImageFont.load_default()


def build_glyph_atlas(charset: str, style: RenderStyle = HD_STYLE) -> GlyphAtlas:
    """Rasterise every unique character once into a coverage-mask atlas."""
    charset = normalize_charset(charset)
    font_path, font_name = _find_monospace_font(style.bold)
    font = _load_font(font_path, style.font_size)
    unique = list(dict.fromkeys(charset))
    tiles: list[np.ndarray] = []
    for ch in unique:
        tile = Image.new("L", (style.cell_width, style.cell_height), 0)
        draw = ImageDraw.Draw(tile)
        if not ch.isspace():
            # Anchor "mm" centres by font metrics; a tiny downward nudge
            # compensates for the visual centre of monospace glyphs.
            draw.text(
                (style.cell_width / 2.0, style.cell_height / 2.0 + style.font_size * 0.02),
                ch,
                font=font,
                fill=255,
                anchor="mm",
            )
        tiles.append(np.asarray(tile, dtype=np.uint8))
    masks = np.stack(tiles, axis=0)
    unique_to_tile = {ch: i for i, ch in enumerate(unique)}
    tile_for_index = np.array([unique_to_tile[ch] for ch in charset], dtype=np.int32)
    return GlyphAtlas(
        charset=charset,
        style=style,
        masks=masks,
        tile_for_charset_index=tile_for_index,
        font_path=font_path,
        font_name=font_name,
    )


@lru_cache(maxsize=24)
def get_glyph_atlas(charset: str, style: RenderStyle = HD_STYLE) -> GlyphAtlas:
    return build_glyph_atlas(charset, style)


@lru_cache(maxsize=24)
def glyph_coverages(charset: str, style: RenderStyle = HD_STYLE) -> np.ndarray:
    """Measured ink coverage (0..1) of every glyph of ``charset`` in ``style``.

    The coverage of a glyph is the mean of its cell coverage mask, i.e. the
    fraction of the cell it actually paints.  Ramps are far from linear in
    that respect: in the bold styles ``@`` inks ~47% of its cell, ``#`` ~31%,
    ``=`` ~15% and ``.`` ~5%.  :func:`frame_to_ascii` uses these measurements
    to map brightness onto glyphs (see :func:`glyph_index_for_luminance`).
    """
    charset = normalize_charset(charset)
    atlas = get_glyph_atlas(charset, style)
    tiles = atlas.tile_for_charset_index
    return atlas.masks[tiles].astype(np.float32).mean(axis=(1, 2)) / 255.0


def glyph_index_for_luminance(target: np.ndarray, coverages: np.ndarray) -> np.ndarray:
    """Pick, for every target brightness in 0..1, the charset index with the
    closest measured ink coverage.

    Glyphs are matched by coverage rather than by their position in the ramp,
    so the ramp works for any ordering and non-monotonic ramps (``%`` inks
    less than ``#``) are still used at their true density.  The selection is
    monotonic in ``target`` and ties resolve to the sparser glyph.
    """
    target = np.asarray(target, dtype=np.float32)
    coverages = np.asarray(coverages, dtype=np.float32)
    n = int(coverages.size)
    if n == 0:
        raise ValueError("字符集不能为空。")
    if n == 1:
        return np.zeros(target.shape, dtype=np.int32)
    order = np.argsort(coverages, kind="stable")
    sorted_cov = coverages[order]
    pos = np.searchsorted(sorted_cov, target, side="left")
    lo = np.clip(pos - 1, 0, n - 1)
    hi = np.clip(pos, 0, n - 1)
    d_lo = np.abs(sorted_cov[lo] - target)
    d_hi = np.abs(sorted_cov[hi] - target)
    choose = np.where(d_lo <= d_hi, lo, hi)
    return order[choose].astype(np.int32)


def render_ascii_frame(
    frame: ASCIIFrame,
    charset: str,
    style: RenderStyle = HD_STYLE,
    background: Sequence[int] = BACKGROUND_RGB,
) -> Image.Image:
    """Render one ASCII frame to an RGB bitmap, fully vectorised.

    Glyphs are drawn in their source RGB colour over a uniform black canvas,
    blended through the pre-rendered glyph coverage mask.  Bright cells use
    dense glyphs in bright colours, dark cells use sparse glyphs in dark
    colours, so the picture is formed by symbols and symbol colour only - no
    per-cell background colour is ever painted.  Cells flagged in
    ``frame.background`` (and space characters) carry no glyph and stay pure
    black, so the background is empty black.  No Python loop runs per
    character.
    """
    atlas = get_glyph_atlas(normalize_charset(charset), style)
    if frame.char_indices.max(initial=0) >= len(atlas.tile_for_charset_index):
        raise ValueError("帧数据与当前字符集不匹配，无法渲染。")
    tiles = atlas.tile_for_charset_index[frame.char_indices]
    masks = atlas.masks[tiles].astype(np.float32) / 255.0  # (r, c, ch, cw)
    if frame.background is not None:
        bg_mask = np.asarray(frame.background, dtype=bool)
        if bg_mask.shape == (frame.rows, frame.cols) and bg_mask.any():
            masks = masks * (~bg_mask)[..., None, None]
    colors = frame.colors
    bg = [int(v) for v in np.asarray(background).reshape(-1)[:3]]
    rows, cols = frame.rows, frame.cols
    cell_h, cell_w = style.cell_height, style.cell_width
    # Blend one channel at a time: the per-channel broadcast is ~2x faster
    # than mixing all three channels in one (r, c, ch, cw, 3) float32 tensor
    # and produces the exact same pixels.
    out = np.empty((rows, cols, cell_h, cell_w, 3), dtype=np.uint8)
    for channel in range(3):
        col = colors[:, :, channel].astype(np.float32)[:, :, None, None]
        base = bg[channel]
        if base == 0:
            blended = col * masks
        else:
            blended = base + (col - base) * masks
        out[..., channel] = (blended + 0.5).astype(np.uint8)
    # (rows, cols, cell_h, cell_w, 3) -> (rows, cell_h, cols, cell_w, 3)
    out = out.transpose(0, 2, 1, 3, 4).reshape(rows * cell_h, cols * cell_w, 3)
    return Image.fromarray(out, "RGB")


# ---------------------------------------------------------------------------
# Static images (Pillow)
# ---------------------------------------------------------------------------

def _pil_to_rgb(image: Image.Image) -> np.ndarray:
    """Convert any Pillow image to RGB, compositing alpha over black.

    Compositing over black matches the pure black canvas: transparent areas
    either get detected as background and become black spaces, or map to the
    sparsest glyph in black and stay invisible - they never show up as white
    glyphs on the black stage.
    """
    has_alpha = image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info
    if has_alpha:
        rgba = image.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (0, 0, 0, 255))
        image = Image.alpha_composite(background, rgba)
    return np.asarray(image.convert("RGB"), dtype=np.uint8).copy()


def load_image(path: os.PathLike[str] | str) -> tuple[np.ndarray, MediaInfo]:
    """Load a single-frame image with Pillow.

    Multi-frame files (animated GIF / APNG / WebP) never reach this function
    through :func:`load_preview` or :func:`prepare_source`: those route any
    file with more than one frame to the animation backend below.
    """
    path_str = str(path)
    try:
        with Image.open(path) as image:
            oriented = ImageOps.exif_transpose(image)
            rgb = _pil_to_rgb(oriented)
    except Exception as exc:  # Pillow raises many exception types
        raise AsciiAnimationError(f"无法读取图片：{exc}") from exc

    height, width = int(rgb.shape[0]), int(rgb.shape[1])
    info = MediaInfo(
        path=path_str,
        kind="image",
        width=width,
        height=height,
        fps=0.0,
        duration=0.0,
        frame_count=1,
        has_audio=None,
        is_vfr=False,
        backend="Pillow",
        notes=[],
    )
    return rgb, info


# ---------------------------------------------------------------------------
# Animated images (GIF / APNG / animated WebP) through Pillow
# ---------------------------------------------------------------------------

#: GIF / WebP delays of 0 (or a single 10 ms tick) are shown as 100 ms per
#: frame by browsers; the same rule is applied here so playback speed matches
#: what the user sees in a browser or image viewer.
ANIMATED_DEFAULT_DELAY_MS = 100


def _probe_gif_fast(path: os.PathLike[str] | str) -> Optional[dict]:
    """Read GIF frame count, delays and loop count straight from the blocks.

    Pillow's ``n_frames`` / ``seek`` loop decodes every frame just to read its
    delay, which takes seconds on large GIFs (a 10 MB 120-frame GIF needs
    ~20 s).  The same numbers live in the Graphic Control Extensions, the
    image descriptors and the NETSCAPE application extension, so walking the
    block structure returns identical metadata in milliseconds.  Returns
    ``None`` for single-frame or unusual files so the caller falls back to
    Pillow.
    """
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError:
        return None
    size = len(data)
    if size < 13 or data[:6] not in (b"GIF87a", b"GIF89a"):
        return None
    width = int.from_bytes(data[6:8], "little")
    height = int.from_bytes(data[8:10], "little")
    packed = data[10]
    pos = 13
    if packed & 0x80:  # global colour table
        pos += 3 * (1 << ((packed & 7) + 1))
    delays: list[int] = []
    loop: Optional[int] = None
    pending_delay = 0
    try:
        while pos < size:
            marker = data[pos]
            pos += 1
            if marker == 0x3B:  # trailer
                break
            if marker == 0x21:  # extension block
                label = data[pos]
                pos += 1
                if label == 0xF9:  # graphic control extension: delay in 10 ms
                    if data[pos] != 4:
                        return None
                    pending_delay = int.from_bytes(data[pos + 2 : pos + 4], "little") * 10
                elif label == 0xFF:  # application extension (NETSCAPE loop count)
                    block_len = data[pos]
                    pos += 1
                    app = data[pos : pos + block_len]
                    pos += block_len
                    first = True
                    while True:
                        sub_len = data[pos]
                        pos += 1
                        if sub_len == 0:
                            break
                        sub = data[pos : pos + sub_len]
                        pos += sub_len
                        if (
                            first
                            and loop is None
                            and not delays
                            and app.startswith(b"NETSCAPE2.0")
                            and sub_len >= 3
                            and sub[0] == 1
                        ):
                            loop = int.from_bytes(sub[1:3], "little")
                        first = False
                    continue
                # Any extension is a chain of length-prefixed sub-blocks.
                while True:
                    sub_len = data[pos]
                    pos += 1
                    if sub_len == 0:
                        break
                    pos += sub_len
                continue
            if marker == 0x2C:  # image descriptor
                if pos + 9 > size:
                    return None
                flags = data[pos + 8]
                pos += 9
                if flags & 0x80:  # local colour table
                    pos += 3 * (1 << ((flags & 7) + 1))
                pos += 1  # LZW minimum code size
                while True:
                    sub_len = data[pos]
                    pos += 1
                    if sub_len == 0:
                        break
                    pos += sub_len
                delays.append(pending_delay)
                pending_delay = 0
                continue
            if marker == 0x00:  # padding between blocks
                continue
            return None
    except IndexError:
        return None
    if pos > size or len(delays) <= 1:
        return None
    raw_delays = delays
    normalized = [d if d >= 20 else ANIMATED_DEFAULT_DELAY_MS for d in raw_delays]
    duration = sum(normalized) / 1000.0
    fps = (len(normalized) / duration) if duration > 0 else 10.0
    return {
        "width": int(width),
        "height": int(height),
        "n_frames": len(normalized),
        "delays": normalized,
        "raw_delays": raw_delays,
        "duration": duration,
        "fps": fps,
        "loop": loop,
    }


def probe_animated_image(path: os.PathLike[str] | str) -> Optional[dict]:
    """Return timing metadata when the file holds more than one frame.

    Every image file with more than one frame is treated as an animation
    (animated GIF, APNG, animated WebP, ...).  GIFs are read from their block
    structure (:func:`_probe_gif_fast`) so large animations open instantly;
    other formats (and unusual GIFs) go through Pillow.  Single-frame images
    and unreadable files return ``None`` so the caller can fall back to
    :func:`load_image`, which reports the real error.
    """
    if str(path).lower().endswith(".gif"):
        fast = _probe_gif_fast(path)
        if fast is not None:
            return fast
    try:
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
    except Exception:
        return None
    delays = [d if d >= 20 else ANIMATED_DEFAULT_DELAY_MS for d in raw_delays]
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


def _pil_to_grid_rgb(image: Image.Image, cols: int, rows: int) -> np.ndarray:
    """Convert a Pillow image straight to a ``(rows, cols, 3)`` uint8 array.

    Same result as ``fit_array_to_grid(_pil_to_rgb(image), cols, rows)``
    (alpha composited over black, area-averaged when shrinking), but opaque
    frames are converted and resized in one pass without ever materialising
    the full-size RGB array, which makes decoding large animation frames
    several times faster.  Frames with transparency are composited over black
    (premultiplied) before resizing, so transparent pixels cannot bleed into
    the edges of the subject.
    """
    cols, rows = max(1, int(cols)), max(1, int(rows))
    size = (cols, rows)
    if cols <= image.width and rows <= image.height:
        resample = Image.Resampling.BOX
    else:
        resample = Image.Resampling.BILINEAR
    has_alpha = image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info
    if has_alpha:
        rgba = image.convert("RGBA")
        arr = np.asarray(rgba, dtype=np.uint16)
        premul = ((arr[..., :3] * arr[..., 3:4] + 127) // 255).astype(np.uint8)
        rgb = Image.fromarray(premul, "RGB")
    else:
        rgb = image.convert("RGB")
    if rgb.size != size:
        rgb = rgb.resize(size, resample)
    return np.array(rgb, dtype=np.uint8)


class _PillowVideo:
    """Decode a multi-frame image (animated GIF / APNG / WebP) as a video."""

    def __init__(self, path: str, meta: Optional[dict] = None):
        meta = meta or probe_animated_image(path)
        if meta is None:
            raise VideoBackendError("图片只有一帧，不是动画。")
        self.path = path
        self._n_frames = int(meta["n_frames"])
        notes: list[str] = []
        if any(delay != raw for delay, raw in zip(meta["delays"], meta["raw_delays"])):
            notes.append("部分帧延迟为 0 或过短，已按 100 ms/帧处理。")
        if len(set(meta["delays"])) > 1:
            notes.append(
                f"动画各帧延迟不一致（可变帧率），已按平均帧率 {meta['fps']:.2f} fps 处理。"
            )
        self.info = MediaInfo(
            path=path,
            kind="video",
            width=meta["width"],
            height=meta["height"],
            fps=float(meta["fps"]),
            duration=float(meta["duration"]),
            frame_count=self._n_frames,
            has_audio=False,
            is_vfr=len(set(meta["delays"])) > 1,
            backend="Pillow 动画",
            notes=notes,
        )

    def iter_rgb(
        self,
        cols: int,
        rows: int,
        max_frames: Optional[int] = None,
        cancel_event: Optional[threading.Event] = None,
        start: int = 0,
    ) -> Iterator[np.ndarray]:
        start = max(0, int(start))
        if start >= self._n_frames:
            return
        try:
            image = Image.open(self.path)
        except Exception as exc:
            raise VideoBackendError(f"Pillow 无法打开动画：{exc}") from exc
        count = 0
        index = start
        try:
            if index > 0:
                image.seek(index)
            while index < self._n_frames and (max_frames is None or count < max_frames):
                if cancel_event is not None and cancel_event.is_set():
                    raise ConversionCancelled("转换已取消。")
                rgb = _pil_to_grid_rgb(image, cols, rows)
                count += 1
                yield rgb
                index += 1
                if index < self._n_frames and (max_frames is None or count < max_frames):
                    image.seek(index)
        finally:
            try:
                image.close()
            except Exception:
                pass
        if count == 0:
            raise VideoBackendError("Pillow 未能从动画中解码任何帧。")


def open_image_animation(path: os.PathLike[str] | str) -> Optional[_PillowVideo]:
    """Return the animation backend when ``path`` has more than one frame."""
    meta = probe_animated_image(path)
    if meta is None:
        return None
    return _PillowVideo(str(path), meta)


# ---------------------------------------------------------------------------
# FFmpeg / OpenCV / imageio discovery and probing
# ---------------------------------------------------------------------------

def _no_window_kwargs() -> dict:
    if os.name == "nt":
        return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
    return {}


def find_ffmpeg() -> Optional[str]:
    """Find an FFmpeg executable: env override, PATH, then imageio-ffmpeg."""
    for env_name in ("ASCII_ANIMATION_FFMPEG", "FFMPEG_BINARY"):
        value = os.environ.get(env_name)
        if value and Path(value).is_file():
            return value
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg  # type: ignore

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and Path(exe).is_file():
            return str(exe)
    except Exception:
        pass
    return None


def find_ffprobe(ffmpeg_path: Optional[str] = None) -> Optional[str]:
    """Find ffprobe (env override, PATH, or next to the FFmpeg binary)."""
    for env_name in ("ASCII_ANIMATION_FFPROBE", "FFPROBE_BINARY"):
        value = os.environ.get(env_name)
        if value and Path(value).is_file():
            return value
    found = shutil.which("ffprobe")
    if found:
        return found
    if ffmpeg_path:
        directory = Path(ffmpeg_path).parent
        for name in ("ffprobe.exe", "ffprobe"):
            candidate = directory / name
            if candidate.is_file():
                return str(candidate)
    return None


def _parse_fraction(value: object) -> float:
    """Parse ffprobe rationals such as ``30000/1001`` safely."""
    if value is None:
        return 0.0
    text = str(value).strip()
    if not text or text in ("N/A", "0/0", "nan"):
        return 0.0
    try:
        if "/" in text:
            num, den = text.split("/", 1)
            den_f = float(den)
            return float(num) / den_f if den_f else 0.0
        result = float(text)
        return result if math.isfinite(result) else 0.0
    except (ValueError, ZeroDivisionError):
        return 0.0


def _valid_fps(value: float) -> bool:
    return math.isfinite(value) and 0.1 <= value <= 240.0


def _pick_fps(avg_fps: float, real_fps: float) -> tuple[float, bool]:
    """Choose a sane average FPS and guess whether the stream is VFR."""
    avg_ok = _valid_fps(avg_fps)
    real_ok = _valid_fps(real_fps)
    if avg_ok:
        fps = avg_fps
    elif real_ok:
        fps = real_fps
    else:
        fps = 25.0
    # For VFR files avg_frame_rate (average) differs from r_frame_rate (base).
    is_vfr = bool(avg_ok and real_ok and abs(real_fps - avg_fps) / avg_fps > 0.05)
    return float(fps), is_vfr


def _estimate_frame_count(nb_frames: object, duration: float, fps: float) -> int:
    try:
        count_f = float(nb_frames)
        if math.isfinite(count_f) and count_f > 0:
            return int(count_f)
    except (TypeError, ValueError, OverflowError):
        pass
    if math.isfinite(duration) and math.isfinite(fps) and duration > 0 and fps > 0:
        return max(1, int(round(duration * fps)))
    return 0


def _ffmpeg_vfr_note(fps: float, is_vfr: bool) -> list[str]:
    notes: list[str] = []
    if is_vfr:
        notes.append(f"检测到可变帧率（VFR），已按平均帧率 {fps:.3f} fps 归一化输出。")
    return notes


def _probe_with_ffprobe(ffprobe: str, path: str) -> MediaInfo:
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        path,
    ]
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        **_no_window_kwargs(),
    )
    if proc.returncode != 0:
        message = proc.stderr.decode("utf-8", "replace").strip() or f"ffprobe 退出码 {proc.returncode}"
        raise VideoBackendError(f"ffprobe 探测失败：{_short_text(message)}")
    try:
        payload = json.loads(proc.stdout.decode("utf-8", "replace"))
    except json.JSONDecodeError as exc:
        raise VideoBackendError(f"ffprobe 输出无法解析：{exc}") from exc

    streams = payload.get("streams") or []
    fmt = payload.get("format") or {}
    video = None
    for stream in streams:
        if stream.get("codec_type") != "video":
            continue
        if (stream.get("disposition") or {}).get("attached_pic"):
            continue
        video = stream
        break
    if video is None:
        raise VideoBackendError("文件中没有视频流。")

    width = int(video.get("width") or 0)
    height = int(video.get("height") or 0)
    # FFmpeg auto-rotates decoded frames; expose display dimensions instead.
    rotation: Optional[float] = None
    for side_data in video.get("side_data_list") or []:
        if "rotation" in side_data:
            try:
                rotation = float(side_data["rotation"])
            except (TypeError, ValueError):
                rotation = None
    if rotation is None:
        tags = video.get("tags") or {}
        try:
            rotation = float(tags.get("rotate")) if "rotate" in tags else None
        except (TypeError, ValueError):
            rotation = None
    if rotation is not None and int(round(rotation)) % 180 == 90:
        width, height = height, width
    if width <= 0 or height <= 0:
        raise VideoBackendError("无法获取视频分辨率。")

    avg_fps = _parse_fraction(video.get("avg_frame_rate"))
    real_fps = _parse_fraction(video.get("r_frame_rate"))
    fps, is_vfr = _pick_fps(avg_fps, real_fps)
    duration = _parse_fraction(video.get("duration")) or _parse_fraction(fmt.get("duration"))
    frame_count = _estimate_frame_count(video.get("nb_frames"), duration, fps)
    has_audio = any(stream.get("codec_type") == "audio" for stream in streams)

    notes = _ffmpeg_vfr_note(fps, is_vfr)
    if not has_audio:
        notes.append("输入视频没有音轨，将正常转换为无声动画。")
    return MediaInfo(
        path=path,
        kind="video",
        width=width,
        height=height,
        fps=fps,
        duration=duration,
        frame_count=frame_count,
        has_audio=has_audio,
        is_vfr=is_vfr,
        backend="FFmpeg",
        notes=notes,
    )


def _probe_with_ffmpeg_stderr(ffmpeg: str, path: str) -> MediaInfo:
    """Fallback metadata probe when ffprobe is unavailable.

    ``imageio-ffmpeg`` ships only the ffmpeg executable, so this parser makes
    the primary backend work without a separate ffprobe binary.
    """
    cmd = [ffmpeg, "-hide_banner", "-nostdin", "-i", path]
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        **_no_window_kwargs(),
    )
    text = proc.stderr.decode("utf-8", "replace")
    lines = text.splitlines()

    video_line = next((line for line in lines if "Stream #" in line and "Video:" in line), None)
    if video_line is None:
        raise VideoBackendError(f"无法识别视频流：{_short_text(text)}")

    resolution = re.search(r"Video:.*?[ ,](\d{2,5})x(\d{2,5})(?=[ ,\[]|$)", video_line)
    if not resolution:
        raise VideoBackendError("无法从 FFmpeg 输出解析视频分辨率。")
    width, height = int(resolution.group(1)), int(resolution.group(2))

    fps_match = re.search(r"(\d+(?:\.\d+)?)\s+fps", video_line)
    tbr_match = re.search(r"(\d+(?:\.\d+)?)\s+tbr", video_line)
    fps_value = float(fps_match.group(1)) if fps_match else 0.0
    tbr_value = float(tbr_match.group(1)) if tbr_match else 0.0
    fps = fps_value if _valid_fps(fps_value) else (tbr_value if _valid_fps(tbr_value) else 25.0)
    # For VFR streams FFmpeg prints e.g. "11.02 fps, 30 tbr" (average vs base).
    is_vfr = bool(
        _valid_fps(fps_value)
        and _valid_fps(tbr_value)
        and abs(tbr_value - fps_value) / fps_value > 0.05
    )

    duration = 0.0
    duration_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", text)
    if duration_match:
        hours, minutes, seconds = duration_match.groups()
        duration = int(hours) * 3600 + int(minutes) * 60 + float(seconds)

    has_audio = any("Stream #" in line and "Audio:" in line for line in lines)
    frame_count = _estimate_frame_count(None, duration, fps)
    notes = _ffmpeg_vfr_note(fps, is_vfr)
    if not (_valid_fps(fps_value) or _valid_fps(tbr_value)):
        notes.append("未能读取输入帧率，已按 25 fps 估算。")
    if not has_audio:
        notes.append("输入视频没有音轨，将正常转换为无声动画。")
    return MediaInfo(
        path=path,
        kind="video",
        width=width,
        height=height,
        fps=fps,
        duration=duration,
        frame_count=frame_count,
        has_audio=has_audio,
        is_vfr=is_vfr,
        backend="FFmpeg",
        notes=notes,
    )


def probe_video_ffmpeg(ffmpeg: str, path: str) -> MediaInfo:
    """Probe with ffprobe when present, otherwise parse ``ffmpeg -i``."""
    ffprobe = find_ffprobe(ffmpeg)
    if ffprobe:
        try:
            return _probe_with_ffprobe(ffprobe, path)
        except Exception as exc:
            # Fall through to the ffmpeg stderr parser; if that also fails the
            # caller receives the more specific ffmpeg error.
            try:
                return _probe_with_ffmpeg_stderr(ffmpeg, path)
            except Exception:
                raise exc
    return _probe_with_ffmpeg_stderr(ffmpeg, path)


# ---------------------------------------------------------------------------
# Output stream inspection (used by the MP4 exporter and verification)
# ---------------------------------------------------------------------------

@dataclass
class StreamInfo:
    """Video/audio stream facts about an existing media file."""

    has_video: bool = False
    has_audio: bool = False
    video_codec: str = ""
    audio_codec: str = ""
    pix_fmt: str = ""
    width: int = 0
    height: int = 0
    video_fps: float = 0.0
    video_duration: float = 0.0
    audio_duration: float = 0.0
    format_duration: float = 0.0


def _probe_streams_ffprobe(ffprobe: str, path: str) -> StreamInfo:
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        path,
    ]
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        **_no_window_kwargs(),
    )
    if proc.returncode != 0:
        message = proc.stderr.decode("utf-8", "replace").strip() or f"ffprobe 退出码 {proc.returncode}"
        raise VideoBackendError(f"ffprobe 探测失败：{_short_text(message)}")
    try:
        payload = json.loads(proc.stdout.decode("utf-8", "replace"))
    except json.JSONDecodeError as exc:
        raise VideoBackendError(f"ffprobe 输出无法解析：{exc}") from exc

    streams = payload.get("streams") or []
    fmt = payload.get("format") or {}
    info = StreamInfo(format_duration=_parse_fraction(fmt.get("duration")))
    for stream in streams:
        codec_type = stream.get("codec_type")
        if codec_type == "video" and not info.has_video:
            if (stream.get("disposition") or {}).get("attached_pic"):
                continue
            info.has_video = True
            info.video_codec = str(stream.get("codec_name") or "")
            info.pix_fmt = str(stream.get("pix_fmt") or "")
            info.width = int(stream.get("width") or 0)
            info.height = int(stream.get("height") or 0)
            info.video_fps = _parse_fraction(stream.get("avg_frame_rate")) or _parse_fraction(
                stream.get("r_frame_rate")
            )
            info.video_duration = _parse_fraction(stream.get("duration"))
        elif codec_type == "audio" and not info.has_audio:
            info.has_audio = True
            info.audio_codec = str(stream.get("codec_name") or "")
            info.audio_duration = _parse_fraction(stream.get("duration"))
    if info.video_duration <= 0:
        info.video_duration = info.format_duration
    if info.has_audio and info.audio_duration <= 0:
        info.audio_duration = info.format_duration
    return info


def _probe_streams_ffmpeg_stderr(ffmpeg: str, path: str) -> StreamInfo:
    """Best-effort stream inspection when only the FFmpeg binary is present.

    ``ffmpeg -i`` reports the container duration (used for both streams) plus
    codec, pixel format, resolution and frame rate; ffprobe is required for
    exact per-stream durations.
    """
    cmd = [ffmpeg, "-hide_banner", "-nostdin", "-i", path]
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
        **_no_window_kwargs(),
    )
    text = proc.stderr.decode("utf-8", "replace")
    lines = text.splitlines()

    info = StreamInfo()
    duration = 0.0
    duration_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", text)
    if duration_match:
        hours, minutes, seconds = duration_match.groups()
        duration = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    info.format_duration = duration

    video_line = next((line for line in lines if "Stream #" in line and "Video:" in line), None)
    if video_line is not None:
        info.has_video = True
        codec_match = re.search(r"Video:\s*([A-Za-z0-9_]+)", video_line)
        info.video_codec = codec_match.group(1) if codec_match else ""
        pix_match = re.search(r"Video:\s*[A-Za-z0-9_]+[^,]*,\s*([A-Za-z0-9_]+)", video_line)
        info.pix_fmt = pix_match.group(1) if pix_match else ""
        resolution = re.search(r"Video:.*?[ ,](\d{2,5})x(\d{2,5})(?=[ ,\[]|$)", video_line)
        if resolution:
            info.width, info.height = int(resolution.group(1)), int(resolution.group(2))
        fps_match = re.search(r"(\d+(?:\.\d+)?)\s+fps", video_line)
        info.video_fps = float(fps_match.group(1)) if fps_match else 0.0
        info.video_duration = duration

    audio_line = next((line for line in lines if "Stream #" in line and "Audio:" in line), None)
    if audio_line is not None:
        info.has_audio = True
        codec_match = re.search(r"Audio:\s*([A-Za-z0-9_]+)", audio_line)
        info.audio_codec = codec_match.group(1) if codec_match else ""
        info.audio_duration = duration

    if not info.has_video and not info.has_audio:
        raise VideoBackendError(f"无法识别媒体流：{_short_text(text)}")
    return info


def probe_streams(path: os.PathLike[str] | str, ffmpeg: Optional[str] = None) -> StreamInfo:
    """Inspect an existing media file's video/audio streams.

    Uses ffprobe (exact per-stream durations) when available and falls back to
    parsing ``ffmpeg -i``.  Raises :class:`AsciiAnimationError` when neither
    tool is available or the file cannot be inspected.
    """
    ffmpeg_path = ffmpeg or find_ffmpeg()
    ffprobe = find_ffprobe(ffmpeg_path) if ffmpeg_path else None
    if ffprobe is None:
        ffprobe = find_ffprobe()
    if ffprobe:
        try:
            return _probe_streams_ffprobe(ffprobe, str(path))
        except Exception as exc:
            if not ffmpeg_path:
                raise
            try:
                return _probe_streams_ffmpeg_stderr(ffmpeg_path, str(path))
            except Exception:
                raise exc
    if not ffmpeg_path:
        raise AsciiAnimationError("未找到 FFmpeg / ffprobe，无法探测媒体流信息。")
    return _probe_streams_ffmpeg_stderr(ffmpeg_path, str(path))


def has_audio_stream(path: os.PathLike[str] | str, ffmpeg: Optional[str] = None) -> Optional[bool]:
    """Return whether ``path`` contains an audio stream, or ``None`` if unknown."""
    try:
        return probe_streams(path, ffmpeg).has_audio
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Video decoding backends
# ---------------------------------------------------------------------------

def _short_text(text: str, limit: int = 500) -> str:
    compact = " ".join(str(text).split())
    return compact if len(compact) <= limit else compact[: limit - 1] + "…"


def _read_exact(stream, size: int) -> Optional[bytes]:
    data = stream.read(size)
    if not data:
        return None
    if len(data) == size:
        return data
    chunks = [data]
    remaining = size - len(data)
    while remaining > 0:
        chunk = stream.read(remaining)
        if not chunk:
            return None
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


class _FFmpegVideo:
    """Decode video frames through an FFmpeg rawvideo pipe."""

    def __init__(self, path: str, ffmpeg: Optional[str] = None):
        self.path = path
        self.ffmpeg = ffmpeg or find_ffmpeg()
        if not self.ffmpeg:
            raise VideoBackendError("未找到 FFmpeg 可执行文件。")
        self.info = probe_video_ffmpeg(self.ffmpeg, path)
        self._fps_args = ["-fps_mode", "passthrough"]

    def iter_rgb(
        self,
        cols: int,
        rows: int,
        max_frames: Optional[int] = None,
        cancel_event: Optional[threading.Event] = None,
        start: int = 0,
    ) -> Iterator[np.ndarray]:
        frame_bytes = cols * rows * 3
        scale = f"scale={cols}:{rows}:flags=area"
        # Seek input-side for trimmed ranges: FFmpeg's accurate seek discards
        # everything before the requested timestamp, so the first frame read
        # is the frame at ``start`` (for constant frame rate footage the
        # timestamp (start - 0.5) / fps falls strictly between frame start-1
        # and frame start).
        seek_args: list[str] = []
        start = max(0, int(start))
        if start > 0 and _valid_fps(self.info.fps):
            seek_time = (start - 0.5) / self.info.fps
            if seek_time > 0:
                seek_args = ["-ss", f"{seek_time:.6f}"]
        base_cmd = [
            self.ffmpeg,
            "-hide_banner",
            "-v",
            "error",
            "-nostdin",
            *seek_args,
            "-i",
            self.path,
            "-an",
            "-sn",
            "-dn",
            "-vf",
            scale,
            *self._fps_args,
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]

        for attempt in range(2):
            count = 0
            stopped_early = False
            errfile = tempfile.TemporaryFile()
            proc: Optional[subprocess.Popen] = None
            rc = -1
            err_text = ""
            try:
                proc = subprocess.Popen(
                    base_cmd,
                    stdout=subprocess.PIPE,
                    stderr=errfile,
                    bufsize=max(frame_bytes * 2, 65536),
                    **_no_window_kwargs(),
                )
                while max_frames is None or count < max_frames:
                    if cancel_event is not None and cancel_event.is_set():
                        raise ConversionCancelled("转换已取消。")
                    buf = _read_exact(proc.stdout, frame_bytes)
                    if buf is None:
                        break
                    arr = np.frombuffer(buf, dtype=np.uint8).reshape(rows, cols, 3).copy()
                    count += 1
                    yield arr
                else:
                    stopped_early = True
            finally:
                if proc is not None:
                    if proc.poll() is None:
                        try:
                            proc.kill()
                        except OSError:
                            pass
                    try:
                        rc = proc.wait(timeout=10)
                    except Exception:
                        rc = -1
                    if proc.stdout is not None:
                        try:
                            proc.stdout.close()
                        except OSError:
                            pass
                try:
                    errfile.seek(0)
                    err_text = errfile.read().decode("utf-8", "replace").strip()
                except Exception:
                    err_text = ""
                try:
                    errfile.close()
                except OSError:
                    pass

            if cancel_event is not None and cancel_event.is_set():
                raise ConversionCancelled("转换已取消。")

            lower_err = err_text.lower()
            if count == 0 and rc != 0 and self._fps_args and "fps_mode" in lower_err:
                # FFmpeg < 5.1 does not know -fps_mode; retry without it.
                self._fps_args = []
                base_cmd = [part for part in base_cmd if part not in ("-fps_mode", "passthrough")]
                continue
            if count == 0 and rc != 0:
                raise VideoBackendError(f"FFmpeg 解码失败：{_short_text(err_text) or f'退出码 {rc}'}")
            if count == 0:
                raise VideoBackendError("FFmpeg 未解码出任何视频帧。")
            if rc != 0 and not stopped_early:
                raise VideoBackendError(f"FFmpeg 解码中断：{_short_text(err_text) or f'退出码 {rc}'}")
            return


class _OpenCVVideo:
    """Fallback decoder backed by OpenCV (``opencv-python``)."""

    def __init__(self, path: str):
        try:
            import cv2  # type: ignore
        except Exception as exc:
            raise VideoBackendError("未安装 OpenCV（opencv-python）。") from exc
        self.cv2 = cv2
        self.path = path
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            cap.release()
            raise VideoBackendError("OpenCV 无法打开该视频文件。")
        try:
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
            fps_value = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
            frames_value = float(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0)
        finally:
            cap.release()
        if width <= 0 or height <= 0:
            raise VideoBackendError("OpenCV 无法读取视频分辨率。")
        fps = fps_value if _valid_fps(fps_value) else 25.0
        frame_count = int(round(frames_value)) if frames_value > 0 else 0
        notes = ["OpenCV 后端不检测音轨；输出始终不保留音频。"]
        if not _valid_fps(fps_value):
            notes.append("OpenCV 未能读取有效帧率，已按 25 fps 估算。")
        self.info = MediaInfo(
            path=path,
            kind="video",
            width=width,
            height=height,
            fps=fps,
            duration=(frame_count / fps) if frame_count > 0 else 0.0,
            frame_count=frame_count,
            has_audio=None,
            is_vfr=False,
            backend="OpenCV",
            notes=notes,
        )

    def iter_rgb(
        self,
        cols: int,
        rows: int,
        max_frames: Optional[int] = None,
        cancel_event: Optional[threading.Event] = None,
        start: int = 0,
    ) -> Iterator[np.ndarray]:
        cv2 = self.cv2
        cap = cv2.VideoCapture(self.path)
        if not cap.isOpened():
            cap.release()
            raise VideoBackendError("OpenCV 无法打开该视频文件。")
        start = max(0, int(start))
        skipped = 0
        count = 0
        try:
            while skipped < start:
                if cancel_event is not None and cancel_event.is_set():
                    raise ConversionCancelled("转换已取消。")
                ok, _frame = cap.read()
                if not ok:
                    break
                skipped += 1
            while max_frames is None or count < max_frames:
                if cancel_event is not None and cancel_event.is_set():
                    raise ConversionCancelled("转换已取消。")
                ok, frame = cap.read()
                if not ok or frame is None:
                    break
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                if rgb.shape[1] != cols or rgb.shape[0] != rows:
                    interpolation = cv2.INTER_AREA if cols <= rgb.shape[1] else cv2.INTER_LINEAR
                    rgb = cv2.resize(rgb, (cols, rows), interpolation=interpolation)
                count += 1
                yield np.ascontiguousarray(rgb)
        finally:
            cap.release()
        if count == 0:
            raise VideoBackendError("OpenCV 未能从视频中解码任何帧。")


class _ImageIOVideo:
    """Last-resort decoder backed by imageio (FFmpeg or PyAV plugin)."""

    def __init__(self, path: str):
        try:
            import imageio.v2 as imageio  # type: ignore
        except Exception as exc:
            raise VideoBackendError("未安装 imageio。") from exc
        self.imageio = imageio
        self.path = path
        try:
            reader = imageio.get_reader(path)
        except Exception as exc:
            raise VideoBackendError(f"imageio 无法打开视频：{exc}") from exc
        try:
            meta = reader.get_meta_data() or {}
        except Exception:
            meta = {}
        finally:
            try:
                reader.close()
            except Exception:
                pass
        size = meta.get("size") or (0, 0)
        try:
            width, height = int(size[0]), int(size[1])
        except Exception:
            width, height = 0, 0
        if width <= 0 or height <= 0:
            raise VideoBackendError("imageio 无法读取视频分辨率。")
        fps_value = float(meta.get("fps") or 0.0)
        fps = fps_value if _valid_fps(fps_value) else 25.0
        try:
            duration = float(meta.get("duration") or 0.0)
        except (TypeError, ValueError):
            duration = 0.0
        if not math.isfinite(duration) or duration < 0:
            duration = 0.0
        frame_count = _estimate_frame_count(meta.get("nframes"), duration, fps)
        self.info = MediaInfo(
            path=path,
            kind="video",
            width=width,
            height=height,
            fps=fps,
            duration=duration,
            frame_count=frame_count,
            has_audio=None,
            is_vfr=False,
            backend="imageio",
            notes=["imageio 后端不检测音轨；输出始终不保留音频。"],
        )

    def iter_rgb(
        self,
        cols: int,
        rows: int,
        max_frames: Optional[int] = None,
        cancel_event: Optional[threading.Event] = None,
        start: int = 0,
    ) -> Iterator[np.ndarray]:
        reader = self.imageio.get_reader(self.path)
        start = max(0, int(start))
        seen = 0
        count = 0
        try:
            for frame in reader:
                if seen < start:
                    seen += 1
                    continue
                if max_frames is not None and count >= max_frames:
                    break
                if cancel_event is not None and cancel_event.is_set():
                    raise ConversionCancelled("转换已取消。")
                arr = np.asarray(frame)
                if arr.ndim == 2:
                    arr = np.repeat(arr[..., None], 3, axis=2)
                elif arr.ndim == 3 and arr.shape[2] >= 4:
                    arr = arr[..., :3]
                arr = np.ascontiguousarray(arr, dtype=np.uint8)
                if arr.shape[1] != cols or arr.shape[0] != rows:
                    arr = fit_array_to_grid(arr, cols, rows)
                count += 1
                yield arr
        finally:
            try:
                reader.close()
            except Exception:
                pass
        if count == 0:
            raise VideoBackendError("imageio 未能从视频中解码任何帧。")


_BACKENDS = {
    "ffmpeg": _FFmpegVideo,
    "opencv": _OpenCVVideo,
    "imageio": _ImageIOVideo,
}


def open_video(path: os.PathLike[str] | str, backend: str = "auto"):
    """Open a video with automatic fallback: FFmpeg -> OpenCV -> imageio.

    ``backend`` can force ``"ffmpeg"``, ``"opencv"`` or ``"imageio"``; the
    environment variable ``ASCII_ANIMATION_BACKEND`` does the same when
    ``backend`` is ``"auto"``.
    """
    path_str = str(path)
    requested = (backend or "auto").strip().lower()
    if requested == "auto":
        requested = (os.environ.get("ASCII_ANIMATION_BACKEND") or "auto").strip().lower()
    if requested in ("auto", ""):
        order = ["ffmpeg", "opencv", "imageio"]
    elif requested in _BACKENDS:
        order = [requested]
    else:
        raise VideoBackendError(f"未知的视频后端：{backend}")

    errors: list[str] = []
    for name in order:
        if name == "ffmpeg" and not find_ffmpeg():
            errors.append("ffmpeg：未找到可执行文件（可运行 pip install imageio-ffmpeg）")
            continue
        try:
            return _BACKENDS[name](path_str)
        except ConversionCancelled:
            raise
        except Exception as exc:
            errors.append(f"{name}：{exc}")
    detail = "；".join(errors) if errors else "没有可用后端"
    raise VideoBackendError(f"无法打开视频文件。已尝试的后端 → {detail}")


# ---------------------------------------------------------------------------
# Preview and export frame providers
# ---------------------------------------------------------------------------

class FrameGrabber:
    """Random-access RGB frames at preview resolution (thread-safe).

    The interactive timeline uses this to jump to any frame without decoding
    the whole clip: static images return their single frame, animated images
    are decoded through Pillow, and videos are seeked with FFmpeg (one frame
    per call) or, when FFmpeg is not available, by decoding from the start
    with the active backend.  A small LRU cache keeps recently shown frames
    so stepping back and forth is instant.
    """

    def __init__(
        self,
        path: os.PathLike[str] | str,
        *,
        backend: str = "auto",
        width: int = PREVIEW_BASE_WIDTH,
        cache_size: int = 8,
    ):
        path_str = str(path)
        self.path = path_str
        self.kind = media_kind(path_str)
        self._lock = threading.RLock()
        self._cache: "OrderedDict[int, np.ndarray]" = OrderedDict()
        self._cache_size = max(1, int(cache_size))
        self._static: Optional[np.ndarray] = None
        self._animation: Optional[_PillowVideo] = None
        self._image = None  # persistent Pillow handle for animations
        self._last_index = -1
        self._video = None
        self._ffmpeg: Optional[str] = None

        if self.kind == "image":
            animation = open_image_animation(path_str)
            if animation is None:
                rgb, info = load_image(path_str)
                self._static = rgb
                self.info = info
                self.total_frames = 1
            else:
                self._animation = animation
                self.info = animation.info
                self.kind = "video"
                self.total_frames = int(animation.info.frame_count or 0)
        else:
            video = open_video(path_str, backend=backend)
            self._video = video
            self.info = video.info
            self.total_frames = int(video.info.frame_count or 0)
            self._ffmpeg = find_ffmpeg()

        info = self.info
        preview_cols = min(int(width), max(1, int(info.width)))
        self.cols = preview_cols
        self.rows = max(1, int(round(preview_cols * float(info.height) / float(info.width))))

    @property
    def is_animation(self) -> bool:
        """True when the source is a multi-frame image decoded by Pillow."""
        return self._animation is not None

    # -- random access ---------------------------------------------------

    def rgb(self, index: int) -> np.ndarray:
        """Return the RGB frame at ``index`` (0-based) at preview resolution."""
        with self._lock:
            if self._static is not None:
                return self._static
            idx = max(0, int(index))
            if self.total_frames > 0:
                idx = min(idx, self.total_frames - 1)
            cached = self._cache.get(idx)
            if cached is not None:
                self._cache.move_to_end(idx)
                return cached
            if self._animation is not None:
                arr = self._animation_frame(idx)
            else:
                arr = self._video_frame(idx)
            self._cache[idx] = arr
            while len(self._cache) > self._cache_size:
                self._cache.popitem(last=False)
            return arr

    def _animation_frame(self, idx: int) -> np.ndarray:
        if self._image is None:
            try:
                self._image = Image.open(self.path)
            except Exception as exc:
                raise AsciiAnimationError(f"无法读取动画：{exc}") from exc
        image = self._image
        try:
            if idx != self._last_index:
                image.seek(idx)
                self._last_index = idx
            rgb = _pil_to_grid_rgb(image, self.cols, self.rows)
        except Exception as exc:
            raise AsciiAnimationError(f"无法解码第 {idx + 1} 帧：{exc}") from exc
        return rgb

    def _video_frame(self, idx: int) -> np.ndarray:
        if self._ffmpeg:
            arr = self._ffmpeg_frame(idx)
            if arr is not None:
                return arr
        # Fallback: decode from the start with the active backend.
        last: Optional[np.ndarray] = None
        for i, rgb in enumerate(self._video.iter_rgb(self.cols, self.rows, max_frames=idx + 1)):
            if i == idx:
                last = rgb
                break
        if last is None:
            raise AsciiAnimationError(f"未能解码第 {idx + 1} 帧。")
        return np.ascontiguousarray(last)

    def _ffmpeg_frame(self, idx: int) -> Optional[np.ndarray]:
        frame_bytes = self.cols * self.rows * 3
        cmd = [self._ffmpeg, "-hide_banner", "-v", "error", "-nostdin"]
        if idx > 0 and _valid_fps(self.info.fps):
            cmd += ["-ss", f"{max(0.0, (idx - 0.5) / self.info.fps):.6f}"]
        cmd += [
            "-i",
            self.path,
            "-an",
            "-sn",
            "-dn",
            "-frames:v",
            "1",
            "-vf",
            f"scale={self.cols}:{self.rows}:flags=area",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
        try:
            proc = subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=60,
                **_no_window_kwargs(),
            )
        except Exception:
            return None
        if len(proc.stdout) < frame_bytes:
            return None
        return np.frombuffer(proc.stdout[:frame_bytes], dtype=np.uint8).reshape(self.rows, self.cols, 3).copy()

    # -- sequential access (playback) -------------------------------------

    def iter_range(
        self,
        start: int,
        count: Optional[int],
        cancel_event: Optional[threading.Event] = None,
    ) -> Iterator[np.ndarray]:
        """Yield preview-resolution RGB frames from ``start`` (for playback)."""
        if self._static is not None:
            if count is None or count > 0:
                yield self._static
            return
        if self._animation is not None:
            yield from self._animation.iter_rgb(self.cols, self.rows, count, cancel_event, start=start)
            return
        if self._ffmpeg is not None and isinstance(self._video, _FFmpegVideo):
            yield from self._video.iter_rgb(self.cols, self.rows, count, cancel_event, start=start)
            return
        skipped = 0
        limit = None if count is None else start + count
        for rgb in self._video.iter_rgb(self.cols, self.rows, limit, cancel_event):
            if skipped < start:
                skipped += 1
                continue
            yield rgb

    def close(self) -> None:
        with self._lock:
            if self._image is not None:
                try:
                    self._image.close()
                except Exception:
                    pass
                self._image = None
                self._last_index = -1
            self._cache.clear()

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:
            pass


@dataclass
class PreviewData:
    """Cached RGB base frame plus media metadata for interactive preview."""

    rgb: np.ndarray
    info: MediaInfo
    total_frames: int
    truncated: bool
    notes: list[str]
    grabber: Optional[FrameGrabber] = None

    def make_frame(self, settings: ConversionSettings, index: int = 0) -> ASCIIFrame:
        s = settings.validated()
        rgb = self.rgb_for(index)
        return PreviewData.make_frame_from_rgb(rgb, s)

    def rgb_for(self, index: int) -> np.ndarray:
        if index <= 0 or self.grabber is None:
            return self.rgb
        return self.grabber.rgb(index)

    @staticmethod
    def make_frame_from_rgb(rgb: np.ndarray, settings: ConversionSettings) -> ASCIIFrame:
        """Render an arbitrary preview-resolution RGB frame with ``settings``."""
        s = settings.validated()
        cols, rows = compute_grid(rgb.shape[1], rgb.shape[0], s.width)
        small = fit_array_to_grid(rgb, cols, rows)
        return settings_to_ascii(small, s)


def _limit_info(info: MediaInfo, max_frames: int) -> tuple[int, bool, list[str]]:
    notes = list(info.notes)
    frame_count = int(info.frame_count or 0)
    if frame_count > max_frames:
        notes.append(
            f"视频约 {frame_count} 帧，超过帧数上限 {max_frames}，仅处理前 {max_frames} 帧。"
        )
        return max_frames, True, notes
    if frame_count <= 0:
        notes.append(f"无法预估视频总帧数，最多处理 {max_frames} 帧。")
        return 0, False, notes
    return frame_count, False, notes


def resolve_frame_range(
    start: int,
    end: Optional[int],
    available: int,
) -> tuple[int, Optional[int], Optional[int]]:
    """Clamp a requested trim range to the frames that are available.

    ``available`` is the number of decodable frames (0 when the total is
    unknown).  ``start`` / ``end`` are inclusive 0-based frame indices, ``end``
    may be ``None`` for "until the last frame".  Returns ``(start, end, count)``
    where ``count`` is ``None`` only for an open-ended range of unknown length.
    """
    start = max(0, int(start))
    if available > 0:
        start = min(start, available - 1)
        last = available - 1 if end is None else min(int(end), available - 1)
        last = max(start, last)
        return start, last, last - start + 1
    if end is None:
        return start, None, None
    last = max(start, int(end))
    return start, last, last - start + 1


def load_preview(
    path: os.PathLike[str] | str,
    settings: Optional[ConversionSettings] = None,
    backend: str = "auto",
) -> PreviewData:
    """Load the media metadata, the first frame and a random-access grabber."""
    s = (settings or ConversionSettings()).validated()
    path_str = str(path)
    grabber = FrameGrabber(path_str, backend=backend)
    info = grabber.info
    if grabber.kind == "image":
        return PreviewData(
            rgb=grabber.rgb(0),
            info=info,
            total_frames=1,
            truncated=False,
            notes=list(info.notes),
            grabber=grabber,
        )
    total, truncated, notes = _limit_info(info, s.max_frames)
    try:
        rgb = grabber.rgb(0)
    except AsciiAnimationError:
        grabber.close()
        raise
    return PreviewData(
        rgb=rgb,
        info=info,
        total_frames=total,
        truncated=truncated,
        notes=notes,
        grabber=grabber,
    )


class FrameSequence:
    """Lazy, re-iterable source of ASCII frames for exporters.

    Static images yield one frame.  Animations and videos decode on demand,
    so arbitrarily long inputs never require holding all frames in memory.
    ``start_frame`` / ``max_frames`` select the trimmed range that is yielded.
    """

    def __init__(
        self,
        *,
        kind: str,
        info: MediaInfo,
        settings: ConversionSettings,
        cols: int,
        rows: int,
        total_frames: int,
        truncated: bool,
        notes: list[str],
        rgb: Optional[np.ndarray] = None,
        video=None,
        max_frames: Optional[int] = None,
        start_frame: int = 0,
    ):
        self.kind = kind
        self.info = info
        self.settings = settings
        self.cols = cols
        self.rows = rows
        self.total_frames = total_frames
        self.truncated = truncated
        self.notes = notes
        self.backend = info.backend
        self.fps = info.fps
        self.start_frame = max(0, int(start_frame))
        self._rgb = rgb
        self._video = video
        self._max_frames = max_frames

    def _iter_frames(
        self,
        limit: Optional[int],
        progress: Optional[ProgressCallback],
        cancel_event: Optional[threading.Event],
    ) -> Iterator[ASCIIFrame]:
        s = self.settings
        if self.kind == "image":
            assert self._rgb is not None
            small = fit_array_to_grid(self._rgb, self.cols, self.rows)
            frame = settings_to_ascii(small, s)
            if progress is not None:
                progress(1, 1, "已渲染当前帧")
            yield frame
            return

        assert self._video is not None
        count = 0
        for rgb in self._video.iter_rgb(
            self.cols, self.rows, limit, cancel_event, start=self.start_frame
        ):
            count += 1
            frame = settings_to_ascii(rgb, s)
            if progress is not None:
                progress(count, self.total_frames, f"正在渲染第 {count} 帧")
            yield frame

    def iter_frames(
        self,
        progress: Optional[ProgressCallback] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> Iterator[ASCIIFrame]:
        return self._iter_frames(self._max_frames, progress, cancel_event)

    def first_frame(
        self,
        progress: Optional[ProgressCallback] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> ASCIIFrame:
        def first_progress(current: int, total: int, stage: str) -> None:
            if progress is not None:
                progress(1, 1, stage)

        gen = self._iter_frames(1, first_progress, cancel_event)
        try:
            frame = next(gen)
        except StopIteration as exc:
            raise AsciiAnimationError("未能从输入中生成任何 ASCII 帧。") from exc
        finally:
            gen.close()
        return frame


def prepare_source(
    path: os.PathLike[str] | str,
    settings: Optional[ConversionSettings] = None,
    backend: str = "auto",
) -> FrameSequence:
    """Probe the input and build a :class:`FrameSequence` for exporters."""
    s = (settings or ConversionSettings()).validated()
    path_str = str(path)
    kind = media_kind(path_str)
    if kind == "image":
        animation = open_image_animation(path_str)
        if animation is None:
            rgb, info = load_image(path_str)
            cols, rows = compute_grid(rgb.shape[1], rgb.shape[0], s.width)
            return FrameSequence(
                kind="image",
                info=info,
                settings=s,
                cols=cols,
                rows=rows,
                total_frames=1,
                truncated=False,
                notes=list(info.notes),
                rgb=rgb,
                max_frames=1,
            )
        video = animation
    else:
        video = open_video(path_str, backend=backend)

    info = video.info
    cols, rows = compute_grid(info.width, info.height, s.width)
    available, truncated, notes = _limit_info(info, s.max_frames)
    start, end, count = resolve_frame_range(s.trim_start, s.trim_end, available)
    if available > 0 and (start != 0 or count != available):
        if count == 1:
            notes.append(f"已裁剪：仅导出第 {start + 1} 帧（共 1 帧）。")
        else:
            notes.append(f"已裁剪：仅导出第 {start + 1}–{start + count} 帧（共 {count} 帧）。")
    return FrameSequence(
        kind="video",
        info=info,
        settings=s,
        cols=cols,
        rows=rows,
        total_frames=count or 0,
        truncated=truncated,
        notes=notes,
        video=video,
        max_frames=count,
        start_frame=start,
    )


def max_input_file_bytes() -> int:
    """Byte limit for input files (``MAX_INPUT_FILE_MB``, env overridable)."""
    override = os.environ.get("ASCII_ANIMATION_MAX_INPUT_MB")
    if override:
        try:
            value = float(override)
        except ValueError:
            value = 0.0
        if value > 0:
            return max(1, int(value * 1024 * 1024))
    return MAX_INPUT_FILE_MB * 1024 * 1024


def max_input_file_label() -> str:
    """Human readable limit, e.g. ``"5"`` or ``"12.5"`` (in MB)."""
    megabytes = max_input_file_bytes() / (1024 * 1024)
    if abs(megabytes - round(megabytes)) < 1e-6:
        return f"{megabytes:.0f}"
    return f"{megabytes:.1f}"


def check_input_file_size(path: os.PathLike[str] | str) -> None:
    """Refuse inputs larger than the configured limit with a clear message."""
    path_obj = Path(path)
    try:
        size = path_obj.stat().st_size
    except OSError:
        return
    limit = max_input_file_bytes()
    if size > limit:
        raise AsciiAnimationError(
            f"文件过大：{path_obj.name} 为 {size / (1024 * 1024):.1f} MB，"
            f"超过最大允许的 {max_input_file_label()} MB。"
        )


def media_kind(path: os.PathLike[str] | str) -> str:
    """Classify an input path as ``image`` or ``video`` by extension."""
    path_obj = Path(path)
    if not path_obj.exists():
        raise AsciiAnimationError(f"文件不存在：{path_obj}")
    if not path_obj.is_file():
        raise AsciiAnimationError(f"不是有效文件：{path_obj}")
    check_input_file_size(path_obj)
    suffix = path_obj.suffix.lower()
    if suffix in IMAGE_EXTENSIONS:
        return "image"
    if suffix in VIDEO_EXTENSIONS:
        return "video"
    raise UnsupportedFormatError(
        f"不支持的输入格式：{suffix or '无扩展名'}。支持："
        + "、".join(sorted(ext.lstrip(".").upper() for ext in SUPPORTED_EXTENSIONS))
    )


def gif_frame_rate(fps: float) -> tuple[float, int, Optional[str]]:
    """Return (effective_fps, delay_ms, note) for GIF timing.

    GIF stores delays in centiseconds, so the practical frame rate is capped
    at 50 fps and delays are rounded to 10 ms.
    """
    if not math.isfinite(fps) or fps <= 0:
        fps = 10.0
    note: Optional[str] = None
    effective = float(fps)
    if effective > GIF_MAX_FPS:
        effective = GIF_MAX_FPS
        note = f"输入帧率 {fps:.2f} fps 超过 GIF 50 fps 上限，已按 50 fps 输出。"
    delay_cs = max(1, int(round(100.0 / effective)))
    delay_ms = delay_cs * 10
    actual_fps = 1000.0 / delay_ms
    if abs(actual_fps - effective) / effective > 0.02:
        note = (
            f"GIF 帧延迟粒度为 10 ms：{effective:.2f} fps 近似为 {actual_fps:.2f} fps"
            f"（{delay_ms} ms/帧）。"
        )
    return actual_fps, delay_ms, note


def fps_fraction(fps: float) -> Fraction:
    """Best rational approximation of an FPS value for FFmpeg's -framerate."""
    if not math.isfinite(fps) or fps <= 0:
        return Fraction(10, 1)
    return Fraction(float(fps)).limit_denominator(1001)


def human_size(num_bytes: float) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024.0 or unit == "GB":
            if unit == "B":
                return f"{int(size)} B"
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} GB"
