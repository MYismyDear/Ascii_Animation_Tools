"""JPEG exporter: same HD rendering as PNG with adjustable quality."""

from __future__ import annotations

import threading
from typing import Optional

from converter import (
    ConversionCancelled,
    ConversionSettings,
    FrameSequence,
    HD_STYLE,
    ProgressCallback,
    render_ascii_frame,
)
from . import ExportResult, atomic_output, ensure_output_path


def export(
    output_path,
    source: FrameSequence,
    settings: ConversionSettings,
    progress_cb: Optional[ProgressCallback] = None,
    cancel_event: Optional[threading.Event] = None,
) -> ExportResult:
    """Render the current (first) ASCII frame to JPEG.

    ``settings.jpeg_quality`` (1–100) controls the lossy compression quality;
    chroma subsampling is disabled (4:4:4) so coloured glyph edges stay sharp.
    """
    s = settings.validated()
    final_path = ensure_output_path(output_path, ".jpg")
    if cancel_event is not None and cancel_event.is_set():
        raise ConversionCancelled("转换已取消。")

    frame = source.first_frame(progress=progress_cb, cancel_event=cancel_event)
    if cancel_event is not None and cancel_event.is_set():
        raise ConversionCancelled("转换已取消。")

    image = render_ascii_frame(frame, s.charset, style=HD_STYLE)
    with atomic_output(final_path) as temp_path:
        image.save(
            temp_path,
            format="JPEG",
            quality=int(s.jpeg_quality),
            subsampling=0,
            optimize=True,
            progressive=True,
        )

    if progress_cb is not None:
        progress_cb(1, 1, "JPEG 导出完成")
    size = final_path.stat().st_size
    return ExportResult(
        path=str(final_path),
        format="JPEG",
        frames=1,
        bytes_written=size,
        message=(
            f"已导出 JPEG（{image.width}×{image.height} 像素，质量 {int(s.jpeg_quality)}）。"
        ),
        notes=list(source.notes),
    )
