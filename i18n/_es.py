"""Catálogo en español.  Las claves son las cadenas originales en chino."""

MESSAGES = {
    # ---- header / general -------------------------------------------------
    "语言": "Idioma",
    "退出": "Salir",
    "图片 / 视频 → 字符动画  ·  高清位图 · GIF · MP4 · HTML · Shell · Python": (
        "Imagen / vídeo → animación ASCII  ·  mapa HD · GIF · MP4 · HTML · Shell · Python"
    ),
    "{w}×{h} 屏幕": "Pantalla {w}×{h}",
    # ---- initial state ----------------------------------------------------
    "尚未选择文件。支持 PNG / JPG / JPEG / WEBP / BMP / GIF 与 MP4 / MKV / AVI / MOV / WebM。": (
        "Aún no hay archivo seleccionado. Admite PNG / JPG / JPEG / WEBP / BMP / GIF y MP4 / MKV / AVI / MOV / WebM."
    ),
    "{n} 列": "{n} columnas",
    "未加载": "Sin cargar",
    "就绪 · 请选择图片或视频文件": "Listo · elige una imagen o un vídeo",
    "帧 {index} / {total}": "Fotograma {index} / {total}",
    "预计文件大小：加载输入文件后可用": "Tamaño estimado: disponible al cargar un archivo",
    "加载输入文件后检测四周是否有大范围同色背景": (
        "Carga un archivo para detectar un fondo uniforme en los bordes"
    ),
    "等待转换": "Esperando para convertir",
    # ---- cards / labels ---------------------------------------------------
    "输入文件": "Archivo de entrada",
    "选择文件": "Elegir archivo",
    "字符集": "Juego de caracteres",
    "字符由密到疏排列，默认 @%#*+=-:.；越亮的像素匹配墨迹越密的字符（按字形实测覆盖率）。": (
        "Ordenados de densos a dispersos; por defecto @%#*+=-:. Los píxeles más claros reciben glifos más densos según su cobertura de tinta medida."
    ),
    "画面调节": "Ajustes",
    "亮度": "Brillo",
    "对比度": "Contraste",
    "宽度（字符列数）": "Ancho (columnas)",
    "色彩": "Color",
    "彩色": "Color",
    "黑白": "Mono",
    "字形取原图颜色": "Colores originales",
    "白字黑底 · 仅靠密度": "Blanco sobre negro",
    "背景": "Fondo",
    "移除背景": "Quitar fondo",
    "导出": "Exportar",
    "输出格式": "Formato de salida",
    "JPEG 质量": "Calidad JPEG",
    "保留原声": "Conservar audio original",
    "视频质量（CRF）": "Calidad de vídeo (CRF)",
    "H.264 / yuv420p + AAC；CRF 越小画质越高、体积越大。": (
        "H.264 / yuv420p + AAC; un CRF menor da más calidad y un archivo más grande."
    ),
    "彩色输出": "Salida en color",
    "循环播放": "Reproducir en bucle",
    "窗口播放（Tk）": "Reproducir en ventana Tk",
    "--term 终端播放": "--term: terminal",
    "导出路径": "Ruta de exportación",
    "浏览": "Examinar",
    "开始转换": "Iniciar conversión",
    "转换中…": "Convirtiendo…",
    "取消": "Cancelar",
    "实时预览": "Vista previa en vivo",
    "预览缩放": "Zoom de la vista previa",
    "适应窗口": "Ajustar a la ventana",
    "时间线 · 选帧与裁剪": "Línea de tiempo · fotogramas y recorte",
    "▶ 播放所选": "▶ Reproducir selección",
    "⏸ 暂停": "⏸ Pausa",
    "设为入点  I": "Marcar inicio  I",
    "设为出点  O": "Marcar fin  O",
    "仅当前帧": "Solo fotograma actual",
    "重置范围": "Restablecer rango",
    "拖动胶片条选帧 · 拖动两端手柄裁剪范围 · ←/→ 逐帧（Shift 跳 10 帧）· 空格播放 · I / O 设入点 / 出点 · R 重置": (
        "Arrastra la tira para elegir fotograma · arrastra los tiradores para recortar · ←/→ fotograma a fotograma (Mayús: 10) · Espacio: reproducir · I / O: inicio / fin · R: restablecer"
    ),
    # ---- format hints -----------------------------------------------------
    ".png · 高清位图（当前帧）": ".png · mapa HD (fotograma actual)",
    ".jpg · 有损位图（当前帧）": ".jpg · mapa con pérdida (fotograma actual)",
    ".gif · 循环动画": ".gif · animación en bucle",
    ".html · 独立网页": ".html · página web independiente",
    ".sh · 终端播放脚本": ".sh · script de reproducción en terminal",
    ".mp4 · H.264 视频（可保留原声）": ".mp4 · vídeo H.264 (audio opcional)",
    ".py · 独立 Python 播放脚本": ".py · reproductor Python independiente",
    # ---- status messages --------------------------------------------------
    "输出格式：{fmt}（{ext}）": "Formato de salida: {fmt} ({ext})",
    "MP4 将保留原声（音频编码为 AAC）。": "El MP4 conservará el audio original (codificado en AAC).",
    "已关闭“保留原声”，MP4 将输出无声视频。": "«Conservar audio original» desactivado: el MP4 será silencioso.",
    "MP4 视频质量：CRF {crf}（越小画质越高、文件越大）。": (
        "Calidad de vídeo MP4: CRF {crf} (menor = más calidad y archivo más grande)."
    ),
    "Python 脚本默认输出 24 位彩色字符（窗口与终端均生效，运行时可用 --no-color 关闭）。": (
        "El script Python muestra color de 24 bits por defecto (ventana y terminal; usa --no-color al ejecutarlo para desactivarlo)."
    ),
    "已关闭“彩色输出”：Python 脚本默认只输出无色字符（运行时可用 --color 开启）。": (
        "«Salida en color» desactivado: el script Python muestra caracteres sin color por defecto (usa --color al ejecutarlo para activarlo)."
    ),
    "Python 脚本默认循环播放（运行时可用 --once 只播放一次）。": (
        "El script Python se repite en bucle por defecto (usa --once al ejecutarlo para reproducir una vez)."
    ),
    "Python 脚本默认播放一次（运行时可用 --loop 循环播放）。": (
        "El script Python se reproduce una vez por defecto (usa --loop al ejecutarlo para repetir)."
    ),
    "Python 脚本默认弹出 Tk 窗口播放（Esc 关闭、空格暂停、F11 全屏）；运行时可用 --term 改用终端。": (
        "El script Python abre una ventana Tk por defecto (Esc cierra, Espacio pausa, F11 pantalla completa); usa --term al ejecutarlo para la terminal."
    ),
    "已关闭“窗口播放”：Python 脚本默认在终端播放（运行时可用 --window 打开 Tk 窗口）。": (
        "«Reproducir en ventana Tk» desactivado: el script Python se reproduce en la terminal por defecto (usa --window al ejecutarlo para abrir una ventana Tk)."
    ),
    "已切换为黑白输出：所有字形为白色，明暗只由字符密度表现（适合经典字符画）。": (
        "Cambiado a monocromo: todos los glifos son blancos y los tonos dependen solo de la densidad (arte ASCII clásico)."
    ),
    "已切换为彩色输出：字形颜色取原图像素颜色。": (
        "Cambiado a color: los glifos usan el color de los píxeles originales."
    ),
    "已关闭背景移除：保留原始背景（以字符形式显示）。": (
        "Eliminación de fondo desactivada: se conserva el fondo original (mostrado como caracteres)."
    ),
    "已开启背景移除：与四周背景色相近的区域替换为黑色空格，只保留主体字符。": (
        "Eliminación de fondo activada: las zonas cercanas al color del borde se sustituyen por espacios negros; solo queda el sujeto."
    ),
    "未检测到四周同色背景（边缘颜色不统一，保持原样）": (
        "No se detecta un fondo uniforme en los bordes (se deja tal cual)"
    ),
    "渐变/纹理背景": "fondo degradado/texturizado",
    "纯色背景": "fondo de color liso",
    "检测到{kind} rgb({r},{g},{b})（占边缘 {percent}%），已替换为黑色空格": (
        "Detectado {kind} rgb({r},{g},{b}) ({percent}% del borde): sustituido por espacios negros"
    ),
    "检测到{kind} rgb({r},{g},{b})（占边缘 {percent}%），当前未移除": (
        "Detectado {kind} rgb({r},{g},{b}) ({percent}% del borde): no se elimina"
    ),
    "预计文件大小：暂无法估算": "Tamaño estimado: no disponible",
    "预计文件大小：约 {size}（{frames} 帧，按当前预览帧估算；重复帧去重后可能更小）": (
        "Tamaño estimado: unos {size} ({frames} fotogramas, estimado con el fotograma de vista previa; al quitar duplicados puede ser menor)"
    ),
    "加载输入文件后可用": "Disponible al cargar un archivo",
    "静态图片无音轨，输出无声 MP4": "Imagen fija sin audio; MP4 silencioso",
    "输入无音轨，已禁用（输出无声 MP4）": "Sin pista de audio; desactivado (MP4 silencioso)",
    "检测到音轨，保留原声": "Audio detectado; se conserva el original",
    "已关闭：输出无声 MP4": "Desactivado: MP4 silencioso",
    "音轨未知，导出时由 FFmpeg 检测": "Audio desconocido; FFmpeg lo comprobará al exportar",
    # ---- dialogs / file loading -------------------------------------------
    "选择导出路径": "Elegir ruta de exportación",
    "{fmt} 文件": "Archivo {fmt}",
    "所有文件": "Todos los archivos",
    "导出路径已设置为：{path}": "Ruta de exportación establecida en: {path}",
    "选择图片或视频文件": "Elige una imagen o un vídeo",
    "所有支持的格式": "Todos los formatos admitidos",
    "图片 (PNG / JPG / JPEG / WEBP / BMP / GIF)": "Imágenes (PNG / JPG / JPEG / WEBP / BMP / GIF)",
    "视频 (MP4 / MKV / AVI / MOV / WebM)": "Vídeos (MP4 / MKV / AVI / MOV / WebM)",
    "无法打开文件": "No se puede abrir el archivo",
    "参数无效": "Ajustes no válidos",
    "正在读取 {name} …": "Leyendo {name} …",
    "打开失败：{detail}": "Error al abrir: {detail}",
    "已加载 {name} · 后端 {backend}": "{name} cargado · motor {backend}",
    "视频质量（CRF）必须是整数。": "La calidad de vídeo (CRF) debe ser un número entero.",
    "预览失败：{detail}": "Error en la vista previa: {detail}",
    "预览已更新 · {cols}×{rows} 字符": "Vista previa actualizada · {cols}×{rows} caracteres",
    # ---- placeholder ------------------------------------------------------
    "从左侧选择图片或视频文件开始预览\n\n": "Elige una imagen o un vídeo a la izquierda para empezar la vista previa\n\n",
    "图片：PNG / JPG / JPEG / WEBP / BMP / GIF\n": "Imágenes: PNG / JPG / JPEG / WEBP / BMP / GIF\n",
    "视频：MP4 / MKV / AVI / MOV / WebM\n\n": "Vídeos: MP4 / MKV / AVI / MOV / WebM\n\n",
    "调整字符集、亮度、对比度与宽度，预览会实时刷新。\n": (
        "Ajusta el juego de caracteres, el brillo, el contraste y el ancho; la vista previa se actualiza en vivo.\n"
    ),
    "全屏显示中：Esc 停止预览播放，Alt+F4 或右上角“退出”关闭程序。\n": (
        "Pantalla completa: Esc detiene la reproducción; Alt+F4 o «Salir» (arriba a la derecha) cierra la aplicación.\n"
    ),
    # ---- file info --------------------------------------------------------
    "静态图片 · Pillow 读取": "Imagen fija · leída con Pillow",
    "约 {n} 帧": "unos {n} fotogramas",
    "帧数未知": "número de fotogramas desconocido",
    "（超过上限，仅处理前 {n} 帧）": " (supera el límite; solo se procesan los primeros {n} fotogramas)",
    "有音轨（MP4 可保留原声）": "con audio (el MP4 puede conservarlo)",
    "无音轨": "sin audio",
    "音轨未知（MP4 导出时由 FFmpeg 检测）": "audio desconocido (FFmpeg lo comprueba al exportar MP4)",
    "时长未知": "duración desconocida",
    "后端：{backend} · {audio}": "Motor: {backend} · {audio}",
    "提示：{note}": "Aviso: {note}",
    "Pillow 动画": "Animación de Pillow",
    # ---- timeline / preview meta -----------------------------------------
    "第 {frame} 帧": "Fotograma {frame}",
    "预览缩放：{value}（实际 {percent}% · 仅影响显示，不改变字符宽度 {columns} 列）。": (
        "Zoom de la vista previa: {value} (real {percent}% · solo afecta a la visualización; el ancho sigue en {columns} columnas)."
    ),
    "末尾有无法解码的帧，时间线已修正为 {n} 帧。": (
        "Los últimos fotogramas no se pudieron decodificar; la línea de tiempo se corrigió a {n} fotogramas."
    ),
    "{cols} × {rows} 字符 · 第 {index} / {total} 帧 · {colour}": (
        "{cols} × {rows} caracteres · fotograma {index} / {total} · {colour}"
    ),
    "{cols} × {rows} 字符 · 第 1 帧 · {colour}": "{cols} × {rows} caracteres · fotograma 1 · {colour}",
    "第 {index} / {total} 帧 · {time}": "Fotograma {index} / {total} · {time}",
    "仅第 {n} 帧": "Solo el fotograma {n}",
    "已选 第 {start}–{end} 帧 · {count} 帧 · {seconds} s": (
        "Seleccionados fotogramas {start}–{end} · {count} fotogramas · {seconds} s"
    ),
    "已选 第 {start}–{end} 帧 · {count} 帧": "Seleccionados fotogramas {start}–{end} · {count} fotogramas",
    "已选择单帧：第 {n} 帧（PNG / JPEG 导出该帧；动画格式只含 1 帧）。": (
        "Fotograma único seleccionado: {n} (PNG / JPEG exportan este fotograma; los formatos de animación contienen 1 fotograma)."
    ),
    "已选择第 {start}–{end} 帧（共 {count} 帧，约 {seconds} 秒）；导出只使用该范围。": (
        "Seleccionados los fotogramas {start}–{end} ({count} fotogramas, unos {seconds} s); la exportación usa solo este rango."
    ),
    "已选择第 {start}–{end} 帧（共 {count} 帧）；导出只使用该范围。": (
        "Seleccionados los fotogramas {start}–{end} ({count} fotogramas); la exportación usa solo este rango."
    ),
    "已定位到第 {index} / {total} 帧（{time}）。": "Situado en el fotograma {index} / {total} ({time}).",
    "已暂停预览播放。": "Reproducción de la vista previa en pausa.",
    "正在预览所选范围：第 {start}–{end} 帧（{count} 帧，{fps} fps，循环播放；空格 / Esc 停止）。": (
        "Vista previa de la selección: fotogramas {start}–{end} ({count} fotogramas, {fps} fps, en bucle; Espacio / Esc para detener)."
    ),
    "已停止预览播放。": "Reproducción de la vista previa detenida.",
    # ---- export flow ------------------------------------------------------
    "尚未选择文件": "Ningún archivo seleccionado",
    "请先选择一个图片或视频文件。": "Elige primero una imagen o un vídeo.",
    "输出格式无效": "Formato de salida no válido",
    "不支持的输出格式：{fmt}": "Formato de salida no admitido: {fmt}",
    "导出路径无效": "Ruta de exportación no válida",
    "超长视频提示": "Vídeo demasiado largo",
    "检测到视频约 {frames} 帧，超过帧数上限 {max} 帧。\n\n本次只转换前 {max} 帧，是否继续？": (
        "El vídeo tiene unos {frames} fotogramas y supera el límite de {max}.\n\nSolo se convertirán los primeros {max} fotogramas. ¿Continuar?"
    ),
    "已取消：超长视频未确认。": "Cancelado: vídeo largo sin confirmar.",
    "准备中…": "Preparando…",
    "开始转换：{fmt} → {name}": "Iniciando conversión: {fmt} → {name}",
    "正在分析输入…": "Analizando la entrada…",
    "正在转换：{stage}": "Convirtiendo: {stage}",
    "{stage} · {current} / {total}": "{stage} · {current} / {total}",
    "{stage} · 已处理 {current} 帧": "{stage} · {current} fotogramas procesados",
    "完成 · {frames} 帧 · {size}": "Hecho · {frames} fotogramas · {size}",
    "{message} 已保存到 {path}": "{message} Guardado en {path}",
    "输出：{path}": "Salida: {path}",
    "大小：{size}": "Tamaño: {size}",
    "帧数：{frames}": "Fotogramas: {frames}",
    "耗时：{seconds} 秒": "Tiempo: {seconds} s",
    "转换完成": "Conversión completada",
    "已取消": "Cancelado",
    "转换已取消，未写入输出文件。": "Conversión cancelada; no se escribió ningún archivo.",
    "转换失败": "Error de conversión",
    "转换失败：{message}": "Error de conversión: {message}",
    "正在取消…": "Cancelando…",
    "正在取消转换…": "Cancelando la conversión…",
    # ---- runtime: export results -------------------------------------------
    "已导出高清 PNG（{width}×{height} 像素）。": "PNG HD exportado ({width}×{height} px).",
    "已导出 JPEG（{width}×{height} 像素，质量 {quality}）。": (
        "JPEG exportado ({width}×{height} px, calidad {quality})."
    ),
    "已导出 GIF（{width}×{height} 像素，{frames} 帧，约 {fps} fps，{delay} ms/帧）。": (
        "GIF exportado ({width}×{height} px, {frames} fotogramas, unos {fps} fps, {delay} ms/fotograma)."
    ),
    "已导出 GIF（{width}×{height} 像素，单帧）。": "GIF exportado ({width}×{height} px, fotograma único).",
    "已导出 MP4（{width}×{height} 像素，{frames} 帧，{fps} fps，约 {duration} 秒，CRF {crf}，{audio}）。": (
        "MP4 exportado ({width}×{height} px, {frames} fotogramas, {fps} fps, unos {duration} s, CRF {crf}, {audio})."
    ),
    "已导出 MP4（{width}×{height} 像素，单帧，CRF {crf}，{audio}）。": (
        "MP4 exportado ({width}×{height} px, fotograma único, CRF {crf}, {audio})."
    ),
    "已导出独立 HTML（{cols}×{rows} 字符，{frames} 帧，可直接用浏览器打开）。": (
        "HTML independiente exportado ({cols}×{rows} caracteres, {frames} fotogramas; ábrelo en el navegador)."
    ),
    "已导出 Shell 播放脚本（{cols}×{rows} 字符，{frames} 帧，约 {fps} fps）。运行：bash {name}": (
        "Script Shell exportado ({cols}×{rows} caracteres, {frames} fotogramas, unos {fps} fps). Ejecuta: bash {name}"
    ),
    "已导出 Python 播放脚本（{cols}×{rows} 字符，{frames} 帧，约 {fps} fps，{color}，{loop}，{mode}，{unique} 个不同帧）。运行：python {name}": (
        "Script Python exportado ({cols}×{rows} caracteres, {frames} fotogramas, unos {fps} fps, {color}, {loop}, {mode}, {unique} fotogramas distintos). Ejecuta: python {name}"
    ),
    "含原声（AAC）": "con audio (AAC)",
    "无声": "silencioso",
    "无色": "sin color",
    "播放一次": "una vez",
    "Tk 窗口": "ventana Tk",
    "终端": "terminal",
    # ---- runtime: export notes ---------------------------------------------
    "静态图导出为单帧 GIF。": "Imagen fija exportada como GIF de un fotograma.",
    "未找到 FFmpeg，已使用 Pillow 合成 GIF。": "No se encontró FFmpeg; el GIF se creó con Pillow.",
    "静态图导出为单帧 HTML 页面。": "Imagen fija exportada como página HTML de un fotograma.",
    "静态图导出为单帧静音 MP4。": "Imagen fija exportada como MP4 silencioso de un fotograma.",
    "已通过 FFmpeg 检测到音轨。": "Pista de audio detectada con FFmpeg.",
    "已通过 FFmpeg 确认输入没有音轨，输出为无声 MP4。": (
        "FFmpeg confirmó que la entrada no tiene audio; la salida es un MP4 silencioso."
    ),
    "无法确认输入是否含音轨，输出为无声 MP4。": (
        "No se pudo confirmar si la entrada tiene audio; la salida es un MP4 silencioso."
    ),
    "已按设置关闭“保留原声”，输出为无声 MP4。": (
        "«Conservar audio original» está desactivado; la salida es un MP4 silencioso."
    ),
    "输入没有音轨，输出为无声 MP4。": "La entrada no tiene pista de audio; la salida es un MP4 silencioso.",
    "音画时长偏差约 {deviation} 秒（视频 {video} s / 音频 {audio} s），超过 {tolerance} 秒容差。": (
        "La duración de audio y vídeo difiere unos {deviation} s (vídeo {video} s / audio {audio} s), por encima de la tolerancia de {tolerance} s."
    ),
    "静态图导出为单帧 Python 脚本（播放一次即结束，可加 --loop 循环）。": (
        "Imagen fija exportada como script Python de un fotograma (se reproduce una vez; añade --loop para repetir)."
    ),
    "已对重复帧去重：{ticks} 帧中仅 {unique} 个不同帧，脚本体积更小，播放时长不变。": (
        "Fotogramas duplicados eliminados: solo {unique} fotogramas distintos en {ticks} marcas; el script es más pequeño y dura lo mismo."
    ),
    "Python 脚本只播放字符画面，不包含音频。": "El script Python solo reproduce la animación de caracteres; no incluye audio.",
    "默认在 Tk 窗口中播放（Esc 关闭、空格暂停、F11 全屏）；加 --term 可改用终端播放。": (
        "Se reproduce en una ventana Tk por defecto (Esc cierra, Espacio pausa, F11 pantalla completa); añade --term para usar la terminal."
    ),
    "静态图导出为单帧 Shell 动画（每 1 秒刷新一次）。": (
        "Imagen fija exportada como animación Shell de un fotograma (se refresca cada 1 s)."
    ),
    "部分帧延迟为 0 或过短，已按 100 ms/帧处理。": (
        "Algunos retrasos de fotograma eran 0 o demasiado cortos; se trataron como 100 ms/fotograma."
    ),
    "动画各帧延迟不一致（可变帧率），已按平均帧率 {fps} fps 处理。": (
        "Los retrasos de los fotogramas varían (frecuencia variable); se usó la media de {fps} fps."
    ),
    "检测到可变帧率（VFR），已按平均帧率 {fps} fps 归一化输出。": (
        "Frecuencia de imágenes variable (VFR) detectada; la salida se normalizó a la media de {fps} fps."
    ),
    "输入视频没有音轨，将正常转换为无声动画。": (
        "El vídeo de entrada no tiene pista de audio; se convertirá en una animación silenciosa."
    ),
    "未能读取输入帧率，已按 25 fps 估算。": "No se pudo leer la frecuencia de entrada; se supusieron 25 fps.",
    "OpenCV 后端不检测音轨；输出始终不保留音频。": (
        "El motor OpenCV no detecta audio; la salida nunca conserva audio."
    ),
    "OpenCV 未能读取有效帧率，已按 25 fps 估算。": (
        "OpenCV no pudo leer una frecuencia válida; se supusieron 25 fps."
    ),
    "imageio 后端不检测音轨；输出始终不保留音频。": (
        "El motor imageio no detecta audio; la salida nunca conserva audio."
    ),
    "视频约 {frame_count} 帧，超过帧数上限 {max_frames}，仅处理前 {max_frames} 帧。": (
        "El vídeo tiene unos {frame_count} fotogramas y supera el límite de {max_frames}; solo se procesan los primeros {max_frames}."
    ),
    "无法预估视频总帧数，最多处理 {max_frames} 帧。": (
        "No se pudo estimar el total de fotogramas; se procesarán como máximo {max_frames}."
    ),
    "已裁剪：仅导出第 {start}–{end} 帧（共 {count} 帧）。": (
        "Recortado: solo se exportan los fotogramas {start}–{end} ({count} fotogramas)."
    ),
    "已裁剪：仅导出第 {start} 帧（共 1 帧）。": "Recortado: solo se exporta el fotograma {start} (1 fotograma).",
    # ---- runtime: progress stages ------------------------------------------
    "正在渲染帧": "Renderizando fotogramas",
    "正在合成音频（mux）": "Mezclando audio (mux)",
    "正在渲染第 {count} 帧": "Renderizando fotograma {count}",
    "已渲染当前帧": "Fotograma actual renderizado",
    "正在合成 GIF 第 {count} 帧": "Componiendo fotograma GIF {count}",
    "正在渲染 GIF 第 {count} 帧": "Renderizando fotograma GIF {count}",
    "正在编码 HTML 第 {count} 帧": "Codificando fotograma HTML {count}",
    "正在生成 Shell 第 {count} 帧": "Generando fotograma Shell {count}",
    "正在生成 Python 脚本第 {count} 帧": "Generando fotograma del script Python {count}",
    "PNG 导出完成": "Exportación PNG completada",
    "JPEG 导出完成": "Exportación JPEG completada",
    # ---- runtime: validation / export errors --------------------------------
    "字符集必须是文本。": "El juego de caracteres debe ser texto.",
    "字符集不能为空。": "El juego de caracteres no puede estar vacío.",
    "字符集过长（最多 {max_length} 个字符）。": (
        "El juego de caracteres es demasiado largo (máximo {max_length} caracteres)."
    ),
    "字符集不能包含换行、制表符或其他控制字符。": (
        "El juego de caracteres no puede contener saltos de línea, tabuladores ni otros caracteres de control."
    ),
    "字符集不能全是空白字符。": "El juego de caracteres no puede ser solo espacios en blanco.",
    "宽度必须在 {min_width}–{max_width} 之间。": "El ancho debe estar entre {min_width} y {max_width}.",
    "亮度参数无效。": "Valor de brillo no válido.",
    "对比度参数无效。": "Valor de contraste no válido.",
    "JPEG 质量必须在 1–100 之间。": "La calidad JPEG debe estar entre 1 y 100.",
    "帧数上限必须大于 0。": "El límite de fotogramas debe ser mayor que 0.",
    "视频质量（CRF）参数无效。": "Valor de calidad de vídeo (CRF) no válido.",
    "视频质量（CRF）必须在 {min_crf}–{max_crf} 之间。": (
        "La calidad de vídeo (CRF) debe estar entre {min_crf} y {max_crf}."
    ),
    "裁剪起始帧无效。": "Fotograma inicial de recorte no válido.",
    "裁剪结束帧无效。": "Fotograma final de recorte no válido.",
    "导出路径不能为空。": "La ruta de exportación no puede estar vacía.",
    "导出路径是一个文件夹，请指定完整的文件名。": (
        "La ruta de exportación es una carpeta; indica un nombre de archivo completo."
    ),
    "无法创建导出目录：{detail}": "No se puede crear la carpeta de exportación: {detail}",
    "无法在目标目录创建临时文件：{detail}": "No se puede crear un archivo temporal en la carpeta de destino: {detail}",
    "无法写入输出文件：{detail}": "No se puede escribir el archivo de salida: {detail}",
    "不支持的输出格式：{format_name}": "Formato de salida no admitido: {format_name}",
    "转换已取消。": "Conversión cancelada.",
    "无法读取图片：{detail}": "No se puede leer la imagen: {detail}",
    "未找到 FFmpeg / ffprobe，无法探测媒体流信息。": (
        "No se encontró FFmpeg / ffprobe; no se pueden analizar los flujos multimedia."
    ),
    "未找到 FFmpeg，无法导出 MP4。请安装 FFmpeg 并加入 PATH，或执行 pip install imageio-ffmpeg 后重试。": (
        "No se encontró FFmpeg; no se puede exportar MP4. Instala FFmpeg y añádelo al PATH, o ejecuta pip install imageio-ffmpeg e inténtalo de nuevo."
    ),
    "无法打开视频文件。已尝试的后端 → {detail}": "No se puede abrir el vídeo. Motores probados → {detail}",
    "FFmpeg 解码失败：{detail}": "Error de decodificación de FFmpeg: {detail}",
    "FFmpeg 未解码出任何视频帧。": "FFmpeg no decodificó ningún fotograma.",
    "未安装 OpenCV（opencv-python）。": "OpenCV (opencv-python) no está instalado.",
    "未安装 imageio。": "imageio no está instalado.",
    "未知的视频后端：{backend}": "Motor de vídeo desconocido: {backend}",
    "没有可用后端": "ningún motor disponible",
    "ffmpeg：未找到可执行文件（可运行 pip install imageio-ffmpeg）": (
        "ffmpeg: ejecutable no encontrado (prueba pip install imageio-ffmpeg)"
    ),
    "无法读取动画：{detail}": "No se puede leer la animación: {detail}",
    "未能从输入中生成任何 ASCII 帧。": "No se pudo generar ningún fotograma ASCII a partir de la entrada.",
    "未找到 FFmpeg，无法合成 GIF。": "No se encontró FFmpeg; no se puede crear el GIF.",
    "FFmpeg 合成 GIF 失败：{detail}": "FFmpeg no pudo crear el GIF: {detail}",
    "GIF 导出失败：没有生成任何帧。": "Error al exportar GIF: no se generó ningún fotograma.",
    "HTML 导出失败：没有生成任何帧。": "Error al exportar HTML: no se generó ningún fotograma.",
    "MP4 导出失败：没有渲染出任何帧。{detail}": "Error al exportar MP4: no se renderizó ningún fotograma. {detail}",
    "FFmpeg 编码 MP4 失败：{detail}": "FFmpeg no pudo codificar el MP4: {detail}",
    "FFmpeg 编码 MP4 失败：未生成有效的视频文件。": (
        "FFmpeg no pudo codificar el MP4: no se generó un archivo de vídeo válido."
    ),
    "音频 mux 失败：{detail}": "Error al mezclar el audio: {detail}",
    "音频 mux 失败：未生成有效的输出文件。": "Error al mezclar el audio: no se generó un archivo de salida válido.",
    "音频 mux 失败：输出文件不包含音频流。": "Error al mezclar el audio: el archivo de salida no contiene audio.",
    "FFmpeg 处理超时，已终止。": "FFmpeg superó el tiempo límite y se detuvo.",
    "Python 脚本导出失败：没有生成任何帧。": "Error al exportar el script Python: no se generó ningún fotograma.",
    "Shell 导出失败：没有生成任何帧。": "Error al exportar Shell: no se generó ningún fotograma.",
    "已指定使用 FFmpeg 合成 GIF，但未找到 FFmpeg。请安装 FFmpeg 或 imageio-ffmpeg，或移除 ASCII_ANIMATION_GIF_WRITER=ffmpeg。": (
        "Se pidió FFmpeg para crear el GIF, pero no se encontró. Instala FFmpeg o imageio-ffmpeg, o quita ASCII_ANIMATION_GIF_WRITER=ffmpeg."
    ),
    "图片只有一帧，不是动画。": "La imagen solo tiene un fotograma; no es una animación.",
    "Pillow 无法打开动画：{detail}": "Pillow no puede abrir la animación: {detail}",
    "Pillow 未能从动画中解码任何帧。": "Pillow no decodificó ningún fotograma de la animación.",
    "OpenCV 无法打开该视频文件。": "OpenCV no puede abrir este archivo de vídeo.",
    "imageio 无法打开视频：{detail}": "imageio no puede abrir el vídeo: {detail}",
    "文件中没有视频流。": "El archivo no contiene ningún flujo de vídeo.",
    "无法获取视频分辨率。": "No se puede obtener la resolución del vídeo.",
    "ffprobe 探测失败：{detail}": "Error de ffprobe: {detail}",
    "ffprobe 输出无法解析：{detail}": "No se puede analizar la salida de ffprobe: {detail}",
    "无法识别视频流：{detail}": "No se reconoce el flujo de vídeo: {detail}",
    "无法从 FFmpeg 输出解析视频分辨率。": "No se puede obtener la resolución del vídeo a partir de la salida de FFmpeg.",
    "无法识别媒体流：{detail}": "No se reconoce el flujo multimedia: {detail}",
    "imageio 无法读取视频分辨率。": "imageio no puede leer la resolución del vídeo.",
    "OpenCV 无法读取视频分辨率。": "OpenCV no puede leer la resolución del vídeo.",
    "OpenCV 未能从视频中解码任何帧。": "OpenCV no decodificó ningún fotograma del vídeo.",
    "imageio 未能从视频中解码任何帧。": "imageio no decodificó ningún fotograma del vídeo.",
    "未能解码第 {index} 帧。": "No se pudo decodificar el fotograma {index}.",
    "无法解码第 {index} 帧：{detail}": "No se puede decodificar el fotograma {index}: {detail}",    "擦除": "Borrar",
    "框选清除": "Borrar zona",
    "取色清除": "Borrar color",
    "撤销": "Deshacer",
    "清空": "Borrar todo",
    "加载文件后可在预览上框选区域或取色，把不需要的部分变成黑色空格": "Carga un archivo para seleccionar una zona o tomar un color en la vista previa y convertir en espacios negros lo que no quieras",
    "框选清除：在预览上拖动框选；取色清除：在预览上点击颜色。清除只作用于所选区域或颜色，可随时撤销。": "Borrar zona: arrastra un recuadro en la vista previa; Borrar color: haz clic en un color de la vista previa. Solo se borra la zona o el color elegidos y puedes deshacer en cualquier momento.",
    "已手动清除 {rects} 个区域、{colors} 种颜色：预览、时间线与导出同步生效，原文件不会被修改。": "Borrado manual: {rects} zona(s), {colors} color(es); se aplica a la vista previa, la línea de tiempo y la exportación, y el archivo original no se modifica.",
    "框选清除：在预览画面上按住并拖动选择要清除的区域（Esc 取消）。": "Borrar zona: mantén pulsado y arrastra sobre la vista previa para elegir la zona que quieres borrar (Esc para cancelar).",
    "取色清除：在预览画面上点击要清除的颜色，所有相近颜色的字符格会一起清除（Esc 取消）。": "Borrar color: haz clic en la vista previa sobre el color que quieres borrar; todas las celdas de esa familia de color se borran a la vez (Esc para cancelar).",
    "已退出手动清除模式。": "Modo de borrado manual desactivado.",
    "已取消手动清除工具。": "Herramienta de borrado manual cancelada.",
    "已清除框选区域：第 {r0}–{r1} 行、第 {c0}–{c1} 列（共 {cells} 格），仅这些格子变为黑色空格。": "Zona borrada: filas {r0}–{r1}, columnas {c0}–{c1} ({cells} celdas); solo esas celdas pasan a ser espacios negros.",
    "已清除颜色 rgb({r},{g},{b})：画面中 {count} 个相近颜色的字符格一起变为黑色空格。": "Color borrado rgb({r},{g},{b}): {count} celdas de esa familia de color pasan a ser espacios negros.",
    "该颜色已在清除列表中：rgb({r},{g},{b})，无需重复添加。": "Ese color ya está en la lista de borrado: rgb({r},{g},{b}); no hace falta añadirlo otra vez.",
    "已撤销上一次手动清除，画面已恢复该部分。": "Se deshizo el último borrado manual; esa parte de la imagen se ha restaurado.",
    "没有可撤销的手动清除。": "No hay nada que deshacer.",
    "已清空全部手动清除，画面恢复为自动处理结果。": "Se borraron todos los borrados manuales; la imagen vuelve al resultado automático.",
    "没有手动清除可清空。": "No hay borrados manuales que quitar.",
    # ---- input size limit ---------------------------------------------------
    "单个文件最大 {mb} MB。": "Tamaño máximo de archivo: {mb} MB.",
    "文件过大：{name} 为 {size} MB，超过最大允许的 {limit} MB。": "Archivo demasiado grande: {name} ocupa {size} MB y supera el límite de {limit} MB.",
}
