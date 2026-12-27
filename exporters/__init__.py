"""Exporters package for ascii-animation-tools.

Public API
----------
``EXPORT_FORMATS`` / ``FORMAT_EXTENSIONS``
    Registry used by the UI.
``export_media(format_name, output_path, source, settings, ...)``
    Dispatch to the matching exporter module.  Every exporter shares the
    signature ``export(output_path, source, settings, progress_cb, cancel_event)
    -> ExportResult`` and reports progress as ``(current, total, stage)``.
"""

from __future__ import annotations

import importlib
import os
import tempfile
import threading
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, Optional

from converter import (
    AsciiAnimationError,
    ConversionSettings,
    FrameSequence,
    ProgressCallback,
)


EXPORT_FORMATS = ["PNG", "JPEG", "GIF", "HTML", "Shell", "MP4", "Python Script"]
FORMAT_EXTENSIONS = {
    "PNG": ".png",
    "JPEG": ".jpg",
    "GIF": ".gif",
    "HTML": ".html",
    "Shell": ".sh",
    "MP4": ".mp4",
    "Python Script": ".py",
}
_MODULE_NAMES = {
    "PNG": "png",
    "JPEG": "jpeg",
    "GIF": "gif",
    "HTML": "html",
    "Shell": "shell",
    "MP4": "mp4",
    "Python Script": "python_script",
}
_KNOWN_OUTPUT_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".html", ".htm", ".sh", ".mp4", ".py"}


@dataclass
class ExportResult:
    path: str
    format: str
    frames: int
    bytes_written: int
    message: str
    notes: list[str] = field(default_factory=list)


def ensure_output_path(output_path: os.PathLike[str] | str, extension: str) -> Path:
    """Normalise an output path so it carries the exporter's extension."""
    text = str(output_path).strip().strip('"')
    if not text:
        raise AsciiAnimationError("导出路径不能为空。")
    path = Path(text).expanduser()
    if path.exists() and path.is_dir():
        raise AsciiAnimationError("导出路径是一个文件夹，请指定完整的文件名。")
    suffix = path.suffix.lower()
    if suffix == extension:
        return path
    if suffix in ("", *_KNOWN_OUTPUT_SUFFIXES):
        return path.with_suffix(extension)
    return path.with_name(path.name + extension)


@contextmanager
def atomic_output(final_path: Path) -> Iterator[Path]:
    """Yield a temp file next to ``final_path`` and atomically replace on success.

    If the exporter raises (including cancellation), the temp file is removed
    so a failed run never leaves a half-written deliverable behind.
    """
    final_path = Path(final_path)
    try:
        final_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise AsciiAnimationError(f"无法创建导出目录：{exc}") from exc
    if final_path.exists() and final_path.is_dir():
        raise AsciiAnimationError("导出路径是一个文件夹，请指定完整的文件名。")
    try:
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{final_path.stem}.",
            suffix=final_path.suffix or ".tmp",
            dir=str(final_path.parent),
        )
        os.close(fd)
    except OSError as exc:
        raise AsciiAnimationError(f"无法在目标目录创建临时文件：{exc}") from exc
    temp_path = Path(temp_name)
    try:
        yield temp_path
        os.replace(temp_path, final_path)
    except OSError as exc:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise AsciiAnimationError(f"无法写入输出文件：{exc}") from exc
    except BaseException:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def get_exporter(format_name: str):
    """Import and return the exporter module for ``format_name``."""
    module_name = _MODULE_NAMES.get(format_name)
    if module_name is None:
        raise AsciiAnimationError(f"不支持的输出格式：{format_name}")
    return importlib.import_module(f".{module_name}", __name__)


def export_media(
    format_name: str,
    output_path: os.PathLike[str] | str,
    source: FrameSequence,
    settings: ConversionSettings,
    progress_cb: Optional[ProgressCallback] = None,
    cancel_event: Optional[threading.Event] = None,
) -> ExportResult:
    """Export ``source`` in ``format_name`` to ``output_path``."""
    exporter = get_exporter(format_name)
    return exporter.export(
        output_path=output_path,
        source=source,
        settings=settings,
        progress_cb=progress_cb,
        cancel_event=cancel_event,
    )


__all__ = [
    "EXPORT_FORMATS",
    "FORMAT_EXTENSIONS",
    "ExportResult",
    "AsciiAnimationError",
    "ensure_output_path",
    "atomic_output",
    "get_exporter",
    "export_media",
]
