"""Standalone HTML exporter.

Writes a single self-contained ``.html`` file: no external CSS, JS, fonts or
images.  Frames are streamed to disk as compact run-length encoded colour data
and rendered in the browser with monospace CSS plus
``<span style="color:rgb(r,g,b)">`` elements on a pure black page background (no
per-cell background colours; background cells are plain spaces).
"""

from __future__ import annotations

import html as html_lib
import json
import threading
from pathlib import Path
from typing import Optional

from converter import (
    AsciiAnimationError,
    ConversionCancelled,
    ConversionSettings,
    FrameSequence,
    ProgressCallback,
    frame_color_runs,
)
from . import ExportResult, atomic_output, ensure_output_path


_HTML_HEAD = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="ascii-animation-tools">
<title>__TITLE__</title>
<style>
  :root {
    color-scheme: dark;
    --bg: #000000;
    --panel: rgba(10, 16, 24, 0.88);
    --border: #1c2b3d;
    --text: #e6edf5;
    --muted: #8fa1b6;
    --accent: #39d0c3;
  }
  * { box-sizing: border-box; }
  html, body {
    height: 100%;
    margin: 0;
    overflow: hidden;
    background: #000000;
    color: var(--text);
    font-family: "Segoe UI", "Microsoft YaHei UI", "PingFang SC", system-ui, sans-serif;
  }
  .stage { height: 100%; display: flex; flex-direction: column; }
  .viewport {
    flex: 1;
    min-height: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px 22px 12px;
    overflow: hidden;
  }
  #screen {
    font-family: "Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Menlo", "Courier New", monospace;
    font-weight: 700;
    line-height: 1;
    white-space: pre;
    user-select: none;
    text-shadow: 0 0 10px rgba(57, 208, 195, 0.08);
  }
  .row { height: 1em; line-height: 1em; white-space: pre; }
  .toolbar {
    display: flex;
    align-items: center;
    gap: 9px;
    flex-wrap: wrap;
    padding: 10px 16px;
    background: var(--panel);
    border-top: 1px solid var(--border);
    backdrop-filter: blur(8px);
    font-size: 13px;
  }
  .toolbar button {
    appearance: none;
    border: 1px solid var(--border);
    background: #132030;
    color: var(--text);
    font: inherit;
    font-weight: 600;
    padding: 7px 12px;
    border-radius: 8px;
    cursor: pointer;
    transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease;
  }
  .toolbar button:hover:not(:disabled) { background: #1d3147; border-color: #35506c; color: #ffffff; }
  .toolbar button:disabled { opacity: 0.42; cursor: default; }
  #playBtn { background: var(--accent); color: #05211f; border-color: var(--accent); min-width: 68px; }
  #playBtn:hover:not(:disabled) { background: #5be3d7; border-color: #5be3d7; color: #05211f; }
  #seek { flex: 1; min-width: 120px; height: 4px; accent-color: var(--accent); cursor: pointer; }
  #seek:disabled { cursor: default; opacity: 0.45; }
  #counter { min-width: 76px; text-align: center; font-weight: 700; color: var(--accent); font-variant-numeric: tabular-nums; }
  .meta, .hint { color: var(--muted); white-space: nowrap; }
  .hint { margin-left: auto; }
  noscript { display: block; padding: 24px; color: #ffb4b4; text-align: center; }
  @media (max-width: 760px) {
    .hint { display: none; }
  }
  @media (max-width: 560px) {
    .meta { display: none; }
  }
</style>
</head>
<body>
<main class="stage">
  <div class="viewport" id="viewport">
    <div id="screen" aria-label="ASCII animation"></div>
  </div>
  <noscript>此 ASCII 动画需要启用 JavaScript 才能播放。</noscript>
  <div class="toolbar" role="group" aria-label="播放控制">
    <button id="playBtn" type="button" aria-pressed="true">暂停</button>
    <button id="prevBtn" type="button" aria-label="上一帧" title="上一帧（←）">◀</button>
    <button id="nextBtn" type="button" aria-label="下一帧" title="下一帧（→）">▶</button>
    <input id="seek" type="range" min="0" max="0" value="0" step="1" aria-label="帧进度">
    <span id="counter">1 / 1</span>
    <span class="meta" id="meta"></span>
    <span class="hint">空格 播放/暂停 · ←/→ 逐帧</span>
  </div>
</main>
<script>
(() => {
  "use strict";
  const META = __META_JSON__;
  const FRAMES = [
"""

_HTML_TAIL = r"""
  ];
  const TOTAL = FRAMES.length;
  const viewport = document.getElementById("viewport");
  const screenEl = document.getElementById("screen");
  const playBtn = document.getElementById("playBtn");
  const prevBtn = document.getElementById("prevBtn");
  const nextBtn = document.getElementById("nextBtn");
  const seek = document.getElementById("seek");
  const counterEl = document.getElementById("counter");
  const metaEl = document.getElementById("meta");

  const htmlCache = new Map();
  const CACHE_LIMIT = 160;
  const HTML_ESCAPE = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

  let current = 0;
  let playing = TOTAL > 1 && META.fps > 0;
  let elapsed = 0;
  let lastTime = 0;
  let charRatio = 0.6;

  function escapeHtml(text) {
    return text.replace(/[&<>"']/g, (ch) => HTML_ESCAPE[ch]);
  }

  function frameHtml(index) {
    const cached = htmlCache.get(index);
    if (cached !== undefined) return cached;
    const rows = FRAMES[index];
    const parts = new Array(rows.length);
    for (let r = 0; r < rows.length; r++) {
      const runs = rows[r];
      let row = '<div class="row">';
      for (let k = 0; k < runs.length; k++) {
        const run = runs[k];
        const code = run[0];
        const red = (code >> 16) & 255;
        const green = (code >> 8) & 255;
        const blue = code & 255;
        row += `<span style="color:rgb(${red},${green},${blue})">` + escapeHtml(run[1]) + "</span>";
      }
      parts[r] = row + "</div>";
    }
    const html = parts.join("");
    if (htmlCache.size >= CACHE_LIMIT) {
      htmlCache.delete(htmlCache.keys().next().value);
    }
    htmlCache.set(index, html);
    return html;
  }

  function render(index) {
    current = ((index % TOTAL) + TOTAL) % TOTAL;
    screenEl.innerHTML = frameHtml(current);
    seek.value = String(current);
    counterEl.textContent = (current + 1) + " / " + TOTAL;
  }

  function measureCharRatio() {
    const probe = document.createElement("span");
    probe.style.cssText =
      "position:absolute;left:-9999px;top:-9999px;visibility:hidden;white-space:pre;" +
      "font-family:inherit;font-size:100px;line-height:1;";
    probe.textContent = "M".repeat(50);
    screenEl.appendChild(probe);
    const width = probe.getBoundingClientRect().width;
    probe.remove();
    return width > 0 ? width / 50 / 100 : 0.6;
  }

  function fit() {
    const availW = Math.max(40, viewport.clientWidth - 44);
    const availH = Math.max(40, viewport.clientHeight - 34);
    const byWidth = availW / (META.cols * charRatio);
    const byHeight = availH / META.rows;
    const size = Math.max(2.5, Math.min(34, Math.floor(Math.min(byWidth, byHeight) * 10) / 10));
    screenEl.style.fontSize = size + "px";
  }

  function setPlaying(value) {
    const animated = TOTAL > 1 && META.fps > 0;
    playing = animated ? Boolean(value) : false;
    playBtn.textContent = animated ? (playing ? "暂停" : "播放") : "单帧";
    playBtn.setAttribute("aria-pressed", playing ? "true" : "false");
    elapsed = 0;
    lastTime = 0;
  }

  function togglePlay() {
    if (TOTAL > 1 && META.fps > 0) setPlaying(!playing);
  }

  function manualStep(delta) {
    render(current + delta);
    elapsed = 0;
    lastTime = 0;
  }

  function tick(now) {
    if (playing) {
      if (!lastTime) lastTime = now;
      const delta = Math.min(now - lastTime, 250);
      lastTime = now;
      elapsed += delta;
      const frameMs = 1000 / META.fps;
      let steps = 0;
      while (elapsed >= frameMs && steps < 30) {
        elapsed -= frameMs;
        steps += 1;
      }
      if (steps > 0) render(current + steps);
    } else {
      lastTime = 0;
    }
    window.requestAnimationFrame(tick);
  }

  playBtn.addEventListener("click", () => { togglePlay(); playBtn.blur(); });
  prevBtn.addEventListener("click", () => { manualStep(-1); prevBtn.blur(); });
  nextBtn.addEventListener("click", () => { manualStep(1); nextBtn.blur(); });
  seek.addEventListener("input", () => {
    render(parseInt(seek.value, 10) || 0);
    elapsed = 0;
    lastTime = 0;
  });
  window.addEventListener("resize", fit);
  document.addEventListener("keydown", (event) => {
    if (event.code === "Space") {
      event.preventDefault();
      togglePlay();
    } else if (event.code === "ArrowLeft") {
      event.preventDefault();
      manualStep(-1);
    } else if (event.code === "ArrowRight") {
      event.preventDefault();
      manualStep(1);
    }
  });

  // Initialise -----------------------------------------------------------
  charRatio = measureCharRatio() || 0.6;
  const animated = TOTAL > 1 && META.fps > 0;
  seek.max = String(Math.max(0, TOTAL - 1));
  if (!animated) {
    playBtn.disabled = true;
    prevBtn.disabled = true;
    nextBtn.disabled = true;
    seek.disabled = true;
  }
  if (META.fps > 0) {
    metaEl.textContent = META.cols + "×" + META.rows + " 字符 · " + META.fps.toFixed(2) + " fps · " + TOTAL + " 帧";
  } else {
    metaEl.textContent = META.cols + "×" + META.rows + " 字符 · 静态单帧";
  }
  setPlaying(playing);
  fit();
  render(0);
  window.requestAnimationFrame(tick);
})();
</script>
</body>
</html>
"""


def _json_for_script(value) -> str:
    """JSON that is safe to embed inside a <script> element."""
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return (
        text.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def export(
    output_path,
    source: FrameSequence,
    settings: ConversionSettings,
    progress_cb: Optional[ProgressCallback] = None,
    cancel_event: Optional[threading.Event] = None,
) -> ExportResult:
    """Stream the ASCII animation into a single self-contained HTML file."""
    s = settings.validated()
    final_path = ensure_output_path(output_path, ".html")
    if cancel_event is not None and cancel_event.is_set():
        raise ConversionCancelled("转换已取消。")

    fps = float(source.fps) if source.kind == "video" and source.fps > 0 else 0.0
    source_name = Path(source.info.path).name
    title = html_lib.escape(f"ASCII Animation · {source_name}", quote=True)
    meta_json = _json_for_script(
        {
            "fps": round(fps, 6),
            "cols": source.cols,
            "rows": source.rows,
            "source": source_name,
        }
    )
    head = _HTML_HEAD.replace("__TITLE__", title).replace("__META_JSON__", meta_json)

    notes = list(source.notes)
    frame_count = 0
    with atomic_output(final_path) as temp_path:
        with open(temp_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(head)
            for frame in source.iter_frames(progress=None, cancel_event=cancel_event):
                if cancel_event is not None and cancel_event.is_set():
                    raise ConversionCancelled("转换已取消。")
                runs_by_row = frame_color_runs(frame, levels=32)
                payload = [
                    [[(red << 16) | (green << 8) | blue, text] for red, green, blue, text in runs]
                    for runs in runs_by_row
                ]
                if frame_count:
                    handle.write(",\n")
                handle.write(_json_for_script(payload))
                frame_count += 1
                if progress_cb is not None:
                    progress_cb(frame_count, source.total_frames, f"正在编码 HTML 第 {frame_count} 帧")
            handle.write(_HTML_TAIL)

    if frame_count == 0:
        raise AsciiAnimationError("HTML 导出失败：没有生成任何帧。")
    if source.kind == "image":
        notes.append("静态图导出为单帧 HTML 页面。")

    size = final_path.stat().st_size
    message = (
        f"已导出独立 HTML（{source.cols}×{source.rows} 字符，{frame_count} 帧，"
        f"可直接用浏览器打开）。"
    )
    return ExportResult(
        path=str(final_path),
        format="HTML",
        frames=frame_count,
        bytes_written=size,
        message=message,
        notes=notes,
    )
