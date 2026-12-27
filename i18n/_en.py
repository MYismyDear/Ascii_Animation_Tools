"""English catalog (default language).  Keys are the Chinese source strings."""

MESSAGES = {
    # ---- header / general -------------------------------------------------
    "语言": "Language",
    "退出": "Exit",
    "图片 / 视频 → 字符动画  ·  高清位图 · GIF · MP4 · HTML · Shell · Python": (
        "Image / video → ASCII animation  ·  HD bitmap · GIF · MP4 · HTML · Shell · Python"
    ),
    "{w}×{h} 屏幕": "{w}×{h} screen",
    # ---- initial state ----------------------------------------------------
    "尚未选择文件。支持 PNG / JPG / JPEG / WEBP / BMP / GIF 与 MP4 / MKV / AVI / MOV / WebM。": (
        "No file selected yet. Supports PNG / JPG / JPEG / WEBP / BMP / GIF and MP4 / MKV / AVI / MOV / WebM."
    ),
    "{n} 列": "{n} cols",
    "未加载": "Not loaded",
    "就绪 · 请选择图片或视频文件": "Ready · choose an image or video file",
    "帧 {index} / {total}": "Frame {index} / {total}",
    "预计文件大小：加载输入文件后可用": "Estimated file size: available after loading a file",
    "加载输入文件后检测四周是否有大范围同色背景": (
        "Load an input file to detect a uniform background around the edges"
    ),
    "等待转换": "Waiting to convert",
    # ---- cards / labels ---------------------------------------------------
    "输入文件": "Input file",
    "选择文件": "Choose file",
    "字符集": "Character set",
    "字符由密到疏排列，默认 @%#*+=-:.；越亮的像素匹配墨迹越密的字符（按字形实测覆盖率）。": (
        "Ordered from dense to sparse, default @%#*+=-:. Brighter pixels get denser glyphs, chosen by measured ink coverage."
    ),
    "画面调节": "Adjustments",
    "亮度": "Brightness",
    "对比度": "Contrast",
    "宽度（字符列数）": "Width (columns)",
    "色彩": "Color",
    "彩色": "Color",
    "黑白": "Mono",
    "字形取原图颜色": "Source colors",
    "白字黑底 · 仅靠密度": "White on black",
    "背景": "Background",
    "移除背景": "Remove background",
    "导出": "Export",
    "输出格式": "Output format",
    "JPEG 质量": "JPEG quality",
    "保留原声": "Keep original audio",
    "视频质量（CRF）": "Video quality (CRF)",
    "H.264 / yuv420p + AAC；CRF 越小画质越高、体积越大。": (
        "H.264 / yuv420p + AAC; lower CRF means higher quality and a larger file."
    ),
    "彩色输出": "Color output",
    "循环播放": "Loop playback",
    "窗口播放（Tk）": "Play in Tk window",
    "--term 终端播放": "--term: terminal",
    "导出路径": "Export path",
    "浏览": "Browse",
    "开始转换": "Start conversion",
    "转换中…": "Converting…",
    "取消": "Cancel",
    "实时预览": "Live preview",
    "预览缩放": "Preview zoom",
    "适应窗口": "Fit to window",
    "时间线 · 选帧与裁剪": "Timeline · frames & trim",
    "▶ 播放所选": "▶ Play selection",
    "⏸ 暂停": "⏸ Pause",
    "设为入点  I": "Set in  I",
    "设为出点  O": "Set out  O",
    "仅当前帧": "Current frame only",
    "重置范围": "Reset range",
    "拖动胶片条选帧 · 拖动两端手柄裁剪范围 · ←/→ 逐帧（Shift 跳 10 帧）· 空格播放 · I / O 设入点 / 出点 · R 重置": (
        "Drag the filmstrip to pick a frame · drag either handle to trim · ←/→ step frames (Shift: 10) · Space: play · I / O: in / out · R: reset"
    ),
    # ---- format hints -----------------------------------------------------
    ".png · 高清位图（当前帧）": ".png · HD bitmap (current frame)",
    ".jpg · 有损位图（当前帧）": ".jpg · lossy bitmap (current frame)",
    ".gif · 循环动画": ".gif · looping animation",
    ".html · 独立网页": ".html · standalone web page",
    ".sh · 终端播放脚本": ".sh · terminal player script",
    ".mp4 · H.264 视频（可保留原声）": ".mp4 · H.264 video (audio optional)",
    ".py · 独立 Python 播放脚本": ".py · standalone Python player",
    # ---- status messages --------------------------------------------------
    "输出格式：{fmt}（{ext}）": "Output format: {fmt} ({ext})",
    "MP4 将保留原声（音频编码为 AAC）。": "MP4 will keep the original audio (encoded as AAC).",
    "已关闭“保留原声”，MP4 将输出无声视频。": "“Keep original audio” is off: MP4 output will be silent.",
    "MP4 视频质量：CRF {crf}（越小画质越高、文件越大）。": (
        "MP4 video quality: CRF {crf} (lower = higher quality, larger file)."
    ),
    "Python 脚本默认输出 24 位彩色字符（窗口与终端均生效，运行时可用 --no-color 关闭）。": (
        "Python script outputs 24-bit color by default (window and terminal; use --no-color at runtime to turn off)."
    ),
    "已关闭“彩色输出”：Python 脚本默认只输出无色字符（运行时可用 --color 开启）。": (
        "“Color output” is off: the Python script outputs plain characters by default (use --color at runtime to turn on)."
    ),
    "Python 脚本默认循环播放（运行时可用 --once 只播放一次）。": (
        "Python script loops by default (use --once at runtime to play once)."
    ),
    "Python 脚本默认播放一次（运行时可用 --loop 循环播放）。": (
        "Python script plays once by default (use --loop at runtime to loop)."
    ),
    "Python 脚本默认弹出 Tk 窗口播放（Esc 关闭、空格暂停、F11 全屏）；运行时可用 --term 改用终端。": (
        "Python script opens a Tk window by default (Esc closes, Space pauses, F11 fullscreen); use --term at runtime for the terminal."
    ),
    "已关闭“窗口播放”：Python 脚本默认在终端播放（运行时可用 --window 打开 Tk 窗口）。": (
        "“Play in Tk window” is off: the Python script plays in the terminal by default (use --window at runtime to open a Tk window)."
    ),
    "已切换为黑白输出：所有字形为白色，明暗只由字符密度表现（适合经典字符画）。": (
        "Switched to monochrome: all glyphs are white and tones come from density alone (classic ASCII art)."
    ),
    "已切换为彩色输出：字形颜色取原图像素颜色。": "Switched to color: glyphs use the source pixel colors.",
    "已关闭背景移除：保留原始背景（以字符形式显示）。": (
        "Background removal off: the original background is kept (shown as characters)."
    ),
    "已开启背景移除：与四周背景色相近的区域替换为黑色空格，只保留主体字符。": (
        "Background removal on: areas close to the border color become black spaces; only the subject remains."
    ),
    "未检测到四周同色背景（边缘颜色不统一，保持原样）": (
        "No uniform background around the edges (kept as is)"
    ),
    "渐变/纹理背景": "gradient/textured background",
    "纯色背景": "solid-color background",
    "检测到{kind} rgb({r},{g},{b})（占边缘 {percent}%），已替换为黑色空格": (
        "Detected {kind} rgb({r},{g},{b}) ({percent}% of border) — replaced with black spaces"
    ),
    "检测到{kind} rgb({r},{g},{b})（占边缘 {percent}%），当前未移除": (
        "Detected {kind} rgb({r},{g},{b}) ({percent}% of border) — currently kept"
    ),
    "预计文件大小：暂无法估算": "Estimated file size: unavailable",
    "预计文件大小：约 {size}（{frames} 帧，按当前预览帧估算；重复帧去重后可能更小）": (
        "Estimated file size: about {size} ({frames} frames, estimated from the preview frame; deduplication may reduce it)"
    ),
    "加载输入文件后可用": "Available after loading a file",
    "静态图片无音轨，输出无声 MP4": "Static image has no audio; silent MP4",
    "输入无音轨，已禁用（输出无声 MP4）": "No audio track; disabled (silent MP4)",
    "检测到音轨，保留原声": "Audio detected; original audio kept",
    "已关闭：输出无声 MP4": "Off: silent MP4 output",
    "音轨未知，导出时由 FFmpeg 检测": "Audio unknown; FFmpeg checks on export",
    # ---- dialogs / file loading -------------------------------------------
    "选择导出路径": "Choose export path",
    "{fmt} 文件": "{fmt} file",
    "所有文件": "All files",
    "导出路径已设置为：{path}": "Export path set to: {path}",
    "选择图片或视频文件": "Choose an image or video file",
    "所有支持的格式": "All supported formats",
    "图片 (PNG / JPG / JPEG / WEBP / BMP / GIF)": "Images (PNG / JPG / JPEG / WEBP / BMP / GIF)",
    "视频 (MP4 / MKV / AVI / MOV / WebM)": "Videos (MP4 / MKV / AVI / MOV / WebM)",
    "无法打开文件": "Cannot open file",
    "参数无效": "Invalid settings",
    "正在读取 {name} …": "Reading {name} …",
    "打开失败：{detail}": "Failed to open: {detail}",
    "已加载 {name} · 后端 {backend}": "Loaded {name} · backend {backend}",
    "视频质量（CRF）必须是整数。": "Video quality (CRF) must be an integer.",
    "预览失败：{detail}": "Preview failed: {detail}",
    "预览已更新 · {cols}×{rows} 字符": "Preview updated · {cols}×{rows} chars",
    # ---- placeholder ------------------------------------------------------
    "从左侧选择图片或视频文件开始预览\n\n": "Choose an image or video file on the left to start previewing\n\n",
    "图片：PNG / JPG / JPEG / WEBP / BMP / GIF\n": "Images: PNG / JPG / JPEG / WEBP / BMP / GIF\n",
    "视频：MP4 / MKV / AVI / MOV / WebM\n\n": "Videos: MP4 / MKV / AVI / MOV / WebM\n\n",
    "调整字符集、亮度、对比度与宽度，预览会实时刷新。\n": (
        "Adjust charset, brightness, contrast and width; the preview refreshes live.\n"
    ),
    "全屏显示中：Esc 停止预览播放，Alt+F4 或右上角“退出”关闭程序。\n": (
        "Fullscreen: Esc stops preview playback; Alt+F4 or “Exit” (top right) closes the app.\n"
    ),
    # ---- file info --------------------------------------------------------
    "静态图片 · Pillow 读取": "Static image · read by Pillow",
    "约 {n} 帧": "about {n} frames",
    "帧数未知": "frame count unknown",
    "（超过上限，仅处理前 {n} 帧）": " (over the limit; only the first {n} frames are processed)",
    "有音轨（MP4 可保留原声）": "with audio (MP4 can keep it)",
    "无音轨": "no audio",
    "音轨未知（MP4 导出时由 FFmpeg 检测）": "audio unknown (FFmpeg checks during MP4 export)",
    "时长未知": "duration unknown",
    "后端：{backend} · {audio}": "Backend: {backend} · {audio}",
    "提示：{note}": "Note: {note}",
    "Pillow 动画": "Pillow animation",
    # ---- timeline / preview meta -----------------------------------------
    "第 {frame} 帧": "Frame {frame}",
    "预览缩放：{value}（实际 {percent}% · 仅影响显示，不改变字符宽度 {columns} 列）。": (
        "Preview zoom: {value} (actual {percent}% · display only; character width stays {columns} columns)."
    ),
    "末尾有无法解码的帧，时间线已修正为 {n} 帧。": (
        "The last frames could not be decoded; the timeline was corrected to {n} frames."
    ),
    "{cols} × {rows} 字符 · 第 {index} / {total} 帧 · {colour}": (
        "{cols} × {rows} chars · frame {index} / {total} · {colour}"
    ),
    "{cols} × {rows} 字符 · 第 1 帧 · {colour}": "{cols} × {rows} chars · frame 1 · {colour}",
    "第 {index} / {total} 帧 · {time}": "Frame {index} / {total} · {time}",
    "仅第 {n} 帧": "Frame {n} only",
    "已选 第 {start}–{end} 帧 · {count} 帧 · {seconds} s": (
        "Selected frames {start}–{end} · {count} frames · {seconds} s"
    ),
    "已选 第 {start}–{end} 帧 · {count} 帧": "Selected frames {start}–{end} · {count} frames",
    "已选择单帧：第 {n} 帧（PNG / JPEG 导出该帧；动画格式只含 1 帧）。": (
        "Single frame selected: frame {n} (PNG / JPEG export this frame; animation formats contain 1 frame)."
    ),
    "已选择第 {start}–{end} 帧（共 {count} 帧，约 {seconds} 秒）；导出只使用该范围。": (
        "Selected frames {start}–{end} ({count} frames, about {seconds} s); export uses only this range."
    ),
    "已选择第 {start}–{end} 帧（共 {count} 帧）；导出只使用该范围。": (
        "Selected frames {start}–{end} ({count} frames); export uses only this range."
    ),
    "已定位到第 {index} / {total} 帧（{time}）。": "Jumped to frame {index} / {total} ({time}).",
    "已暂停预览播放。": "Preview playback paused.",
    "正在预览所选范围：第 {start}–{end} 帧（{count} 帧，{fps} fps，循环播放；空格 / Esc 停止）。": (
        "Previewing the selection: frames {start}–{end} ({count} frames, {fps} fps, looping; Space / Esc to stop)."
    ),
    "已停止预览播放。": "Preview playback stopped.",
    # ---- export flow ------------------------------------------------------
    "尚未选择文件": "No file selected",
    "请先选择一个图片或视频文件。": "Please choose an image or video file first.",
    "输出格式无效": "Invalid output format",
    "不支持的输出格式：{fmt}": "Unsupported output format: {fmt}",
    "导出路径无效": "Invalid export path",
    "超长视频提示": "Long video",
    "检测到视频约 {frames} 帧，超过帧数上限 {max} 帧。\n\n本次只转换前 {max} 帧，是否继续？": (
        "The video has about {frames} frames, above the {max}-frame limit.\n\nOnly the first {max} frames will be converted. Continue?"
    ),
    "已取消：超长视频未确认。": "Cancelled: long video not confirmed.",
    "准备中…": "Preparing…",
    "开始转换：{fmt} → {name}": "Starting conversion: {fmt} → {name}",
    "正在分析输入…": "Analyzing input…",
    "正在转换：{stage}": "Converting: {stage}",
    "{stage} · {current} / {total}": "{stage} · {current} / {total}",
    "{stage} · 已处理 {current} 帧": "{stage} · {current} frames processed",
    "完成 · {frames} 帧 · {size}": "Done · {frames} frames · {size}",
    "{message} 已保存到 {path}": "{message} Saved to {path}",
    "输出：{path}": "Output: {path}",
    "大小：{size}": "Size: {size}",
    "帧数：{frames}": "Frames: {frames}",
    "耗时：{seconds} 秒": "Time: {seconds} s",
    "转换完成": "Conversion complete",
    "已取消": "Cancelled",
    "转换已取消，未写入输出文件。": "Conversion cancelled; no output file was written.",
    "转换失败": "Conversion failed",
    "转换失败：{message}": "Conversion failed: {message}",
    "正在取消…": "Cancelling…",
    "正在取消转换…": "Cancelling conversion…",
    # ---- runtime: export results (exporters/*.py) --------------------------
    "已导出高清 PNG（{width}×{height} 像素）。": "Exported HD PNG ({width}×{height} px).",
    "已导出 JPEG（{width}×{height} 像素，质量 {quality}）。": (
        "Exported JPEG ({width}×{height} px, quality {quality})."
    ),
    "已导出 GIF（{width}×{height} 像素，{frames} 帧，约 {fps} fps，{delay} ms/帧）。": (
        "Exported GIF ({width}×{height} px, {frames} frames, about {fps} fps, {delay} ms/frame)."
    ),
    "已导出 GIF（{width}×{height} 像素，单帧）。": "Exported GIF ({width}×{height} px, single frame).",
    "已导出 MP4（{width}×{height} 像素，{frames} 帧，{fps} fps，约 {duration} 秒，CRF {crf}，{audio}）。": (
        "Exported MP4 ({width}×{height} px, {frames} frames, {fps} fps, about {duration} s, CRF {crf}, {audio})."
    ),
    "已导出 MP4（{width}×{height} 像素，单帧，CRF {crf}，{audio}）。": (
        "Exported MP4 ({width}×{height} px, single frame, CRF {crf}, {audio})."
    ),
    "已导出独立 HTML（{cols}×{rows} 字符，{frames} 帧，可直接用浏览器打开）。": (
        "Exported standalone HTML ({cols}×{rows} chars, {frames} frames; open it in a browser)."
    ),
    "已导出 Shell 播放脚本（{cols}×{rows} 字符，{frames} 帧，约 {fps} fps）。运行：bash {name}": (
        "Exported Shell player script ({cols}×{rows} chars, {frames} frames, about {fps} fps). Run: bash {name}"
    ),
    "已导出 Python 播放脚本（{cols}×{rows} 字符，{frames} 帧，约 {fps} fps，{color}，{loop}，{mode}，{unique} 个不同帧）。运行：python {name}": (
        "Exported Python player script ({cols}×{rows} chars, {frames} frames, about {fps} fps, {color}, {loop}, {mode}, {unique} unique frames). Run: python {name}"
    ),
    "含原声（AAC）": "with audio (AAC)",
    "无声": "silent",
    "无色": "no color",
    "播放一次": "play once",
    "Tk 窗口": "Tk window",
    "终端": "terminal",
    # ---- runtime: export notes --------------------------------------------
    "静态图导出为单帧 GIF。": "Static image exported as a single-frame GIF.",
    "未找到 FFmpeg，已使用 Pillow 合成 GIF。": "FFmpeg not found; the GIF was assembled with Pillow.",
    "静态图导出为单帧 HTML 页面。": "Static image exported as a single-frame HTML page.",
    "静态图导出为单帧静音 MP4。": "Static image exported as a single-frame silent MP4.",
    "已通过 FFmpeg 检测到音轨。": "Audio track detected via FFmpeg.",
    "已通过 FFmpeg 确认输入没有音轨，输出为无声 MP4。": (
        "FFmpeg confirmed the input has no audio; the output is a silent MP4."
    ),
    "无法确认输入是否含音轨，输出为无声 MP4。": (
        "Could not confirm whether the input has audio; the output is a silent MP4."
    ),
    "已按设置关闭“保留原声”，输出为无声 MP4。": (
        "“Keep original audio” was turned off; the output is a silent MP4."
    ),
    "输入没有音轨，输出为无声 MP4。": "The input has no audio track; the output is a silent MP4.",
    "音画时长偏差约 {deviation} 秒（视频 {video} s / 音频 {audio} s），超过 {tolerance} 秒容差。": (
        "Audio/video duration differs by about {deviation} s (video {video} s / audio {audio} s), above the {tolerance} s tolerance."
    ),
    "静态图导出为单帧 Python 脚本（播放一次即结束，可加 --loop 循环）。": (
        "Static image exported as a single-frame Python script (plays once; add --loop to repeat)."
    ),
    "已对重复帧去重：{ticks} 帧中仅 {unique} 个不同帧，脚本体积更小，播放时长不变。": (
        "Duplicate frames removed: only {unique} unique frames in {ticks} ticks, so the script is smaller and plays just as long."
    ),
    "Python 脚本只播放字符画面，不包含音频。": (
        "The Python script plays only the character animation; it contains no audio."
    ),
    "默认在 Tk 窗口中播放（Esc 关闭、空格暂停、F11 全屏）；加 --term 可改用终端播放。": (
        "Plays in a Tk window by default (Esc closes, Space pauses, F11 fullscreen); add --term to play in the terminal."
    ),
    "静态图导出为单帧 Shell 动画（每 1 秒刷新一次）。": (
        "Static image exported as a single-frame Shell animation (refreshes every 1 s)."
    ),
    "部分帧延迟为 0 或过短，已按 100 ms/帧处理。": (
        "Some frame delays were 0 or too short; they were treated as 100 ms/frame."
    ),
    "动画各帧延迟不一致（可变帧率），已按平均帧率 {fps} fps 处理。": (
        "Frame delays differ (variable frame rate); the average of {fps} fps was used."
    ),
    "检测到可变帧率（VFR），已按平均帧率 {fps} fps 归一化输出。": (
        "Variable frame rate (VFR) detected; the output was normalised to the average of {fps} fps."
    ),
    "输入视频没有音轨，将正常转换为无声动画。": (
        "The input video has no audio track; it will be converted to a silent animation."
    ),
    "未能读取输入帧率，已按 25 fps 估算。": "Could not read the input frame rate; 25 fps was assumed.",
    "OpenCV 后端不检测音轨；输出始终不保留音频。": (
        "The OpenCV backend does not detect audio; the output never keeps audio."
    ),
    "OpenCV 未能读取有效帧率，已按 25 fps 估算。": "OpenCV could not read a valid frame rate; 25 fps was assumed.",
    "imageio 后端不检测音轨；输出始终不保留音频。": (
        "The imageio backend does not detect audio; the output never keeps audio."
    ),
    "视频约 {frame_count} 帧，超过帧数上限 {max_frames}，仅处理前 {max_frames} 帧。": (
        "The video has about {frame_count} frames, above the {max_frames}-frame limit; only the first {max_frames} frames are processed."
    ),
    "无法预估视频总帧数，最多处理 {max_frames} 帧。": (
        "Could not estimate the total frame count; at most {max_frames} frames are processed."
    ),
    "已裁剪：仅导出第 {start}–{end} 帧（共 {count} 帧）。": (
        "Trimmed: only frames {start}–{end} ({count} frames) are exported."
    ),
    "已裁剪：仅导出第 {start} 帧（共 1 帧）。": "Trimmed: only frame {start} (1 frame) is exported.",
    # ---- runtime: progress stages -----------------------------------------
    "正在渲染帧": "Rendering frames",
    "正在合成音频（mux）": "Muxing audio (mux)",
    "正在渲染第 {count} 帧": "Rendering frame {count}",
    "已渲染当前帧": "Rendered the current frame",
    "正在合成 GIF 第 {count} 帧": "Compositing GIF frame {count}",
    "正在渲染 GIF 第 {count} 帧": "Rendering GIF frame {count}",
    "正在编码 HTML 第 {count} 帧": "Encoding HTML frame {count}",
    "正在生成 Shell 第 {count} 帧": "Generating Shell frame {count}",
    "正在生成 Python 脚本第 {count} 帧": "Generating Python script frame {count}",
    "PNG 导出完成": "PNG export complete",
    "JPEG 导出完成": "JPEG export complete",
    # ---- runtime: validation / export errors --------------------------------
    "字符集必须是文本。": "The character set must be text.",
    "字符集不能为空。": "The character set cannot be empty.",
    "字符集过长（最多 {max_length} 个字符）。": "The character set is too long (at most {max_length} characters).",
    "字符集不能包含换行、制表符或其他控制字符。": (
        "The character set cannot contain newlines, tabs or other control characters."
    ),
    "字符集不能全是空白字符。": "The character set cannot consist only of whitespace.",
    "宽度必须在 {min_width}–{max_width} 之间。": "Width must be between {min_width} and {max_width}.",
    "亮度参数无效。": "Invalid brightness value.",
    "对比度参数无效。": "Invalid contrast value.",
    "JPEG 质量必须在 1–100 之间。": "JPEG quality must be between 1 and 100.",
    "帧数上限必须大于 0。": "The frame limit must be greater than 0.",
    "视频质量（CRF）参数无效。": "Invalid video quality (CRF) value.",
    "视频质量（CRF）必须在 {min_crf}–{max_crf} 之间。": (
        "Video quality (CRF) must be between {min_crf} and {max_crf}."
    ),
    "裁剪起始帧无效。": "Invalid trim start frame.",
    "裁剪结束帧无效。": "Invalid trim end frame.",
    "导出路径不能为空。": "The export path cannot be empty.",
    "导出路径是一个文件夹，请指定完整的文件名。": (
        "The export path is a folder; please specify a full file name."
    ),
    "无法创建导出目录：{detail}": "Cannot create the export folder: {detail}",
    "无法在目标目录创建临时文件：{detail}": "Cannot create a temporary file in the target folder: {detail}",
    "无法写入输出文件：{detail}": "Cannot write the output file: {detail}",
    "不支持的输出格式：{format_name}": "Unsupported output format: {format_name}",
    "转换已取消。": "Conversion cancelled.",
    "无法读取图片：{detail}": "Cannot read the image: {detail}",
    "未找到 FFmpeg / ffprobe，无法探测媒体流信息。": "FFmpeg / ffprobe not found; cannot probe media streams.",
    "未找到 FFmpeg，无法导出 MP4。请安装 FFmpeg 并加入 PATH，或执行 pip install imageio-ffmpeg 后重试。": (
        "FFmpeg not found; cannot export MP4. Install FFmpeg and add it to PATH, or run pip install imageio-ffmpeg and try again."
    ),
    "无法打开视频文件。已尝试的后端 → {detail}": "Cannot open the video file. Backends tried → {detail}",
    "FFmpeg 解码失败：{detail}": "FFmpeg decoding failed: {detail}",
    "FFmpeg 未解码出任何视频帧。": "FFmpeg decoded no video frames.",
    "未安装 OpenCV（opencv-python）。": "OpenCV (opencv-python) is not installed.",
    "未安装 imageio。": "imageio is not installed.",
    "未知的视频后端：{backend}": "Unknown video backend: {backend}",
    "没有可用后端": "no backend available",
    "ffmpeg：未找到可执行文件（可运行 pip install imageio-ffmpeg）": (
        "ffmpeg: executable not found (try pip install imageio-ffmpeg)"
    ),
    "无法读取动画：{detail}": "Cannot read the animation: {detail}",
    "未能从输入中生成任何 ASCII 帧。": "No ASCII frames could be generated from the input.",
    "未找到 FFmpeg，无法合成 GIF。": "FFmpeg not found; cannot assemble the GIF.",
    "FFmpeg 合成 GIF 失败：{detail}": "FFmpeg failed to assemble the GIF: {detail}",
    "GIF 导出失败：没有生成任何帧。": "GIF export failed: no frames were generated.",
    "HTML 导出失败：没有生成任何帧。": "HTML export failed: no frames were generated.",
    "MP4 导出失败：没有渲染出任何帧。{detail}": "MP4 export failed: no frames were rendered. {detail}",
    "FFmpeg 编码 MP4 失败：{detail}": "FFmpeg failed to encode the MP4: {detail}",
    "FFmpeg 编码 MP4 失败：未生成有效的视频文件。": (
        "FFmpeg failed to encode the MP4: no valid video file was produced."
    ),
    "音频 mux 失败：{detail}": "Audio mux failed: {detail}",
    "音频 mux 失败：未生成有效的输出文件。": "Audio mux failed: no valid output file was produced.",
    "音频 mux 失败：输出文件不包含音频流。": "Audio mux failed: the output file contains no audio stream.",
    "FFmpeg 处理超时，已终止。": "FFmpeg timed out and was terminated.",
    "Python 脚本导出失败：没有生成任何帧。": "Python script export failed: no frames were generated.",
    "Shell 导出失败：没有生成任何帧。": "Shell export failed: no frames were generated.",
    "已指定使用 FFmpeg 合成 GIF，但未找到 FFmpeg。请安装 FFmpeg 或 imageio-ffmpeg，或移除 ASCII_ANIMATION_GIF_WRITER=ffmpeg。": (
        "FFmpeg was requested for GIF assembly but was not found. Install FFmpeg or imageio-ffmpeg, or remove ASCII_ANIMATION_GIF_WRITER=ffmpeg."
    ),
    "图片只有一帧，不是动画。": "The image has only one frame and is not an animation.",
    "Pillow 无法打开动画：{detail}": "Pillow cannot open the animation: {detail}",
    "Pillow 未能从动画中解码任何帧。": "Pillow decoded no frames from the animation.",
    "OpenCV 无法打开该视频文件。": "OpenCV cannot open this video file.",
    "imageio 无法打开视频：{detail}": "imageio cannot open the video: {detail}",
    "文件中没有视频流。": "The file contains no video stream.",
    "无法获取视频分辨率。": "Cannot get the video resolution.",
    "ffprobe 探测失败：{detail}": "ffprobe failed: {detail}",
    "ffprobe 输出无法解析：{detail}": "Cannot parse ffprobe output: {detail}",
    "无法识别视频流：{detail}": "Cannot recognise the video stream: {detail}",
    "无法从 FFmpeg 输出解析视频分辨率。": "Cannot parse the video resolution from FFmpeg output.",
    "无法识别媒体流：{detail}": "Cannot recognise the media stream: {detail}",
    "imageio 无法读取视频分辨率。": "imageio cannot read the video resolution.",
    "OpenCV 无法读取视频分辨率。": "OpenCV cannot read the video resolution.",
    "OpenCV 未能从视频中解码任何帧。": "OpenCV decoded no frames from the video.",
    "imageio 未能从视频中解码任何帧。": "imageio decoded no frames from the video.",
    "未能解码第 {index} 帧。": "Could not decode frame {index}.",
    "无法解码第 {index} 帧：{detail}": "Cannot decode frame {index}: {detail}",    "擦除": "Erase",
    "框选清除": "Area erase",
    "取色清除": "Color erase",
    "撤销": "Undo",
    "清空": "Clear all",
    "加载文件后可在预览上框选区域或取色，把不需要的部分变成黑色空格": "Load a file to select an area or pick a color in the preview and turn unwanted parts into black spaces",
    "框选清除：在预览上拖动框选；取色清除：在预览上点击颜色。清除只作用于所选区域或颜色，可随时撤销。": "Area erase: drag a box on the preview; Color erase: click a color on the preview. Only the chosen area or color is cleared, and you can undo at any time.",
    "已手动清除 {rects} 个区域、{colors} 种颜色：预览、时间线与导出同步生效，原文件不会被修改。": "Manually cleared: {rects} area(s), {colors} color(s) — applied to the preview, timeline and exports alike; the source file is never modified.",
    "框选清除：在预览画面上按住并拖动选择要清除的区域（Esc 取消）。": "Area erase: press and drag on the preview to select the area to clear (Esc to cancel).",
    "取色清除：在预览画面上点击要清除的颜色，所有相近颜色的字符格会一起清除（Esc 取消）。": "Color erase: click the color to clear on the preview; every cell of that color family is cleared together (Esc to cancel).",
    "已退出手动清除模式。": "Exited manual erase mode.",
    "已取消手动清除工具。": "Manual erase tool cancelled.",
    "已清除框选区域：第 {r0}–{r1} 行、第 {c0}–{c1} 列（共 {cells} 格），仅这些格子变为黑色空格。": "Cleared the selected area: rows {r0}–{r1}, columns {c0}–{c1} ({cells} cells); only these cells become black spaces.",
    "已清除颜色 rgb({r},{g},{b})：画面中 {count} 个相近颜色的字符格一起变为黑色空格。": "Cleared color rgb({r},{g},{b}): {count} cells of that color family become black spaces.",
    "该颜色已在清除列表中：rgb({r},{g},{b})，无需重复添加。": "That color is already in the clear list: rgb({r},{g},{b}); no need to add it again.",
    "已撤销上一次手动清除，画面已恢复该部分。": "Undid the last manual clear; that part of the picture is restored.",
    "没有可撤销的手动清除。": "Nothing to undo.",
    "已清空全部手动清除，画面恢复为自动处理结果。": "Cleared all manual erases; the picture is back to the automatic result.",
    "没有手动清除可清空。": "There are no manual clears to clear.",
    # ---- input size limit ---------------------------------------------------
    "单个文件最大 {mb} MB。": "Maximum file size: {mb} MB.",
    "文件过大：{name} 为 {size} MB，超过最大允许的 {limit} MB。": "File too large: {name} is {size} MB, exceeding the {limit} MB limit.",
}
