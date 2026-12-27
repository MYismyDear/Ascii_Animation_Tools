"""MP4 exporter: H.264 video (libx264 / yuv420p) with the original audio.

The export runs in two steps, which keeps each stage independently debuggable:

1. **Render + encode (silent video).**  Every ASCII frame is rendered to an RGB
   bitmap and piped as raw video into FFmpeg, which encodes a silent MP4 at
   the source frame rate with ``libx264`` (``-crf`` from the settings) and
   ``-pix_fmt yuv420p`` for broad player compatibility.
2. **Audio mux (only when the source has audio and "keep audio" is on).**
   The original file's audio track is muxed onto the silent video without
   re-encoding the video::

       ffmpeg -i silent.mp4 [-ss offset] -i source.mp4 -map 0:v:0 -map 1:a:0 \
              -c:v copy -c:a aac -b:a 192k -af apad -shortest out.mp4

   ``apad`` + ``-shortest`` makes the audio track match the rendered video
   length exactly: longer audio is trimmed, shorter audio is padded with
   silence, so the audio/video duration difference stays well under 0.1 s
   (also when the video was truncated by the frame limit).  When the clip was
   trimmed in the timeline, ``-ss offset`` starts the source audio at the
   first kept frame so sound and picture stay in sync.

Variable-frame-rate inputs are decoded frame by frame and re-timed to the
probed average frame rate (constant frame rate), matching the conversion
pipeline's existing VFR normalisation.  Static images become a single-frame
silent MP4 at 25 fps.  FFmpeg is mandatory: if it is missing the exporter
raises a clear :class:`AsciiAnimationError` instead of failing silently.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Optional

from converter import (
    HD_STYLE,
    MP4_AUDIO_BITRATE,
    MP4_AUDIO_CODEC,
    MP4_AV_TOLERANCE,
    MP4_PIX_FMT,
    MP4_PRESET,
    MP4_VIDEO_CODEC,
    AsciiAnimationError,
    ConversionCancelled,
    ConversionSettings,
    FrameSequence,
    ProgressCallback,
    _no_window_kwargs,
    _short_text,
    find_ffmpeg,
    fps_fraction,
    has_audio_stream,
    probe_streams,
    render_ascii_frame,
)
from . import ExportResult, atomic_output, ensure_output_path


#: Frame rate used when the input is a static image (no source frame rate).
MP4_DEFAULT_FPS = 25.0
#: Progress stage labels.  The UI recognises the "mux" stage to split the bar.
STAGE_RENDER = "正在渲染帧"
STAGE_MUX = "正在合成音频（mux）"

_POLL_INTERVAL = 0.1


def _require_ffmpeg() -> str:
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise AsciiAnimationError(
            "未找到 FFmpeg，无法导出 MP4。请安装 FFmpeg 并加入 PATH，"
            "或执行 pip install imageio-ffmpeg 后重试。"
        )
    return ffmpeg


def _ffmpeg_detail(stderr_text: str, return_code: int) -> str:
    detail = _short_text(stderr_text) if stderr_text else ""
    return detail or f"FFmpeg 退出码 {return_code}"


def _wait_process(
    proc: subprocess.Popen,
    cancel_event: Optional[threading.Event],
    timeout: float = 1800.0,
) -> int:
    """Wait for ``proc`` while honouring cancellation; kill it when cancelled."""
    waited = 0.0
    while True:
        try:
            return proc.wait(timeout=_POLL_INTERVAL)
        except subprocess.TimeoutExpired:
            waited += _POLL_INTERVAL
            if cancel_event is not None and cancel_event.is_set():
                try:
                    proc.kill()
                    proc.wait(timeout=10)
                except Exception:
                    pass
                raise ConversionCancelled("转换已取消。")
            if waited >= timeout:
                try:
                    proc.kill()
                    proc.wait(timeout=10)
                except Exception:
                    pass
                raise AsciiAnimationError("FFmpeg 处理超时，已终止。")
        except BaseException:
            if proc.poll() is None:
                try:
                    proc.kill()
                    proc.wait(timeout=10)
                except Exception:
                    pass
            raise


def _run_ffmpeg(cmd: list[str], cancel_event: Optional[threading.Event]) -> tuple[int, str]:
    """Run a short FFmpeg command (no stdin), returning (returncode, stderr)."""
    errfile = tempfile.TemporaryFile()
    proc: Optional[subprocess.Popen] = None
    try:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=errfile,
            **_no_window_kwargs(),
        )
        return_code = _wait_process(proc, cancel_event)
        errfile.seek(0)
        stderr_text = errfile.read().decode("utf-8", "replace").strip()
        return return_code, stderr_text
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


def _encode_silent_video(
    *,
    ffmpeg: str,
    target: Path,
    source: FrameSequence,
    charset: str,
    fps: float,
    crf: int,
    total_frames: int,
    progress_cb: Optional[ProgressCallback],
    cancel_event: Optional[threading.Event],
) -> tuple[int, int, int]:
    """Step 1: pipe rendered ASCII frames into FFmpeg -> silent H.264 MP4.

    Returns ``(frame_count, width, height)``.
    """
    # HD_STYLE cells are 16x32 px, so both dimensions are always even, as
    # required by yuv420p / libx264.
    width = source.cols * HD_STYLE.cell_width
    height = source.rows * HD_STYLE.cell_height
    rate = fps_fraction(fps)
    rate_text = f"{rate.numerator}/{rate.denominator}"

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
        rate_text,
        "-i",
        "-",
        "-an",
        "-sn",
        "-dn",
        "-c:v",
        MP4_VIDEO_CODEC,
        "-preset",
        MP4_PRESET,
        "-crf",
        str(crf),
        "-pix_fmt",
        MP4_PIX_FMT,
        "-r",
        rate_text,
        "-movflags",
        "+faststart",
        "-f",
        "mp4",
        str(target),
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
                image = render_ascii_frame(frame, charset, style=HD_STYLE)
                try:
                    proc.stdin.write(image.tobytes())
                except (BrokenPipeError, OSError):
                    # FFmpeg exited early; its stderr is reported below.
                    break
                frame_count += 1
                if progress_cb is not None:
                    progress_cb(frame_count, total_frames, STAGE_RENDER)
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
                return_code = _wait_process(proc, cancel_event)
            else:
                return_code = proc.returncode

        if cancel_event is not None and cancel_event.is_set():
            raise ConversionCancelled("转换已取消。")

        errfile.seek(0)
        stderr_text = errfile.read().decode("utf-8", "replace").strip()
        if frame_count == 0:
            raise AsciiAnimationError(
                f"MP4 导出失败：没有渲染出任何帧。{_ffmpeg_detail(stderr_text, return_code)}"
            )
        if return_code != 0:
            raise AsciiAnimationError(f"FFmpeg 编码 MP4 失败：{_ffmpeg_detail(stderr_text, return_code)}")
        if not target.is_file() or target.stat().st_size == 0:
            raise AsciiAnimationError("FFmpeg 编码 MP4 失败：未生成有效的视频文件。")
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


def _mux_audio(
    *,
    ffmpeg: str,
    video_path: Path,
    audio_source: str,
    target: Path,
    audio_start: float = 0.0,
    cancel_event: Optional[threading.Event],
) -> None:
    """Step 2: copy the rendered video stream and mux the source audio (AAC).

    ``audio_start`` is the offset (seconds) into the source audio that lines
    up with the first rendered frame; it is non-zero when the clip was
    trimmed, so the kept audio stays in sync with the kept frames.
    """
    seek_args = ["-ss", f"{audio_start:.6f}"] if audio_start > 0 else []
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-v",
        "error",
        "-nostdin",
        "-i",
        str(video_path),
        *seek_args,
        "-i",
        str(audio_source),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        MP4_AUDIO_CODEC,
        "-b:a",
        MP4_AUDIO_BITRATE,
        "-af",
        "apad",
        "-shortest",
        "-movflags",
        "+faststart",
        "-f",
        "mp4",
        str(target),
    ]
    return_code, stderr_text = _run_ffmpeg(cmd, cancel_event)
    if cancel_event is not None and cancel_event.is_set():
        raise ConversionCancelled("转换已取消。")
    if return_code != 0:
        raise AsciiAnimationError(f"音频 mux 失败：{_ffmpeg_detail(stderr_text, return_code)}")
    if not target.is_file() or target.stat().st_size == 0:
        raise AsciiAnimationError("音频 mux 失败：未生成有效的输出文件。")


def export(
    output_path,
    source: FrameSequence,
    settings: ConversionSettings,
    progress_cb: Optional[ProgressCallback] = None,
    cancel_event: Optional[threading.Event] = None,
) -> ExportResult:
    """Export the source as an H.264 MP4, keeping the original audio if any."""
    s = settings.validated()
    final_path = ensure_output_path(output_path, ".mp4")
    if cancel_event is not None and cancel_event.is_set():
        raise ConversionCancelled("转换已取消。")

    ffmpeg = _require_ffmpeg()
    notes = list(source.notes)

    is_video = source.kind == "video" and source.fps > 0
    if is_video:
        fps = float(source.fps)
    else:
        fps = MP4_DEFAULT_FPS
        notes.append("静态图导出为单帧静音 MP4。")

    # ---- Audio decision ---------------------------------------------------
    has_audio: Optional[bool] = None
    if is_video:
        has_audio = source.info.has_audio
        if has_audio is None:
            # The OpenCV / imageio decoders do not inspect audio streams, so
            # ask FFmpeg (which is available here) before deciding.
            has_audio = has_audio_stream(source.info.path, ffmpeg)
            if has_audio is True:
                notes.append("已通过 FFmpeg 检测到音轨。")
            elif has_audio is False:
                notes.append("已通过 FFmpeg 确认输入没有音轨，输出为无声 MP4。")
            else:
                notes.append("无法确认输入是否含音轨，输出为无声 MP4。")
        if has_audio is True and not s.keep_audio:
            notes.append("已按设置关闭“保留原声”，输出为无声 MP4。")
        elif has_audio is False and not any("没有音轨" in note for note in notes):
            notes.append("输入没有音轨，输出为无声 MP4。")
    keep_audio = bool(is_video and s.keep_audio and has_audio is True)

    total_frames = max(1, int(source.total_frames or 0))

    def report(current: int, stage: str) -> None:
        if progress_cb is not None:
            progress_cb(current, total_frames, stage)

    frame_count = 0
    width = source.cols * HD_STYLE.cell_width
    height = source.rows * HD_STYLE.cell_height

    with atomic_output(final_path) as temp_path:
        silent_path = temp_path
        temp_silent: Optional[Path] = None
        if keep_audio:
            # Step 1 writes a sibling temp file so step 2 can mux it; both are
            # cleaned up on failure/cancellation.
            try:
                final_path.parent.mkdir(parents=True, exist_ok=True)
                fd, silent_name = tempfile.mkstemp(
                    prefix=f".{final_path.stem}.silent.",
                    suffix=".mp4",
                    dir=str(final_path.parent),
                )
                os.close(fd)
            except OSError as exc:
                raise AsciiAnimationError(f"无法在目标目录创建临时文件：{exc}") from exc
            temp_silent = Path(silent_name)
            silent_path = temp_silent
        try:
            frame_count, width, height = _encode_silent_video(
                ffmpeg=ffmpeg,
                target=silent_path,
                source=source,
                charset=s.charset,
                fps=fps,
                crf=s.crf,
                total_frames=total_frames,
                progress_cb=progress_cb,
                cancel_event=cancel_event,
            )
            if keep_audio:
                report(frame_count, STAGE_MUX)
                _mux_audio(
                    ffmpeg=ffmpeg,
                    video_path=silent_path,
                    audio_source=source.info.path,
                    target=temp_path,
                    audio_start=(source.start_frame / fps) if is_video and fps > 0 else 0.0,
                    cancel_event=cancel_event,
                )
                # Verify that the muxed file really carries the audio track and
                # that video/audio durations agree within tolerance.
                try:
                    streams = probe_streams(temp_path, ffmpeg)
                except Exception:
                    streams = None
                if streams is not None:
                    if not streams.has_audio:
                        raise AsciiAnimationError("音频 mux 失败：输出文件不包含音频流。")
                    if streams.video_duration > 0 and streams.audio_duration > 0:
                        deviation = abs(streams.video_duration - streams.audio_duration)
                        if deviation > MP4_AV_TOLERANCE:
                            notes.append(
                                f"音画时长偏差约 {deviation:.2f} 秒（视频 {streams.video_duration:.2f} s / "
                                f"音频 {streams.audio_duration:.2f} s），超过 {MP4_AV_TOLERANCE:.1f} 秒容差。"
                            )
        finally:
            if temp_silent is not None:
                try:
                    temp_silent.unlink(missing_ok=True)
                except OSError:
                    pass

    size = final_path.stat().st_size
    audio_text = "含原声（AAC）" if keep_audio else "无声"
    if is_video:
        duration = frame_count / fps if fps > 0 else 0.0
        message = (
            f"已导出 MP4（{width}×{height} 像素，{frame_count} 帧，{fps:.3f} fps，"
            f"约 {duration:.2f} 秒，CRF {s.crf}，{audio_text}）。"
        )
    else:
        message = f"已导出 MP4（{width}×{height} 像素，单帧，CRF {s.crf}，{audio_text}）。"
    return ExportResult(
        path=str(final_path),
        format="MP4",
        frames=frame_count,
        bytes_written=size,
        message=message,
        notes=notes,
    )
