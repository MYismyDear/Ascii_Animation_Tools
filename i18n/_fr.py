"""Catalogue français.  Les clés sont les chaînes sources en chinois."""

MESSAGES = {
    # ---- header / general -------------------------------------------------
    "语言": "Langue",
    "退出": "Quitter",
    "图片 / 视频 → 字符动画  ·  高清位图 · GIF · MP4 · HTML · Shell · Python": (
        "Image / vidéo → animation ASCII  ·  bitmap HD · GIF · MP4 · HTML · Shell · Python"
    ),
    "{w}×{h} 屏幕": "Écran {w}×{h}",
    # ---- initial state ----------------------------------------------------
    "尚未选择文件。支持 PNG / JPG / JPEG / WEBP / BMP / GIF 与 MP4 / MKV / AVI / MOV / WebM。": (
        "Aucun fichier sélectionné. Formats acceptés : PNG / JPG / JPEG / WEBP / BMP / GIF et MP4 / MKV / AVI / MOV / WebM."
    ),
    "{n} 列": "{n} colonnes",
    "未加载": "Non chargé",
    "就绪 · 请选择图片或视频文件": "Prêt · choisissez une image ou une vidéo",
    "帧 {index} / {total}": "Image {index} / {total}",
    "预计文件大小：加载输入文件后可用": "Taille estimée : disponible après le chargement d’un fichier",
    "加载输入文件后检测四周是否有大范围同色背景": (
        "Chargez un fichier pour détecter un fond uniforme sur les bords"
    ),
    "等待转换": "En attente de conversion",
    # ---- cards / labels ---------------------------------------------------
    "输入文件": "Fichier d’entrée",
    "选择文件": "Choisir un fichier",
    "字符集": "Jeu de caractères",
    "字符由密到疏排列，默认 @%#*+=-:.；越亮的像素匹配墨迹越密的字符（按字形实测覆盖率）。": (
        "Classés du plus dense au plus clair, par défaut @%#*+=-:. Les pixels clairs reçoivent les glyphes les plus denses, selon leur couverture d’encre mesurée."
    ),
    "画面调节": "Réglages",
    "亮度": "Luminosité",
    "对比度": "Contraste",
    "宽度（字符列数）": "Largeur (colonnes)",
    "色彩": "Couleur",
    "彩色": "Couleur",
    "黑白": "Mono",
    "字形取原图颜色": "Couleurs d’origine",
    "白字黑底 · 仅靠密度": "Blanc sur noir",
    "背景": "Fond",
    "移除背景": "Supprimer le fond",
    "导出": "Exporter",
    "输出格式": "Format de sortie",
    "JPEG 质量": "Qualité JPEG",
    "保留原声": "Conserver l’audio d’origine",
    "视频质量（CRF）": "Qualité vidéo (CRF)",
    "H.264 / yuv420p + AAC；CRF 越小画质越高、体积越大。": (
        "H.264 / yuv420p + AAC ; un CRF plus bas donne une meilleure qualité et un fichier plus lourd."
    ),
    "彩色输出": "Sortie couleur",
    "循环播放": "Lecture en boucle",
    "窗口播放（Tk）": "Lire dans une fenêtre Tk",
    "--term 终端播放": "--term : terminal",
    "导出路径": "Chemin d’export",
    "浏览": "Parcourir",
    "开始转换": "Lancer la conversion",
    "转换中…": "Conversion…",
    "取消": "Annuler",
    "实时预览": "Aperçu en direct",
    "预览缩放": "Zoom de l’aperçu",
    "适应窗口": "Ajuster à la fenêtre",
    "时间线 · 选帧与裁剪": "Chronologie · images et découpe",
    "▶ 播放所选": "▶ Lire la sélection",
    "⏸ 暂停": "⏸ Pause",
    "设为入点  I": "Point d’entrée  I",
    "设为出点  O": "Point de sortie  O",
    "仅当前帧": "Image actuelle seulement",
    "重置范围": "Réinitialiser la plage",
    "拖动胶片条选帧 · 拖动两端手柄裁剪范围 · ←/→ 逐帧（Shift 跳 10 帧）· 空格播放 · I / O 设入点 / 出点 · R 重置": (
        "Glissez la pellicule pour choisir une image · glissez les poignées pour découper · ←/→ image par image (Maj : 10) · Espace : lire · I / O : entrée / sortie · R : réinitialiser"
    ),
    # ---- format hints -----------------------------------------------------
    ".png · 高清位图（当前帧）": ".png · bitmap HD (image actuelle)",
    ".jpg · 有损位图（当前帧）": ".jpg · bitmap avec perte (image actuelle)",
    ".gif · 循环动画": ".gif · animation en boucle",
    ".html · 独立网页": ".html · page web autonome",
    ".sh · 终端播放脚本": ".sh · script de lecture terminal",
    ".mp4 · H.264 视频（可保留原声）": ".mp4 · vidéo H.264 (audio en option)",
    ".py · 独立 Python 播放脚本": ".py · lecteur Python autonome",
    # ---- status messages --------------------------------------------------
    "输出格式：{fmt}（{ext}）": "Format de sortie : {fmt} ({ext})",
    "MP4 将保留原声（音频编码为 AAC）。": "Le MP4 conservera l’audio d’origine (encodé en AAC).",
    "已关闭“保留原声”，MP4 将输出无声视频。": "« Conserver l’audio d’origine » désactivé : le MP4 sera muet.",
    "MP4 视频质量：CRF {crf}（越小画质越高、文件越大）。": (
        "Qualité vidéo MP4 : CRF {crf} (plus bas = meilleure qualité, fichier plus lourd)."
    ),
    "Python 脚本默认输出 24 位彩色字符（窗口与终端均生效，运行时可用 --no-color 关闭）。": (
        "Le script Python affiche la couleur 24 bits par défaut (fenêtre et terminal ; utilisez --no-color à l’exécution pour la désactiver)."
    ),
    "已关闭“彩色输出”：Python 脚本默认只输出无色字符（运行时可用 --color 开启）。": (
        "« Sortie couleur » désactivé : le script Python affiche des caractères sans couleur par défaut (utilisez --color à l’exécution pour l’activer)."
    ),
    "Python 脚本默认循环播放（运行时可用 --once 只播放一次）。": (
        "Le script Python boucle par défaut (utilisez --once à l’exécution pour lire une seule fois)."
    ),
    "Python 脚本默认播放一次（运行时可用 --loop 循环播放）。": (
        "Le script Python lit une seule fois par défaut (utilisez --loop à l’exécution pour boucler)."
    ),
    "Python 脚本默认弹出 Tk 窗口播放（Esc 关闭、空格暂停、F11 全屏）；运行时可用 --term 改用终端。": (
        "Le script Python ouvre une fenêtre Tk par défaut (Échap ferme, Espace met en pause, F11 plein écran) ; utilisez --term à l’exécution pour le terminal."
    ),
    "已关闭“窗口播放”：Python 脚本默认在终端播放（运行时可用 --window 打开 Tk 窗口）。": (
        "« Lire dans une fenêtre Tk » désactivé : le script Python lit dans le terminal par défaut (utilisez --window à l’exécution pour ouvrir une fenêtre Tk)."
    ),
    "已切换为黑白输出：所有字形为白色，明暗只由字符密度表现（适合经典字符画）。": (
        "Passé en monochrome : tous les glyphes sont blancs et les tons viennent de la densité seule (art ASCII classique)."
    ),
    "已切换为彩色输出：字形颜色取原图像素颜色。": (
        "Passé en couleur : les glyphes reprennent la couleur des pixels d’origine."
    ),
    "已关闭背景移除：保留原始背景（以字符形式显示）。": (
        "Suppression du fond désactivée : le fond d’origine est conservé (affiché en caractères)."
    ),
    "已开启背景移除：与四周背景色相近的区域替换为黑色空格，只保留主体字符。": (
        "Suppression du fond activée : les zones proches de la couleur du bord deviennent des espaces noirs ; seul le sujet reste."
    ),
    "未检测到四周同色背景（边缘颜色不统一，保持原样）": (
        "Aucun fond uniforme détecté sur les bords (conservé tel quel)"
    ),
    "渐变/纹理背景": "fond dégradé/texturé",
    "纯色背景": "fond uni",
    "检测到{kind} rgb({r},{g},{b})（占边缘 {percent}%），已替换为黑色空格": (
        "Détecté : {kind} rgb({r},{g},{b}) ({percent}% du bord) — remplacé par des espaces noirs"
    ),
    "检测到{kind} rgb({r},{g},{b})（占边缘 {percent}%），当前未移除": (
        "Détecté : {kind} rgb({r},{g},{b}) ({percent}% du bord) — non supprimé"
    ),
    "预计文件大小：暂无法估算": "Taille estimée : indisponible",
    "预计文件大小：约 {size}（{frames} 帧，按当前预览帧估算；重复帧去重后可能更小）": (
        "Taille estimée : environ {size} ({frames} images, estimé d’après l’image d’aperçu ; la déduplication peut réduire la taille)"
    ),
    "加载输入文件后可用": "Disponible après le chargement d’un fichier",
    "静态图片无音轨，输出无声 MP4": "Image fixe sans audio ; MP4 muet",
    "输入无音轨，已禁用（输出无声 MP4）": "Aucune piste audio ; désactivé (MP4 muet)",
    "检测到音轨，保留原声": "Audio détecté ; audio d’origine conservé",
    "已关闭：输出无声 MP4": "Désactivé : MP4 muet",
    "音轨未知，导出时由 FFmpeg 检测": "Audio inconnu ; FFmpeg vérifiera à l’export",
    # ---- dialogs / file loading -------------------------------------------
    "选择导出路径": "Choisir le chemin d’export",
    "{fmt} 文件": "Fichier {fmt}",
    "所有文件": "Tous les fichiers",
    "导出路径已设置为：{path}": "Chemin d’export défini : {path}",
    "选择图片或视频文件": "Choisir une image ou une vidéo",
    "所有支持的格式": "Tous les formats pris en charge",
    "图片 (PNG / JPG / JPEG / WEBP / BMP / GIF)": "Images (PNG / JPG / JPEG / WEBP / BMP / GIF)",
    "视频 (MP4 / MKV / AVI / MOV / WebM)": "Vidéos (MP4 / MKV / AVI / MOV / WebM)",
    "无法打开文件": "Impossible d’ouvrir le fichier",
    "参数无效": "Paramètres non valides",
    "正在读取 {name} …": "Lecture de {name} …",
    "打开失败：{detail}": "Échec de l’ouverture : {detail}",
    "已加载 {name} · 后端 {backend}": "{name} chargé · moteur {backend}",
    "视频质量（CRF）必须是整数。": "La qualité vidéo (CRF) doit être un nombre entier.",
    "预览失败：{detail}": "Échec de l’aperçu : {detail}",
    "预览已更新 · {cols}×{rows} 字符": "Aperçu mis à jour · {cols}×{rows} caractères",
    # ---- placeholder ------------------------------------------------------
    "从左侧选择图片或视频文件开始预览\n\n": "Choisissez une image ou une vidéo à gauche pour lancer l’aperçu\n\n",
    "图片：PNG / JPG / JPEG / WEBP / BMP / GIF\n": "Images : PNG / JPG / JPEG / WEBP / BMP / GIF\n",
    "视频：MP4 / MKV / AVI / MOV / WebM\n\n": "Vidéos : MP4 / MKV / AVI / MOV / WebM\n\n",
    "调整字符集、亮度、对比度与宽度，预览会实时刷新。\n": (
        "Réglez le jeu de caractères, la luminosité, le contraste et la largeur ; l’aperçu se met à jour en direct.\n"
    ),
    "全屏显示中：Esc 停止预览播放，Alt+F4 或右上角“退出”关闭程序。\n": (
        "Plein écran : Échap arrête la lecture ; Alt+F4 ou « Quitter » (en haut à droite) ferme l’application.\n"
    ),
    # ---- file info --------------------------------------------------------
    "静态图片 · Pillow 读取": "Image fixe · lue avec Pillow",
    "约 {n} 帧": "environ {n} images",
    "帧数未知": "nombre d’images inconnu",
    "（超过上限，仅处理前 {n} 帧）": " (dépasse la limite ; seules les {n} premières images sont traitées)",
    "有音轨（MP4 可保留原声）": "avec audio (le MP4 peut le conserver)",
    "无音轨": "sans audio",
    "音轨未知（MP4 导出时由 FFmpeg 检测）": "audio inconnu (FFmpeg le vérifie à l’export MP4)",
    "时长未知": "durée inconnue",
    "后端：{backend} · {audio}": "Moteur : {backend} · {audio}",
    "提示：{note}": "Remarque : {note}",
    "Pillow 动画": "Animation Pillow",
    # ---- timeline / preview meta -----------------------------------------
    "第 {frame} 帧": "Image {frame}",
    "预览缩放：{value}（实际 {percent}% · 仅影响显示，不改变字符宽度 {columns} 列）。": (
        "Zoom de l’aperçu : {value} (réel {percent}% · affichage seulement ; la largeur reste {columns} colonnes)."
    ),
    "末尾有无法解码的帧，时间线已修正为 {n} 帧。": (
        "Les dernières images n’ont pas pu être décodées ; la chronologie a été corrigée à {n} images."
    ),
    "{cols} × {rows} 字符 · 第 {index} / {total} 帧 · {colour}": (
        "{cols} × {rows} caractères · image {index} / {total} · {colour}"
    ),
    "{cols} × {rows} 字符 · 第 1 帧 · {colour}": "{cols} × {rows} caractères · image 1 · {colour}",
    "第 {index} / {total} 帧 · {time}": "Image {index} / {total} · {time}",
    "仅第 {n} 帧": "Image {n} seulement",
    "已选 第 {start}–{end} 帧 · {count} 帧 · {seconds} s": (
        "Images {start}–{end} sélectionnées · {count} images · {seconds} s"
    ),
    "已选 第 {start}–{end} 帧 · {count} 帧": "Images {start}–{end} sélectionnées · {count} images",
    "已选择单帧：第 {n} 帧（PNG / JPEG 导出该帧；动画格式只含 1 帧）。": (
        "Image unique sélectionnée : {n} (PNG / JPEG exportent cette image ; les formats animés n’en contiennent qu’une)."
    ),
    "已选择第 {start}–{end} 帧（共 {count} 帧，约 {seconds} 秒）；导出只使用该范围。": (
        "Images {start}–{end} sélectionnées ({count} images, environ {seconds} s) ; l’export n’utilise que cette plage."
    ),
    "已选择第 {start}–{end} 帧（共 {count} 帧）；导出只使用该范围。": (
        "Images {start}–{end} sélectionnées ({count} images) ; l’export n’utilise que cette plage."
    ),
    "已定位到第 {index} / {total} 帧（{time}）。": "Position : image {index} / {total} ({time}).",
    "已暂停预览播放。": "Lecture de l’aperçu en pause.",
    "正在预览所选范围：第 {start}–{end} 帧（{count} 帧，{fps} fps，循环播放；空格 / Esc 停止）。": (
        "Aperçu de la sélection : images {start}–{end} ({count} images, {fps} fps, en boucle ; Espace / Échap pour arrêter)."
    ),
    "已停止预览播放。": "Lecture de l’aperçu arrêtée.",
    # ---- export flow ------------------------------------------------------
    "尚未选择文件": "Aucun fichier sélectionné",
    "请先选择一个图片或视频文件。": "Choisissez d’abord une image ou une vidéo.",
    "输出格式无效": "Format de sortie non valide",
    "不支持的输出格式：{fmt}": "Format de sortie non pris en charge : {fmt}",
    "导出路径无效": "Chemin d’export non valide",
    "超长视频提示": "Vidéo très longue",
    "检测到视频约 {frames} 帧，超过帧数上限 {max} 帧。\n\n本次只转换前 {max} 帧，是否继续？": (
        "La vidéo compte environ {frames} images, au-delà de la limite de {max}.\n\nSeules les {max} premières images seront converties. Continuer ?"
    ),
    "已取消：超长视频未确认。": "Annulé : vidéo longue non confirmée.",
    "准备中…": "Préparation…",
    "开始转换：{fmt} → {name}": "Début de la conversion : {fmt} → {name}",
    "正在分析输入…": "Analyse de l’entrée…",
    "正在转换：{stage}": "Conversion : {stage}",
    "{stage} · {current} / {total}": "{stage} · {current} / {total}",
    "{stage} · 已处理 {current} 帧": "{stage} · {current} images traitées",
    "完成 · {frames} 帧 · {size}": "Terminé · {frames} images · {size}",
    "{message} 已保存到 {path}": "{message} Enregistré dans {path}",
    "输出：{path}": "Sortie : {path}",
    "大小：{size}": "Taille : {size}",
    "帧数：{frames}": "Images : {frames}",
    "耗时：{seconds} 秒": "Durée : {seconds} s",
    "转换完成": "Conversion terminée",
    "已取消": "Annulé",
    "转换已取消，未写入输出文件。": "Conversion annulée ; aucun fichier de sortie n’a été écrit.",
    "转换失败": "Échec de la conversion",
    "转换失败：{message}": "Échec de la conversion : {message}",
    "正在取消…": "Annulation…",
    "正在取消转换…": "Annulation de la conversion…",
    # ---- runtime: export results -------------------------------------------
    "已导出高清 PNG（{width}×{height} 像素）。": "PNG HD exporté ({width}×{height} px).",
    "已导出 JPEG（{width}×{height} 像素，质量 {quality}）。": (
        "JPEG exporté ({width}×{height} px, qualité {quality})."
    ),
    "已导出 GIF（{width}×{height} 像素，{frames} 帧，约 {fps} fps，{delay} ms/帧）。": (
        "GIF exporté ({width}×{height} px, {frames} images, environ {fps} fps, {delay} ms/image)."
    ),
    "已导出 GIF（{width}×{height} 像素，单帧）。": "GIF exporté ({width}×{height} px, image unique).",
    "已导出 MP4（{width}×{height} 像素，{frames} 帧，{fps} fps，约 {duration} 秒，CRF {crf}，{audio}）。": (
        "MP4 exporté ({width}×{height} px, {frames} images, {fps} fps, environ {duration} s, CRF {crf}, {audio})."
    ),
    "已导出 MP4（{width}×{height} 像素，单帧，CRF {crf}，{audio}）。": (
        "MP4 exporté ({width}×{height} px, image unique, CRF {crf}, {audio})."
    ),
    "已导出独立 HTML（{cols}×{rows} 字符，{frames} 帧，可直接用浏览器打开）。": (
        "HTML autonome exporté ({cols}×{rows} caractères, {frames} images ; ouvrez-le dans un navigateur)."
    ),
    "已导出 Shell 播放脚本（{cols}×{rows} 字符，{frames} 帧，约 {fps} fps）。运行：bash {name}": (
        "Script Shell exporté ({cols}×{rows} caractères, {frames} images, environ {fps} fps). Lancer : bash {name}"
    ),
    "已导出 Python 播放脚本（{cols}×{rows} 字符，{frames} 帧，约 {fps} fps，{color}，{loop}，{mode}，{unique} 个不同帧）。运行：python {name}": (
        "Script Python exporté ({cols}×{rows} caractères, {frames} images, environ {fps} fps, {color}, {loop}, {mode}, {unique} images distinctes). Lancer : python {name}"
    ),
    "含原声（AAC）": "avec audio (AAC)",
    "无声": "muet",
    "无色": "sans couleur",
    "播放一次": "une seule fois",
    "Tk 窗口": "fenêtre Tk",
    "终端": "terminal",
    # ---- runtime: export notes ---------------------------------------------
    "静态图导出为单帧 GIF。": "Image fixe exportée en GIF d’une seule image.",
    "未找到 FFmpeg，已使用 Pillow 合成 GIF。": "FFmpeg introuvable ; le GIF a été assemblé avec Pillow.",
    "静态图导出为单帧 HTML 页面。": "Image fixe exportée en page HTML d’une seule image.",
    "静态图导出为单帧静音 MP4。": "Image fixe exportée en MP4 muet d’une seule image.",
    "已通过 FFmpeg 检测到音轨。": "Piste audio détectée via FFmpeg.",
    "已通过 FFmpeg 确认输入没有音轨，输出为无声 MP4。": (
        "FFmpeg a confirmé que l’entrée n’a pas d’audio ; la sortie est un MP4 muet."
    ),
    "无法确认输入是否含音轨，输出为无声 MP4。": (
        "Impossible de confirmer la présence d’audio ; la sortie est un MP4 muet."
    ),
    "已按设置关闭“保留原声”，输出为无声 MP4。": (
        "« Conserver l’audio d’origine » est désactivé ; la sortie est un MP4 muet."
    ),
    "输入没有音轨，输出为无声 MP4。": "L’entrée n’a pas de piste audio ; la sortie est un MP4 muet.",
    "音画时长偏差约 {deviation} 秒（视频 {video} s / 音频 {audio} s），超过 {tolerance} 秒容差。": (
        "Écart de durée audio/vidéo d’environ {deviation} s (vidéo {video} s / audio {audio} s), au-delà de la tolérance de {tolerance} s."
    ),
    "静态图导出为单帧 Python 脚本（播放一次即结束，可加 --loop 循环）。": (
        "Image fixe exportée en script Python d’une seule image (lecture unique ; ajoutez --loop pour boucler)."
    ),
    "已对重复帧去重：{ticks} 帧中仅 {unique} 个不同帧，脚本体积更小，播放时长不变。": (
        "Images en double supprimées : seulement {unique} images distinctes sur {ticks} tops ; le script est plus léger et la durée inchangée."
    ),
    "Python 脚本只播放字符画面，不包含音频。": "Le script Python ne lit que l’animation de caractères ; il ne contient pas d’audio.",
    "默认在 Tk 窗口中播放（Esc 关闭、空格暂停、F11 全屏）；加 --term 可改用终端播放。": (
        "Lecture dans une fenêtre Tk par défaut (Échap ferme, Espace met en pause, F11 plein écran) ; ajoutez --term pour le terminal."
    ),
    "静态图导出为单帧 Shell 动画（每 1 秒刷新一次）。": (
        "Image fixe exportée en animation Shell d’une seule image (rafraîchie toutes les 1 s)."
    ),
    "部分帧延迟为 0 或过短，已按 100 ms/帧处理。": (
        "Certains délais d’image étaient nuls ou trop courts ; ils ont été traités comme 100 ms/image."
    ),
    "动画各帧延迟不一致（可变帧率），已按平均帧率 {fps} fps 处理。": (
        "Les délais d’image diffèrent (fréquence variable) ; la moyenne de {fps} fps a été utilisée."
    ),
    "检测到可变帧率（VFR），已按平均帧率 {fps} fps 归一化输出。": (
        "Fréquence d’images variable (VFR) détectée ; la sortie a été normalisée à la moyenne de {fps} fps."
    ),
    "输入视频没有音轨，将正常转换为无声动画。": (
        "La vidéo d’entrée n’a pas de piste audio ; elle sera convertie en animation muette."
    ),
    "未能读取输入帧率，已按 25 fps 估算。": "Fréquence d’entrée illisible ; 25 fps ont été supposés.",
    "OpenCV 后端不检测音轨；输出始终不保留音频。": (
        "Le moteur OpenCV ne détecte pas l’audio ; la sortie ne conserve jamais l’audio."
    ),
    "OpenCV 未能读取有效帧率，已按 25 fps 估算。": (
        "OpenCV n’a pas pu lire de fréquence valide ; 25 fps ont été supposés."
    ),
    "imageio 后端不检测音轨；输出始终不保留音频。": (
        "Le moteur imageio ne détecte pas l’audio ; la sortie ne conserve jamais l’audio."
    ),
    "视频约 {frame_count} 帧，超过帧数上限 {max_frames}，仅处理前 {max_frames} 帧。": (
        "La vidéo compte environ {frame_count} images, au-delà de la limite de {max_frames} ; seules les {max_frames} premières sont traitées."
    ),
    "无法预估视频总帧数，最多处理 {max_frames} 帧。": (
        "Impossible d’estimer le nombre total d’images ; {max_frames} au maximum seront traitées."
    ),
    "已裁剪：仅导出第 {start}–{end} 帧（共 {count} 帧）。": (
        "Découpé : seules les images {start}–{end} ({count} images) sont exportées."
    ),
    "已裁剪：仅导出第 {start} 帧（共 1 帧）。": "Découpé : seule l’image {start} (1 image) est exportée.",
    # ---- runtime: progress stages ------------------------------------------
    "正在渲染帧": "Rendu des images",
    "正在合成音频（mux）": "Multiplexage audio (mux)",
    "正在渲染第 {count} 帧": "Rendu de l’image {count}",
    "已渲染当前帧": "Image actuelle rendue",
    "正在合成 GIF 第 {count} 帧": "Composition de l’image GIF {count}",
    "正在渲染 GIF 第 {count} 帧": "Rendu de l’image GIF {count}",
    "正在编码 HTML 第 {count} 帧": "Encodage de l’image HTML {count}",
    "正在生成 Shell 第 {count} 帧": "Génération de l’image Shell {count}",
    "正在生成 Python 脚本第 {count} 帧": "Génération de l’image du script Python {count}",
    "PNG 导出完成": "Export PNG terminé",
    "JPEG 导出完成": "Export JPEG terminé",
    # ---- runtime: validation / export errors --------------------------------
    "字符集必须是文本。": "Le jeu de caractères doit être du texte.",
    "字符集不能为空。": "Le jeu de caractères ne peut pas être vide.",
    "字符集过长（最多 {max_length} 个字符）。": (
        "Le jeu de caractères est trop long ({max_length} caractères au maximum)."
    ),
    "字符集不能包含换行、制表符或其他控制字符。": (
        "Le jeu de caractères ne peut pas contenir de retours à la ligne, de tabulations ni d’autres caractères de contrôle."
    ),
    "字符集不能全是空白字符。": "Le jeu de caractères ne peut pas être composé uniquement d’espaces.",
    "宽度必须在 {min_width}–{max_width} 之间。": "La largeur doit être comprise entre {min_width} et {max_width}.",
    "亮度参数无效。": "Valeur de luminosité non valide.",
    "对比度参数无效。": "Valeur de contraste non valide.",
    "JPEG 质量必须在 1–100 之间。": "La qualité JPEG doit être comprise entre 1 et 100.",
    "帧数上限必须大于 0。": "La limite d’images doit être supérieure à 0.",
    "视频质量（CRF）参数无效。": "Valeur de qualité vidéo (CRF) non valide.",
    "视频质量（CRF）必须在 {min_crf}–{max_crf} 之间。": (
        "La qualité vidéo (CRF) doit être comprise entre {min_crf} et {max_crf}."
    ),
    "裁剪起始帧无效。": "Image de début de découpe non valide.",
    "裁剪结束帧无效。": "Image de fin de découpe non valide.",
    "导出路径不能为空。": "Le chemin d’export ne peut pas être vide.",
    "导出路径是一个文件夹，请指定完整的文件名。": (
        "Le chemin d’export est un dossier ; indiquez un nom de fichier complet."
    ),
    "无法创建导出目录：{detail}": "Impossible de créer le dossier d’export : {detail}",
    "无法在目标目录创建临时文件：{detail}": (
        "Impossible de créer un fichier temporaire dans le dossier cible : {detail}"
    ),
    "无法写入输出文件：{detail}": "Impossible d’écrire le fichier de sortie : {detail}",
    "不支持的输出格式：{format_name}": "Format de sortie non pris en charge : {format_name}",
    "转换已取消。": "Conversion annulée.",
    "无法读取图片：{detail}": "Impossible de lire l’image : {detail}",
    "未找到 FFmpeg / ffprobe，无法探测媒体流信息。": (
        "FFmpeg / ffprobe introuvable ; impossible d’analyser les flux multimédias."
    ),
    "未找到 FFmpeg，无法导出 MP4。请安装 FFmpeg 并加入 PATH，或执行 pip install imageio-ffmpeg 后重试。": (
        "FFmpeg introuvable ; impossible d’exporter en MP4. Installez FFmpeg et ajoutez-le au PATH, ou exécutez pip install imageio-ffmpeg puis réessayez."
    ),
    "无法打开视频文件。已尝试的后端 → {detail}": "Impossible d’ouvrir la vidéo. Moteurs essayés → {detail}",
    "FFmpeg 解码失败：{detail}": "Échec du décodage FFmpeg : {detail}",
    "FFmpeg 未解码出任何视频帧。": "FFmpeg n’a décodé aucune image.",
    "未安装 OpenCV（opencv-python）。": "OpenCV (opencv-python) n’est pas installé.",
    "未安装 imageio。": "imageio n’est pas installé.",
    "未知的视频后端：{backend}": "Moteur vidéo inconnu : {backend}",
    "没有可用后端": "aucun moteur disponible",
    "ffmpeg：未找到可执行文件（可运行 pip install imageio-ffmpeg）": (
        "ffmpeg : exécutable introuvable (essayez pip install imageio-ffmpeg)"
    ),
    "无法读取动画：{detail}": "Impossible de lire l’animation : {detail}",
    "未能从输入中生成任何 ASCII 帧。": "Aucune image ASCII n’a pu être générée à partir de l’entrée.",
    "未找到 FFmpeg，无法合成 GIF。": "FFmpeg introuvable ; impossible d’assembler le GIF.",
    "FFmpeg 合成 GIF 失败：{detail}": "FFmpeg n’a pas pu assembler le GIF : {detail}",
    "GIF 导出失败：没有生成任何帧。": "Échec de l’export GIF : aucune image générée.",
    "HTML 导出失败：没有生成任何帧。": "Échec de l’export HTML : aucune image générée.",
    "MP4 导出失败：没有渲染出任何帧。{detail}": "Échec de l’export MP4 : aucune image rendue. {detail}",
    "FFmpeg 编码 MP4 失败：{detail}": "FFmpeg n’a pas pu encoder le MP4 : {detail}",
    "FFmpeg 编码 MP4 失败：未生成有效的视频文件。": (
        "FFmpeg n’a pas pu encoder le MP4 : aucun fichier vidéo valide n’a été produit."
    ),
    "音频 mux 失败：{detail}": "Échec du multiplexage audio : {detail}",
    "音频 mux 失败：未生成有效的输出文件。": (
        "Échec du multiplexage audio : aucun fichier de sortie valide n’a été produit."
    ),
    "音频 mux 失败：输出文件不包含音频流。": "Échec du multiplexage audio : le fichier de sortie ne contient pas d’audio.",
    "FFmpeg 处理超时，已终止。": "FFmpeg a dépassé le délai et a été arrêté.",
    "Python 脚本导出失败：没有生成任何帧。": "Échec de l’export du script Python : aucune image générée.",
    "Shell 导出失败：没有生成任何帧。": "Échec de l’export Shell : aucune image générée.",
    "已指定使用 FFmpeg 合成 GIF，但未找到 FFmpeg。请安装 FFmpeg 或 imageio-ffmpeg，或移除 ASCII_ANIMATION_GIF_WRITER=ffmpeg。": (
        "FFmpeg a été demandé pour assembler le GIF, mais il est introuvable. Installez FFmpeg ou imageio-ffmpeg, ou retirez ASCII_ANIMATION_GIF_WRITER=ffmpeg."
    ),
    "图片只有一帧，不是动画。": "L’image ne contient qu’une seule image ; ce n’est pas une animation.",
    "Pillow 无法打开动画：{detail}": "Pillow ne peut pas ouvrir l’animation : {detail}",
    "Pillow 未能从动画中解码任何帧。": "Pillow n’a décodé aucune image de l’animation.",
    "OpenCV 无法打开该视频文件。": "OpenCV ne peut pas ouvrir ce fichier vidéo.",
    "imageio 无法打开视频：{detail}": "imageio ne peut pas ouvrir la vidéo : {detail}",
    "文件中没有视频流。": "Le fichier ne contient aucun flux vidéo.",
    "无法获取视频分辨率。": "Impossible d’obtenir la résolution de la vidéo.",
    "ffprobe 探测失败：{detail}": "Échec de ffprobe : {detail}",
    "ffprobe 输出无法解析：{detail}": "Impossible d’analyser la sortie de ffprobe : {detail}",
    "无法识别视频流：{detail}": "Flux vidéo non reconnu : {detail}",
    "无法从 FFmpeg 输出解析视频分辨率。": "Impossible de lire la résolution vidéo dans la sortie de FFmpeg.",
    "无法识别媒体流：{detail}": "Flux multimédia non reconnu : {detail}",
    "imageio 无法读取视频分辨率。": "imageio ne peut pas lire la résolution de la vidéo.",
    "OpenCV 无法读取视频分辨率。": "OpenCV ne peut pas lire la résolution de la vidéo.",
    "OpenCV 未能从视频中解码任何帧。": "OpenCV n’a décodé aucune image de la vidéo.",
    "imageio 未能从视频中解码任何帧。": "imageio n’a décodé aucune image de la vidéo.",
    "未能解码第 {index} 帧。": "Impossible de décoder l’image {index}.",
    "无法解码第 {index} 帧：{detail}": "Impossible de décoder l’image {index} : {detail}",    "擦除": "Effacer",
    "框选清除": "Effacer zone",
    "取色清除": "Effacer couleur",
    "撤销": "Annuler",
    "清空": "Tout effacer",
    "加载文件后可在预览上框选区域或取色，把不需要的部分变成黑色空格": "Chargez un fichier pour sélectionner une zone ou prélever une couleur dans l’aperçu et transformer en espaces noirs ce dont vous ne voulez pas",
    "框选清除：在预览上拖动框选；取色清除：在预览上点击颜色。清除只作用于所选区域或颜色，可随时撤销。": "Effacer zone : tracez un cadre sur l’aperçu ; Effacer couleur : cliquez sur une couleur de l’aperçu. Seule la zone ou la couleur choisie est effacée, et vous pouvez annuler à tout moment.",
    "已手动清除 {rects} 个区域、{colors} 种颜色：预览、时间线与导出同步生效，原文件不会被修改。": "Effacements manuels : {rects} zone(s), {colors} couleur(s) — appliqués à l’aperçu, à la timeline et à l’export ; le fichier source n’est jamais modifié.",
    "框选清除：在预览画面上按住并拖动选择要清除的区域（Esc 取消）。": "Effacer zone : maintenez et faites glisser sur l’aperçu pour choisir la zone à effacer (Échap pour annuler).",
    "取色清除：在预览画面上点击要清除的颜色，所有相近颜色的字符格会一起清除（Esc 取消）。": "Effacer couleur : cliquez sur l’aperçu la couleur à effacer ; toutes les cellules de cette famille de couleurs sont effacées ensemble (Échap pour annuler).",
    "已退出手动清除模式。": "Mode d’effacement manuel quitté.",
    "已取消手动清除工具。": "Outil d’effacement manuel annulé.",
    "已清除框选区域：第 {r0}–{r1} 行、第 {c0}–{c1} 列（共 {cells} 格），仅这些格子变为黑色空格。": "Zone effacée : lignes {r0}–{r1}, colonnes {c0}–{c1} ({cells} cellules) ; seules ces cellules deviennent des espaces noirs.",
    "已清除颜色 rgb({r},{g},{b})：画面中 {count} 个相近颜色的字符格一起变为黑色空格。": "Couleur effacée rgb({r},{g},{b}) : {count} cellules de cette famille de couleurs deviennent des espaces noirs.",
    "该颜色已在清除列表中：rgb({r},{g},{b})，无需重复添加。": "Cette couleur est déjà dans la liste d’effacement : rgb({r},{g},{b}), inutile de l’ajouter à nouveau.",
    "已撤销上一次手动清除，画面已恢复该部分。": "Dernier effacement manuel annulé ; cette partie de l’image est restaurée.",
    "没有可撤销的手动清除。": "Rien à annuler.",
    "已清空全部手动清除，画面恢复为自动处理结果。": "Tous les effacements manuels ont été supprimés ; l’image revient au résultat automatique.",
    "没有手动清除可清空。": "Aucun effacement manuel à supprimer.",
    # ---- input size limit ---------------------------------------------------
    "单个文件最大 {mb} MB。": "Taille maximale du fichier : {mb} Mo.",
    "文件过大：{name} 为 {size} MB，超过最大允许的 {limit} MB。": "Fichier trop volumineux : {name} fait {size} Mo, au-delà de la limite de {limit} Mo.",
}
