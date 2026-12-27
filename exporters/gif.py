"""GIF exporter: render every ASCII frame and assemble an animated GIF.

Two writers are supported:
* FFmpeg (preferred when available): raw RGB frames are piped into a
  single-pass ``palettegen`` / ``paletteuse`` filter graph.  Frames are never
  all held in memory, so long clips are handled efficiently.
* Pillow (fallback when FFmpeg is missing or forced with the environment
  variable ``ASCII_ANIMATION_GIF_WRITER=pillow``).
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Optional

from PIL import Image

from converter import (
    GIF_STYLE,
    AsciiAnimationError,
    ConversionCancelled,
    ConversionSettings,
    FrameSequence,
    ProgressCallback,
    _no_window_kwargs,
    _short_text,
    find_ffmpeg,
    fps_fraction,
    gif_frame_rate,
    render_ascii_frame,
)
from . import ExportResult, atomic_output, ensure_output_path


def _compact_error(text: str, limit: int = 500) -> str:
    return _short_text(text, limit)


def _gif_writer(source: FrameSequence) -> str:
    """Choose the GIF writer: env override, FFmpeg if present, else Pillow."""
    override = (os.environ.get("ASCII_ANIMATION_GIF_WRITER") or "auto").strip().lower()
    if override == "pillow":
        return "pillow"
    if override == "ffmpeg":
        if find_ffmpeg() is None:
            raise AsciiAnimationError(
                "已指定使用 FFmpeg 合成 GIF，但未找到 FFmpeg。请安装 FFmpeg 或 imageio-ffmpeg，"
                "或移除 ASCII_ANIMATION_GIF_WRITER=ffmpeg。"
            )
        return "ffmpeg"
    if source.kind == "video" and find_ffmpeg() is not None:
        return "ffmpeg"
    return "pillow"


def _export_with_ffmpeg(
    *,
    final_path: Path,
    source: FrameSequence,
    charset: str,
    effective_fps: float,
    progress_cb: Optional[ProgressCallback],
    cancel_event: Optional[threading.Event],
) -> tuple[int, int, int]:
    """Pipe rendered frames into FFmpeg; return (frames, width, height)."""
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise AsciiAnimationError("未找到 FFmpeg，无法合成 GIF。")

    width = source.cols * GIF_STYLE.cell_width
    height = source.rows * GIF_STYLE.cell_height
    rate = fps_fraction(effective_fps)
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-v",
        "error",
        "-nostdin",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-framerate",
        f"{rate.numerator}/{rate.denominator}",
        "-i",
        "-",
        "-filter_complex",
        "split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
        "-loop",
        "0",
        "-an",
        "-f",
        "gif",
        str(final_path),
    ]

    frame_count = 0
    return_code = -1
    errfile = tempfile.TemporaryFile()
    proc: Optional[subprocess.Popen] = None
    try:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=errfile,
            bufsize=max(width * height * 3, 65536),
            **_no_window_kwargs(),
        )
        try:
            for frame in source.iter_frames(progress=None, cancel_event=cancel_event):
                if cancel_event is not None and cancel_event.is_set():
                    raise ConversionCancelled("转换已取消。")
                image = render_ascii_frame(frame, charset, style=GIF_STYLE)
                try:
                    proc.stdin.write(image.tobytes())
                except (BrokenPipeError, OSError):
                    # FFmpeg exited early; report its stderr below.
                    break
                frame_count += 1
                if progress_cb is not None:
                    progress_cb(frame_count, source.total_frames, f"正在合成 GIF 第 {frame_count} 帧")
        except BaseException:
            if proc.poll() is None:
                try:
                    proc.kill()
                except OSError:
                    pass
            raise
        finally:
            if proc.stdin is not None:
                try:
                    proc.stdin.close()
                except OSError:
                    pass
            if proc.poll() is None:
                try:
                    return_code = proc.wait(timeout=120)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    return_code = proc.wait()
            else:
                return_code = proc.returncode

        if cancel_event is not None and cancel_event.is_set():
            raise ConversionCancelled("转换已取消。")

        errfile.seek(0)
        stderr_text = errfile.read().decode("utf-8", "replace").strip()
        if frame_count == 0:
            raise AsciiAnimationError(
                f"GIF 导出失败：没有生成任何帧。{_compact_error(stderr_text)}".strip()
            )
        if return_code != 0:
            detail = _compact_error(stderr_text) or f"FFmpeg 退出码 {return_code}"
            raise AsciiAnimationError(f"FFmpeg 合成 GIF 失败：{detail}")
        if not final_path.is_file() or final_path.stat().st_size == 0:
            raise AsciiAnimationError("FFmpeg 合成 GIF 失败：未生成有效的输出文件。")
    finally:
        if proc is not None and proc.poll() is None:
            try:
                proc.kill()
                proc.wait(timeout=10)
            except Exception:
                pass
        try:
            errfile.close()
        except OSError:
            pass
    return frame_count, width, height


def _export_with_pillow(
    *,
    final_path: Path,
    source: FrameSequence,
    charset: str,
    delay_ms: int,
    progress_cb: Optional[ProgressCallback],
    cancel_event: Optional[threading.Event],
) -> tuple[int, int, int]:
    """Render frames with Pillow and save an animated GIF (fallback path)."""
    paletted: list = []
    width = source.cols * GIF_STYLE.cell_width
    height = source.rows * GIF_STYLE.cell_height
    for frame in source.iter_frames(progress=None, cancel_event=cancel_event):
        if cancel_event is not None and cancel_event.is_set():
            raise ConversionCancelled("转换已取消。")
        image = render_ascii_frame(frame, charset, style=GIF_STYLE)
        # Quantise immediately and drop the RGB frame to keep memory bounded.
        paletted.append(
            image.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        )
        count = len(paletted)
        if progress_cb is not None:
            progress_cb(count, source.total_frames, f"正在渲染 GIF 第 {count} 帧")
    if cancel_event is not None and cancel_event.is_set():
        raise ConversionCancelled("转换已取消。")
    if not paletted:
        raise AsciiAnimationError("GIF 导出失败：没有生成任何帧。")

    save_kwargs = dict(
        format="GIF",
        save_all=True,
        duration=int(delay_ms),
        loop=0,
        optimize=False,
        disposal=2,
    )
    with atomic_output(final_path) as temp_path:
        if len(paletted) == 1:
            paletted[0].save(temp_path, **save_kwargs)
        else:
            paletted[0].save(temp_path, append_images=paletted[1:], **save_kwargs)
    return len(paletted), width, height


def export(
    output_path,
    source: FrameSequence,
    settings: ConversionSettings,
    progress_cb: Optional[ProgressCallback] = None,
    cancel_event: Optional[threading.Event] = None,
) -> ExportResult:
    """Export the source as an animated (or single-frame) GIF."""
    s = settings.validated()
    final_path = ensure_output_path(output_path, ".gif")
    if cancel_event is not None and cancel_event.is_set():
        raise ConversionCancelled("转换已取消。")

    notes = list(source.notes)
    is_video = source.kind == "video" and source.fps > 0
    if is_video:
        effective_fps, delay_ms, timing_note = gif_frame_rate(source.fps)
        if timing_note:
            notes.append(timing_note)
    else:
        effective_fps, delay_ms = 10.0, 100

    writer = _gif_writer(source)
    if writer == "ffmpeg":
        with atomic_output(final_path) as temp_path:
            frame_count, width, height = _export_with_ffmpeg(
                final_path=temp_path,
                source=source,
                charset=s.charset,
                effective_fps=effective_fps,
                progress_cb=progress_cb,
                cancel_event=cancel_event,
            )
    else:
        if not is_video:
            notes.append("静态图导出为单帧 GIF。")
        elif find_ffmpeg() is None:
            notes.append("未找到 FFmpeg，已使用 Pillow 合成 GIF。")
        frame_count, width, height = _export_with_pillow(
            final_path=final_path,
            source=source,
            charset=s.charset,
            delay_ms=delay_ms,
            progress_cb=progress_cb,
            cancel_event=cancel_event,
        )

    size = final_path.stat().st_size
    if is_video:
        message = (
            f"已导出 GIF（{width}×{height} 像素，{frame_count} 帧，"
            f"约 {effective_fps:.2f} fps，{delay_ms} ms/帧）。"
        )
    else:
        message = f"已导出 GIF（{width}×{height} 像素，单帧）。"
    return ExportResult(
        path=str(final_path),
        format="GIF",
        frames=frame_count,
        bytes_written=size,
        message=message,
        notes=notes,
    )
