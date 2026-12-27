"""Deutscher Katalog.  Schlüssel sind die chinesischen Quelltexte."""

MESSAGES = {
    # ---- header / general -------------------------------------------------
    "语言": "Sprache",
    "退出": "Beenden",
    "图片 / 视频 → 字符动画  ·  高清位图 · GIF · MP4 · HTML · Shell · Python": (
        "Bild / Video → ASCII-Animation  ·  HD-Bitmap · GIF · MP4 · HTML · Shell · Python"
    ),
    "{w}×{h} 屏幕": "Bildschirm {w}×{h}",
    # ---- initial state ----------------------------------------------------
    "尚未选择文件。支持 PNG / JPG / JPEG / WEBP / BMP / GIF 与 MP4 / MKV / AVI / MOV / WebM。": (
        "Noch keine Datei gewählt. Unterstützt PNG / JPG / JPEG / WEBP / BMP / GIF und MP4 / MKV / AVI / MOV / WebM."
    ),
    "{n} 列": "{n} Spalten",
    "未加载": "Nicht geladen",
    "就绪 · 请选择图片或视频文件": "Bereit · Bild- oder Videodatei wählen",
    "帧 {index} / {total}": "Bild {index} / {total}",
    "预计文件大小：加载输入文件后可用": "Geschätzte Dateigröße: nach dem Laden einer Datei verfügbar",
    "加载输入文件后检测四周是否有大范围同色背景": (
        "Eingabedatei laden, um einen einfarbigen Hintergrund an den Rändern zu erkennen"
    ),
    "等待转换": "Warte auf Konvertierung",
    # ---- cards / labels ---------------------------------------------------
    "输入文件": "Eingabedatei",
    "选择文件": "Datei wählen",
    "字符集": "Zeichensatz",
    "字符由密到疏排列，默认 @%#*+=-:.；越亮的像素匹配墨迹越密的字符（按字形实测覆盖率）。": (
        "Von dicht nach locker sortiert, Standard @%#*+=-:. Hellere Pixel erhalten dichtere Zeichen, gewählt nach der gemessenen Tintendeckung."
    ),
    "画面调节": "Anpassungen",
    "亮度": "Helligkeit",
    "对比度": "Kontrast",
    "宽度（字符列数）": "Breite (Spalten)",
    "色彩": "Farbe",
    "彩色": "Farbe",
    "黑白": "Mono",
    "字形取原图颜色": "Originalfarben",
    "白字黑底 · 仅靠密度": "Weiß auf Schwarz",
    "背景": "Hintergrund",
    "移除背景": "Hintergrund entfernen",
    "导出": "Export",
    "输出格式": "Ausgabeformat",
    "JPEG 质量": "JPEG-Qualität",
    "保留原声": "Originalton behalten",
    "视频质量（CRF）": "Videoqualität (CRF)",
    "H.264 / yuv420p + AAC；CRF 越小画质越高、体积越大。": (
        "H.264 / yuv420p + AAC; kleineres CRF bedeutet höhere Qualität und größere Dateien."
    ),
    "彩色输出": "Farbausgabe",
    "循环播放": "Endlosschleife",
    "窗口播放（Tk）": "Im Tk-Fenster abspielen",
    "--term 终端播放": "--term: Terminal",
    "导出路径": "Exportpfad",
    "浏览": "Durchsuchen",
    "开始转换": "Konvertierung starten",
    "转换中…": "Konvertiere…",
    "取消": "Abbrechen",
    "实时预览": "Live-Vorschau",
    "预览缩放": "Vorschau-Zoom",
    "适应窗口": "An Fenster anpassen",
    "时间线 · 选帧与裁剪": "Zeitleiste · Bilder & Zuschnitt",
    "▶ 播放所选": "▶ Auswahl abspielen",
    "⏸ 暂停": "⏸ Pause",
    "设为入点  I": "Start setzen  I",
    "设为出点  O": "Ende setzen  O",
    "仅当前帧": "Nur aktuelles Bild",
    "重置范围": "Bereich zurücksetzen",
    "拖动胶片条选帧 · 拖动两端手柄裁剪范围 · ←/→ 逐帧（Shift 跳 10 帧）· 空格播放 · I / O 设入点 / 出点 · R 重置": (
        "Filmstreifen ziehen, um ein Bild zu wählen · Griffe ziehen, um zuzuschneiden · ←/→ Bild für Bild (Umschalt: 10) · Leertaste: abspielen · I / O: Start / Ende · R: zurücksetzen"
    ),
    # ---- format hints -----------------------------------------------------
    ".png · 高清位图（当前帧）": ".png · HD-Bitmap (aktuelles Bild)",
    ".jpg · 有损位图（当前帧）": ".jpg · verlustbehaftete Bitmap (aktuelles Bild)",
    ".gif · 循环动画": ".gif · Endlos-Animation",
    ".html · 独立网页": ".html · eigenständige Webseite",
    ".sh · 终端播放脚本": ".sh · Terminal-Wiedergabeskript",
    ".mp4 · H.264 视频（可保留原声）": ".mp4 · H.264-Video (Ton optional)",
    ".py · 独立 Python 播放脚本": ".py · eigenständiger Python-Player",
    # ---- status messages --------------------------------------------------
    "输出格式：{fmt}（{ext}）": "Ausgabeformat: {fmt} ({ext})",
    "MP4 将保留原声（音频编码为 AAC）。": "Das MP4 behält den Originalton (als AAC kodiert).",
    "已关闭“保留原声”，MP4 将输出无声视频。": "„Originalton behalten“ ist aus: Das MP4 wird stumm.",
    "MP4 视频质量：CRF {crf}（越小画质越高、文件越大）。": (
        "MP4-Videoqualität: CRF {crf} (kleiner = höhere Qualität, größere Datei)."
    ),
    "Python 脚本默认输出 24 位彩色字符（窗口与终端均生效，运行时可用 --no-color 关闭）。": (
        "Das Python-Skript gibt standardmäßig 24-Bit-Farben aus (Fenster und Terminal; mit --no-color beim Start abschaltbar)."
    ),
    "已关闭“彩色输出”：Python 脚本默认只输出无色字符（运行时可用 --color 开启）。": (
        "„Farbausgabe“ ist aus: Das Python-Skript gibt standardmäßig farblose Zeichen aus (mit --color beim Start einschaltbar)."
    ),
    "Python 脚本默认循环播放（运行时可用 --once 只播放一次）。": (
        "Das Python-Skript wiederholt standardmäßig (mit --once beim Start nur einmal)."
    ),
    "Python 脚本默认播放一次（运行时可用 --loop 循环播放）。": (
        "Das Python-Skript läuft standardmäßig einmal (mit --loop beim Start wiederholen)."
    ),
    "Python 脚本默认弹出 Tk 窗口播放（Esc 关闭、空格暂停、F11 全屏）；运行时可用 --term 改用终端。": (
        "Das Python-Skript öffnet standardmäßig ein Tk-Fenster (Esc schließt, Leertaste pausiert, F11 Vollbild); mit --term beim Start im Terminal."
    ),
    "已关闭“窗口播放”：Python 脚本默认在终端播放（运行时可用 --window 打开 Tk 窗口）。": (
        "„Im Tk-Fenster abspielen“ ist aus: Das Python-Skript läuft standardmäßig im Terminal (mit --window beim Start im Tk-Fenster)."
    ),
    "已切换为黑白输出：所有字形为白色，明暗只由字符密度表现（适合经典字符画）。": (
        "Auf Monochrom umgeschaltet: Alle Zeichen sind weiß, Helligkeit entsteht nur durch Dichte (klassische ASCII-Kunst)."
    ),
    "已切换为彩色输出：字形颜色取原图像素颜色。": (
        "Auf Farbe umgeschaltet: Zeichen übernehmen die Farben der Quellpixel."
    ),
    "已关闭背景移除：保留原始背景（以字符形式显示）。": (
        "Hintergrundentfernung aus: Der ursprüngliche Hintergrund bleibt (als Zeichen dargestellt)."
    ),
    "已开启背景移除：与四周背景色相近的区域替换为黑色空格，只保留主体字符。": (
        "Hintergrundentfernung an: Bereiche nahe der Randfarbe werden zu schwarzen Leerzeichen; nur das Motiv bleibt."
    ),
    "未检测到四周同色背景（边缘颜色不统一，保持原样）": (
        "Kein einheitlicher Hintergrund an den Rändern erkannt (unverändert)"
    ),
    "渐变/纹理背景": "Verlaufs-/Texturhintergrund",
    "纯色背景": "einfarbiger Hintergrund",
    "检测到{kind} rgb({r},{g},{b})（占边缘 {percent}%），已替换为黑色空格": (
        "{kind} rgb({r},{g},{b}) erkannt ({percent}% des Rands) — durch schwarze Leerzeichen ersetzt"
    ),
    "检测到{kind} rgb({r},{g},{b})（占边缘 {percent}%），当前未移除": (
        "{kind} rgb({r},{g},{b}) erkannt ({percent}% des Rands) — derzeit nicht entfernt"
    ),
    "预计文件大小：暂无法估算": "Geschätzte Dateigröße: nicht verfügbar",
    "预计文件大小：约 {size}（{frames} 帧，按当前预览帧估算；重复帧去重后可能更小）": (
        "Geschätzte Dateigröße: ca. {size} ({frames} Bilder, geschätzt aus dem Vorschaubild; mit Deduplizierung evtl. kleiner)"
    ),
    "加载输入文件后可用": "Nach dem Laden einer Datei verfügbar",
    "静态图片无音轨，输出无声 MP4": "Standbild ohne Ton; stummes MP4",
    "输入无音轨，已禁用（输出无声 MP4）": "Keine Tonspur; deaktiviert (stummes MP4)",
    "检测到音轨，保留原声": "Ton erkannt; Originalton bleibt",
    "已关闭：输出无声 MP4": "Aus: stummes MP4",
    "音轨未知，导出时由 FFmpeg 检测": "Ton unbekannt; FFmpeg prüft beim Export",
    # ---- dialogs / file loading -------------------------------------------
    "选择导出路径": "Exportpfad wählen",
    "{fmt} 文件": "{fmt}-Datei",
    "所有文件": "Alle Dateien",
    "导出路径已设置为：{path}": "Exportpfad gesetzt: {path}",
    "选择图片或视频文件": "Bild- oder Videodatei wählen",
    "所有支持的格式": "Alle unterstützten Formate",
    "图片 (PNG / JPG / JPEG / WEBP / BMP / GIF)": "Bilder (PNG / JPG / JPEG / WEBP / BMP / GIF)",
    "视频 (MP4 / MKV / AVI / MOV / WebM)": "Videos (MP4 / MKV / AVI / MOV / WebM)",
    "无法打开文件": "Datei kann nicht geöffnet werden",
    "参数无效": "Ungültige Einstellungen",
    "正在读取 {name} …": "Lese {name} …",
    "打开失败：{detail}": "Öffnen fehlgeschlagen: {detail}",
    "已加载 {name} · 后端 {backend}": "{name} geladen · Backend {backend}",
    "视频质量（CRF）必须是整数。": "Videoqualität (CRF) muss eine ganze Zahl sein.",
    "预览失败：{detail}": "Vorschau fehlgeschlagen: {detail}",
    "预览已更新 · {cols}×{rows} 字符": "Vorschau aktualisiert · {cols}×{rows} Zeichen",
    # ---- placeholder ------------------------------------------------------
    "从左侧选择图片或视频文件开始预览\n\n": "Links eine Bild- oder Videodatei wählen, um die Vorschau zu starten\n\n",
    "图片：PNG / JPG / JPEG / WEBP / BMP / GIF\n": "Bilder: PNG / JPG / JPEG / WEBP / BMP / GIF\n",
    "视频：MP4 / MKV / AVI / MOV / WebM\n\n": "Videos: MP4 / MKV / AVI / MOV / WebM\n\n",
    "调整字符集、亮度、对比度与宽度，预览会实时刷新。\n": (
        "Zeichensatz, Helligkeit, Kontrast und Breite ändern; die Vorschau aktualisiert sich live.\n"
    ),
    "全屏显示中：Esc 停止预览播放，Alt+F4 或右上角“退出”关闭程序。\n": (
        "Vollbild: Esc stoppt die Wiedergabe; Alt+F4 oder „Beenden“ (oben rechts) schließt die App.\n"
    ),
    # ---- file info --------------------------------------------------------
    "静态图片 · Pillow 读取": "Standbild · mit Pillow gelesen",
    "约 {n} 帧": "ca. {n} Bilder",
    "帧数未知": "Bildanzahl unbekannt",
    "（超过上限，仅处理前 {n} 帧）": " (über dem Limit; nur die ersten {n} Bilder werden verarbeitet)",
    "有音轨（MP4 可保留原声）": "mit Ton (MP4 kann ihn behalten)",
    "无音轨": "kein Ton",
    "音轨未知（MP4 导出时由 FFmpeg 检测）": "Ton unbekannt (FFmpeg prüft beim MP4-Export)",
    "时长未知": "Dauer unbekannt",
    "后端：{backend} · {audio}": "Backend: {backend} · {audio}",
    "提示：{note}": "Hinweis: {note}",
    "Pillow 动画": "Pillow-Animation",
    # ---- timeline / preview meta -----------------------------------------
    "第 {frame} 帧": "Bild {frame}",
    "预览缩放：{value}（实际 {percent}% · 仅影响显示，不改变字符宽度 {columns} 列）。": (
        "Vorschau-Zoom: {value} (tatsächlich {percent}% · nur Anzeige; die Breite bleibt {columns} Spalten)."
    ),
    "末尾有无法解码的帧，时间线已修正为 {n} 帧。": (
        "Die letzten Bilder konnten nicht dekodiert werden; die Zeitleiste wurde auf {n} Bilder korrigiert."
    ),
    "{cols} × {rows} 字符 · 第 {index} / {total} 帧 · {colour}": (
        "{cols} × {rows} Zeichen · Bild {index} / {total} · {colour}"
    ),
    "{cols} × {rows} 字符 · 第 1 帧 · {colour}": "{cols} × {rows} Zeichen · Bild 1 · {colour}",
    "第 {index} / {total} 帧 · {time}": "Bild {index} / {total} · {time}",
    "仅第 {n} 帧": "Nur Bild {n}",
    "已选 第 {start}–{end} 帧 · {count} 帧 · {seconds} s": (
        "Gewählt: Bilder {start}–{end} · {count} Bilder · {seconds} s"
    ),
    "已选 第 {start}–{end} 帧 · {count} 帧": "Gewählt: Bilder {start}–{end} · {count} Bilder",
    "已选择单帧：第 {n} 帧（PNG / JPEG 导出该帧；动画格式只含 1 帧）。": (
        "Einzelbild gewählt: Bild {n} (PNG / JPEG exportieren dieses Bild; Animationsformate enthalten 1 Bild)."
    ),
    "已选择第 {start}–{end} 帧（共 {count} 帧，约 {seconds} 秒）；导出只使用该范围。": (
        "Bilder {start}–{end} gewählt ({count} Bilder, ca. {seconds} s); der Export nutzt nur diesen Bereich."
    ),
    "已选择第 {start}–{end} 帧（共 {count} 帧）；导出只使用该范围。": (
        "Bilder {start}–{end} gewählt ({count} Bilder); der Export nutzt nur diesen Bereich."
    ),
    "已定位到第 {index} / {total} 帧（{time}）。": "Positioniert auf Bild {index} / {total} ({time}).",
    "已暂停预览播放。": "Vorschau-Wiedergabe pausiert.",
    "正在预览所选范围：第 {start}–{end} 帧（{count} 帧，{fps} fps，循环播放；空格 / Esc 停止）。": (
        "Vorschau der Auswahl: Bilder {start}–{end} ({count} Bilder, {fps} fps, Endlosschleife; Leertaste / Esc zum Stoppen)."
    ),
    "已停止预览播放。": "Vorschau-Wiedergabe gestoppt.",
    # ---- export flow ------------------------------------------------------
    "尚未选择文件": "Keine Datei gewählt",
    "请先选择一个图片或视频文件。": "Bitte zuerst eine Bild- oder Videodatei wählen.",
    "输出格式无效": "Ungültiges Ausgabeformat",
    "不支持的输出格式：{fmt}": "Nicht unterstütztes Ausgabeformat: {fmt}",
    "导出路径无效": "Ungültiger Exportpfad",
    "超长视频提示": "Sehr langes Video",
    "检测到视频约 {frames} 帧，超过帧数上限 {max} 帧。\n\n本次只转换前 {max} 帧，是否继续？": (
        "Das Video hat ca. {frames} Bilder und überschreitet das Limit von {max}.\n\nEs werden nur die ersten {max} Bilder konvertiert. Fortfahren?"
    ),
    "已取消：超长视频未确认。": "Abgebrochen: langes Video nicht bestätigt.",
    "准备中…": "Vorbereitung…",
    "开始转换：{fmt} → {name}": "Konvertierung startet: {fmt} → {name}",
    "正在分析输入…": "Eingabe wird analysiert…",
    "正在转换：{stage}": "Konvertiere: {stage}",
    "{stage} · {current} / {total}": "{stage} · {current} / {total}",
    "{stage} · 已处理 {current} 帧": "{stage} · {current} Bilder verarbeitet",
    "完成 · {frames} 帧 · {size}": "Fertig · {frames} Bilder · {size}",
    "{message} 已保存到 {path}": "{message} Gespeichert unter {path}",
    "输出：{path}": "Ausgabe: {path}",
    "大小：{size}": "Größe: {size}",
    "帧数：{frames}": "Bilder: {frames}",
    "耗时：{seconds} 秒": "Dauer: {seconds} s",
    "转换完成": "Konvertierung abgeschlossen",
    "已取消": "Abgebrochen",
    "转换已取消，未写入输出文件。": "Konvertierung abgebrochen; es wurde keine Datei geschrieben.",
    "转换失败": "Konvertierung fehlgeschlagen",
    "转换失败：{message}": "Konvertierung fehlgeschlagen: {message}",
    "正在取消…": "Wird abgebrochen…",
    "正在取消转换…": "Konvertierung wird abgebrochen…",
    # ---- runtime: export results -------------------------------------------
    "已导出高清 PNG（{width}×{height} 像素）。": "HD-PNG exportiert ({width}×{height} px).",
    "已导出 JPEG（{width}×{height} 像素，质量 {quality}）。": (
        "JPEG exportiert ({width}×{height} px, Qualität {quality})."
    ),
    "已导出 GIF（{width}×{height} 像素，{frames} 帧，约 {fps} fps，{delay} ms/帧）。": (
        "GIF exportiert ({width}×{height} px, {frames} Bilder, ca. {fps} fps, {delay} ms/Bild)."
    ),
    "已导出 GIF（{width}×{height} 像素，单帧）。": "GIF exportiert ({width}×{height} px, Einzelbild).",
    "已导出 MP4（{width}×{height} 像素，{frames} 帧，{fps} fps，约 {duration} 秒，CRF {crf}，{audio}）。": (
        "MP4 exportiert ({width}×{height} px, {frames} Bilder, {fps} fps, ca. {duration} s, CRF {crf}, {audio})."
    ),
    "已导出 MP4（{width}×{height} 像素，单帧，CRF {crf}，{audio}）。": (
        "MP4 exportiert ({width}×{height} px, Einzelbild, CRF {crf}, {audio})."
    ),
    "已导出独立 HTML（{cols}×{rows} 字符，{frames} 帧，可直接用浏览器打开）。": (
        "Eigenständiges HTML exportiert ({cols}×{rows} Zeichen, {frames} Bilder; im Browser öffnen)."
    ),
    "已导出 Shell 播放脚本（{cols}×{rows} 字符，{frames} 帧，约 {fps} fps）。运行：bash {name}": (
        "Shell-Wiedergabeskript exportiert ({cols}×{rows} Zeichen, {frames} Bilder, ca. {fps} fps). Start: bash {name}"
    ),
    "已导出 Python 播放脚本（{cols}×{rows} 字符，{frames} 帧，约 {fps} fps，{color}，{loop}，{mode}，{unique} 个不同帧）。运行：python {name}": (
        "Python-Wiedergabeskript exportiert ({cols}×{rows} Zeichen, {frames} Bilder, ca. {fps} fps, {color}, {loop}, {mode}, {unique} verschiedene Bilder). Start: python {name}"
    ),
    "含原声（AAC）": "mit Ton (AAC)",
    "无声": "stumm",
    "无色": "ohne Farbe",
    "播放一次": "einmal abspielen",
    "Tk 窗口": "Tk-Fenster",
    "终端": "Terminal",
    # ---- runtime: export notes ---------------------------------------------
    "静态图导出为单帧 GIF。": "Standbild als GIF mit einem Bild exportiert.",
    "未找到 FFmpeg，已使用 Pillow 合成 GIF。": "FFmpeg nicht gefunden; das GIF wurde mit Pillow erstellt.",
    "静态图导出为单帧 HTML 页面。": "Standbild als HTML-Seite mit einem Bild exportiert.",
    "静态图导出为单帧静音 MP4。": "Standbild als stummes MP4 mit einem Bild exportiert.",
    "已通过 FFmpeg 检测到音轨。": "Tonspur über FFmpeg erkannt.",
    "已通过 FFmpeg 确认输入没有音轨，输出为无声 MP4。": (
        "FFmpeg hat bestätigt, dass die Eingabe keinen Ton hat; die Ausgabe ist ein stummes MP4."
    ),
    "无法确认输入是否含音轨，输出为无声 MP4。": (
        "Ob die Eingabe Ton enthält, konnte nicht geklärt werden; die Ausgabe ist ein stummes MP4."
    ),
    "已按设置关闭“保留原声”，输出为无声 MP4。": (
        "„Originalton behalten“ ist ausgeschaltet; die Ausgabe ist ein stummes MP4."
    ),
    "输入没有音轨，输出为无声 MP4。": "Die Eingabe hat keine Tonspur; die Ausgabe ist ein stummes MP4.",
    "音画时长偏差约 {deviation} 秒（视频 {video} s / 音频 {audio} s），超过 {tolerance} 秒容差。": (
        "Bild/Ton weichen um ca. {deviation} s voneinander ab (Video {video} s / Ton {audio} s), mehr als die Toleranz von {tolerance} s."
    ),
    "静态图导出为单帧 Python 脚本（播放一次即结束，可加 --loop 循环）。": (
        "Standbild als Python-Skript mit einem Bild exportiert (läuft einmal; mit --loop wiederholen)."
    ),
    "已对重复帧去重：{ticks} 帧中仅 {unique} 个不同帧，脚本体积更小，播放时长不变。": (
        "Doppelte Bilder entfernt: nur {unique} verschiedene Bilder in {ticks} Takten; das Skript ist kleiner und läuft genauso lange."
    ),
    "Python 脚本只播放字符画面，不包含音频。": (
        "Das Python-Skript spielt nur die Zeichenanimation ab; es enthält keinen Ton."
    ),
    "默认在 Tk 窗口中播放（Esc 关闭、空格暂停、F11 全屏）；加 --term 可改用终端播放。": (
        "Läuft standardmäßig in einem Tk-Fenster (Esc schließt, Leertaste pausiert, F11 Vollbild); mit --term im Terminal."
    ),
    "静态图导出为单帧 Shell 动画（每 1 秒刷新一次）。": (
        "Standbild als Shell-Animation mit einem Bild exportiert (aktualisiert jede 1 s)."
    ),
    "部分帧延迟为 0 或过短，已按 100 ms/帧处理。": (
        "Einige Bildverzögerungen waren 0 oder zu kurz; sie wurden als 100 ms/Bild behandelt."
    ),
    "动画各帧延迟不一致（可变帧率），已按平均帧率 {fps} fps 处理。": (
        "Die Bildverzögerungen unterscheiden sich (variable Bildrate); verwendet wurde der Mittelwert von {fps} fps."
    ),
    "检测到可变帧率（VFR），已按平均帧率 {fps} fps 归一化输出。": (
        "Variable Bildrate (VFR) erkannt; die Ausgabe wurde auf den Mittelwert von {fps} fps normalisiert."
    ),
    "输入视频没有音轨，将正常转换为无声动画。": (
        "Das Eingabevideo hat keine Tonspur; es wird in eine stumme Animation umgewandelt."
    ),
    "未能读取输入帧率，已按 25 fps 估算。": "Die Eingabe-Bildrate war nicht lesbar; 25 fps wurden angenommen.",
    "OpenCV 后端不检测音轨；输出始终不保留音频。": (
        "Das OpenCV-Backend erkennt keinen Ton; die Ausgabe enthält nie Ton."
    ),
    "OpenCV 未能读取有效帧率，已按 25 fps 估算。": (
        "OpenCV konnte keine gültige Bildrate lesen; 25 fps wurden angenommen."
    ),
    "imageio 后端不检测音轨；输出始终不保留音频。": (
        "Das imageio-Backend erkennt keinen Ton; die Ausgabe enthält nie Ton."
    ),
    "视频约 {frame_count} 帧，超过帧数上限 {max_frames}，仅处理前 {max_frames} 帧。": (
        "Das Video hat ca. {frame_count} Bilder und überschreitet das Limit von {max_frames}; nur die ersten {max_frames} werden verarbeitet."
    ),
    "无法预估视频总帧数，最多处理 {max_frames} 帧。": (
        "Die Gesamtbildzahl war nicht schätzbar; es werden höchstens {max_frames} Bilder verarbeitet."
    ),
    "已裁剪：仅导出第 {start}–{end} 帧（共 {count} 帧）。": (
        "Zugeschnitten: nur die Bilder {start}–{end} ({count} Bilder) werden exportiert."
    ),
    "已裁剪：仅导出第 {start} 帧（共 1 帧）。": "Zugeschnitten: nur Bild {start} (1 Bild) wird exportiert.",
    # ---- runtime: progress stages ------------------------------------------
    "正在渲染帧": "Bilder werden gerendert",
    "正在合成音频（mux）": "Ton wird gemuxt (mux)",
    "正在渲染第 {count} 帧": "Bild {count} wird gerendert",
    "已渲染当前帧": "Aktuelles Bild gerendert",
    "正在合成 GIF 第 {count} 帧": "GIF-Bild {count} wird zusammengesetzt",
    "正在渲染 GIF 第 {count} 帧": "GIF-Bild {count} wird gerendert",
    "正在编码 HTML 第 {count} 帧": "HTML-Bild {count} wird kodiert",
    "正在生成 Shell 第 {count} 帧": "Shell-Bild {count} wird erzeugt",
    "正在生成 Python 脚本第 {count} 帧": "Python-Skript-Bild {count} wird erzeugt",
    "PNG 导出完成": "PNG-Export abgeschlossen",
    "JPEG 导出完成": "JPEG-Export abgeschlossen",
    # ---- runtime: validation / export errors --------------------------------
    "字符集必须是文本。": "Der Zeichensatz muss Text sein.",
    "字符集不能为空。": "Der Zeichensatz darf nicht leer sein.",
    "字符集过长（最多 {max_length} 个字符）。": (
        "Der Zeichensatz ist zu lang (höchstens {max_length} Zeichen)."
    ),
    "字符集不能包含换行、制表符或其他控制字符。": (
        "Der Zeichensatz darf keine Zeilenumbrüche, Tabulatoren oder anderen Steuerzeichen enthalten."
    ),
    "字符集不能全是空白字符。": "Der Zeichensatz darf nicht nur aus Leerzeichen bestehen.",
    "宽度必须在 {min_width}–{max_width} 之间。": "Die Breite muss zwischen {min_width} und {max_width} liegen.",
    "亮度参数无效。": "Ungültiger Helligkeitswert.",
    "对比度参数无效。": "Ungültiger Kontrastwert.",
    "JPEG 质量必须在 1–100 之间。": "Die JPEG-Qualität muss zwischen 1 und 100 liegen.",
    "帧数上限必须大于 0。": "Das Bildlimit muss größer als 0 sein.",
    "视频质量（CRF）参数无效。": "Ungültiger Wert für die Videoqualität (CRF).",
    "视频质量（CRF）必须在 {min_crf}–{max_crf} 之间。": (
        "Die Videoqualität (CRF) muss zwischen {min_crf} und {max_crf} liegen."
    ),
    "裁剪起始帧无效。": "Ungültiges Startbild für den Zuschnitt.",
    "裁剪结束帧无效。": "Ungültiges Endbild für den Zuschnitt.",
    "导出路径不能为空。": "Der Exportpfad darf nicht leer sein.",
    "导出路径是一个文件夹，请指定完整的文件名。": (
        "Der Exportpfad ist ein Ordner; bitte einen vollständigen Dateinamen angeben."
    ),
    "无法创建导出目录：{detail}": "Exportordner kann nicht erstellt werden: {detail}",
    "无法在目标目录创建临时文件：{detail}": (
        "Im Zielordner kann keine temporäre Datei erstellt werden: {detail}"
    ),
    "无法写入输出文件：{detail}": "Ausgabedatei kann nicht geschrieben werden: {detail}",
    "不支持的输出格式：{format_name}": "Nicht unterstütztes Ausgabeformat: {format_name}",
    "转换已取消。": "Konvertierung abgebrochen.",
    "无法读取图片：{detail}": "Bild kann nicht gelesen werden: {detail}",
    "未找到 FFmpeg / ffprobe，无法探测媒体流信息。": (
        "FFmpeg / ffprobe nicht gefunden; Medienströme können nicht analysiert werden."
    ),
    "未找到 FFmpeg，无法导出 MP4。请安装 FFmpeg 并加入 PATH，或执行 pip install imageio-ffmpeg 后重试。": (
        "FFmpeg nicht gefunden; MP4 kann nicht exportiert werden. FFmpeg installieren und zum PATH hinzufügen oder pip install imageio-ffmpeg ausführen und erneut versuchen."
    ),
    "无法打开视频文件。已尝试的后端 → {detail}": "Videodatei kann nicht geöffnet werden. Versuchte Backends → {detail}",
    "FFmpeg 解码失败：{detail}": "FFmpeg-Dekodierung fehlgeschlagen: {detail}",
    "FFmpeg 未解码出任何视频帧。": "FFmpeg hat keine Videobilder dekodiert.",
    "未安装 OpenCV（opencv-python）。": "OpenCV (opencv-python) ist nicht installiert.",
    "未安装 imageio。": "imageio ist nicht installiert.",
    "未知的视频后端：{backend}": "Unbekanntes Video-Backend: {backend}",
    "没有可用后端": "kein Backend verfügbar",
    "ffmpeg：未找到可执行文件（可运行 pip install imageio-ffmpeg）": (
        "ffmpeg: ausführbare Datei nicht gefunden (ggf. pip install imageio-ffmpeg)"
    ),
    "无法读取动画：{detail}": "Animation kann nicht gelesen werden: {detail}",
    "未能从输入中生成任何 ASCII 帧。": "Aus der Eingabe konnten keine ASCII-Bilder erzeugt werden.",
    "未找到 FFmpeg，无法合成 GIF。": "FFmpeg nicht gefunden; GIF kann nicht erstellt werden.",
    "FFmpeg 合成 GIF 失败：{detail}": "FFmpeg konnte das GIF nicht erstellen: {detail}",
    "GIF 导出失败：没有生成任何帧。": "GIF-Export fehlgeschlagen: keine Bilder erzeugt.",
    "HTML 导出失败：没有生成任何帧。": "HTML-Export fehlgeschlagen: keine Bilder erzeugt.",
    "MP4 导出失败：没有渲染出任何帧。{detail}": "MP4-Export fehlgeschlagen: keine Bilder gerendert. {detail}",
    "FFmpeg 编码 MP4 失败：{detail}": "FFmpeg konnte das MP4 nicht kodieren: {detail}",
    "FFmpeg 编码 MP4 失败：未生成有效的视频文件。": (
        "FFmpeg konnte das MP4 nicht kodieren: keine gültige Videodatei erzeugt."
    ),
    "音频 mux 失败：{detail}": "Audio-Mux fehlgeschlagen: {detail}",
    "音频 mux 失败：未生成有效的输出文件。": "Audio-Mux fehlgeschlagen: keine gültige Ausgabedatei erzeugt.",
    "音频 mux 失败：输出文件不包含音频流。": "Audio-Mux fehlgeschlagen: die Ausgabedatei enthält keinen Ton.",
    "FFmpeg 处理超时，已终止。": "FFmpeg hat das Zeitlimit überschritten und wurde beendet.",
    "Python 脚本导出失败：没有生成任何帧。": "Python-Skript-Export fehlgeschlagen: keine Bilder erzeugt.",
    "Shell 导出失败：没有生成任何帧。": "Shell-Export fehlgeschlagen: keine Bilder erzeugt.",
    "已指定使用 FFmpeg 合成 GIF，但未找到 FFmpeg。请安装 FFmpeg 或 imageio-ffmpeg，或移除 ASCII_ANIMATION_GIF_WRITER=ffmpeg。": (
        "FFmpeg wurde für die GIF-Erstellung verlangt, ist aber nicht vorhanden. FFmpeg oder imageio-ffmpeg installieren oder ASCII_ANIMATION_GIF_WRITER=ffmpeg entfernen."
    ),
    "图片只有一帧，不是动画。": "Das Bild hat nur ein Einzelbild und ist keine Animation.",
    "Pillow 无法打开动画：{detail}": "Pillow kann die Animation nicht öffnen: {detail}",
    "Pillow 未能从动画中解码任何帧。": "Pillow hat keine Bilder aus der Animation dekodiert.",
    "OpenCV 无法打开该视频文件。": "OpenCV kann diese Videodatei nicht öffnen.",
    "imageio 无法打开视频：{detail}": "imageio kann das Video nicht öffnen: {detail}",
    "文件中没有视频流。": "Die Datei enthält keinen Videostrom.",
    "无法获取视频分辨率。": "Die Videoauflösung ist nicht ermittelbar.",
    "ffprobe 探测失败：{detail}": "ffprobe fehlgeschlagen: {detail}",
    "ffprobe 输出无法解析：{detail}": "ffprobe-Ausgabe nicht auswertbar: {detail}",
    "无法识别视频流：{detail}": "Videostrom nicht erkennbar: {detail}",
    "无法从 FFmpeg 输出解析视频分辨率。": "Die Videoauflösung lässt sich nicht aus der FFmpeg-Ausgabe lesen.",
    "无法识别媒体流：{detail}": "Medienstrom nicht erkennbar: {detail}",
    "imageio 无法读取视频分辨率。": "imageio kann die Videoauflösung nicht lesen.",
    "OpenCV 无法读取视频分辨率。": "OpenCV kann die Videoauflösung nicht lesen.",
    "OpenCV 未能从视频中解码任何帧。": "OpenCV hat keine Bilder aus dem Video dekodiert.",
    "imageio 未能从视频中解码任何帧。": "imageio hat keine Bilder aus dem Video dekodiert.",
    "未能解码第 {index} 帧。": "Bild {index} konnte nicht dekodiert werden.",
    "无法解码第 {index} 帧：{detail}": "Bild {index} kann nicht dekodiert werden: {detail}",    "擦除": "Löschen",
    "框选清除": "Bereich löschen",
    "取色清除": "Farbe löschen",
    "撤销": "Rückgängig",
    "清空": "Alle löschen",
    "加载文件后可在预览上框选区域或取色，把不需要的部分变成黑色空格": "Datei laden, dann in der Vorschau einen Bereich auswählen oder eine Farbe aufnehmen und Unerwünschtes in schwarze Leerzeichen umwandeln",
    "框选清除：在预览上拖动框选；取色清除：在预览上点击颜色。清除只作用于所选区域或颜色，可随时撤销。": "Bereich löschen: in der Vorschau ein Rechteck aufziehen; Farbe löschen: in der Vorschau auf eine Farbe klicken. Nur der gewählte Bereich bzw. die Farbe wird gelöscht, jederzeit rückgängig machbar.",
    "已手动清除 {rects} 个区域、{colors} 种颜色：预览、时间线与导出同步生效，原文件不会被修改。": "Manuell gelöscht: {rects} Bereich(e), {colors} Farbe(n) – wirkt auf Vorschau, Zeitleiste und Export; die Quelldatei wird nie verändert.",
    "框选清除：在预览画面上按住并拖动选择要清除的区域（Esc 取消）。": "Bereich löschen: in der Vorschau gedrückt halten und ziehen, um den zu löschenden Bereich zu wählen (Esc zum Abbrechen).",
    "取色清除：在预览画面上点击要清除的颜色，所有相近颜色的字符格会一起清除（Esc 取消）。": "Farbe löschen: in der Vorschau auf die zu löschende Farbe klicken; alle Zellen dieser Farbfamilie werden zusammen gelöscht (Esc zum Abbrechen).",
    "已退出手动清除模式。": "Manueller Löschmodus beendet.",
    "已取消手动清除工具。": "Manuelles Löschwerkzeug abgebrochen.",
    "已清除框选区域：第 {r0}–{r1} 行、第 {c0}–{c1} 列（共 {cells} 格），仅这些格子变为黑色空格。": "Bereich gelöscht: Zeilen {r0}–{r1}, Spalten {c0}–{c1} ({cells} Zellen); nur diese Zellen werden zu schwarzen Leerzeichen.",
    "已清除颜色 rgb({r},{g},{b})：画面中 {count} 个相近颜色的字符格一起变为黑色空格。": "Farbe gelöscht rgb({r},{g},{b}): {count} Zellen dieser Farbfamilie werden zu schwarzen Leerzeichen.",
    "该颜色已在清除列表中：rgb({r},{g},{b})，无需重复添加。": "Diese Farbe steht bereits in der Löschliste: rgb({r},{g},{b}) – kein erneutes Hinzufügen nötig.",
    "已撤销上一次手动清除，画面已恢复该部分。": "Letztes manuelles Löschen rückgängig gemacht; dieser Bildbereich ist wiederhergestellt.",
    "没有可撤销的手动清除。": "Nichts rückgängig zu machen.",
    "已清空全部手动清除，画面恢复为自动处理结果。": "Alle manuellen Löschungen entfernt; das Bild entspricht wieder dem automatischen Ergebnis.",
    "没有手动清除可清空。": "Es gibt keine manuellen Löschungen zum Entfernen.",
    # ---- input size limit ---------------------------------------------------
    "单个文件最大 {mb} MB。": "Maximale Dateigröße: {mb} MB.",
    "文件过大：{name} 为 {size} MB，超过最大允许的 {limit} MB。": "Datei zu groß: {name} ist {size} MB groß und überschreitet das Limit von {limit} MB.",
}
