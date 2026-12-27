# ascii-animation-tools

A Tkinter desktop tool that turns images and videos into coloured ASCII art and exports it as
**HD PNG / JPEG / animated GIF / MP4 (H.264, optionally with the original audio) / standalone HTML / executable Shell script / standalone Python player script** — seven formats in total.

- The core is **vectorised NumPy + a Pillow pre-rendered glyph atlas**; video decoding calls **FFmpeg** directly
  (falling back to OpenCV or imageio when FFmpeg is missing). No per-character Python loops.
- Output is **glyph-only ASCII on pure black**: **no cell background is ever painted**. The picture is carried entirely by
  *which symbol* is used and *what colour* it has — the glyph colour is taken from the source pixel.
- **Brightness is calibrated by each glyph's measured ink coverage**: instead of mapping brightness linearly onto the character index,
  every glyph's real inked-cell ratio is measured (`@` ≈ 47 %, `%` ≈ 30 %, `+` ≈ 16 %, `.` ≈ 5 % in the bold atlas) and each cell picks the glyph
  whose coverage is closest to the target brightness. Dark, low-contrast footage (e.g. `test/ninjafrog.mp4`) therefore no longer collapses into
  faint sparse dots: the green frog lands on `#`/`%`/`@` and stands out clearly, while the moon, lanterns and cherry blossoms keep their proper
  brightness (black-pixel share of a frame: 86.5 % → 69 %).
- **Colour or mono, your choice**: the *Color* radio group in *Adjustments* offers *Color* / *Mono*. In mono mode every glyph is white on pure black,
  so light and shade are expressed purely by character density (classic white-on-black ASCII art); colour mode keeps the source pixel colour.
- **Automatic background detection with a one-click toggle**: every frame inspects the outermost ring of cells and recognises both **solid backgrounds**
  (white paper, dark terminal backing, screen-recording borders) and **gradient / textured backgrounds** (the softly lit, blue-grey desk in
  `test/meme.gif`, drifting by about ±20/255). When a background is found, the *Remove background* checkbox in *Adjustments → Background* lights up
  and reports what was detected (type, colour, share of the border). With it ticked, background cells are emitted as a space `" "` with no glyph at all,
  leaving clean black emptiness around the subject (the look of `flower_example.gif`); unticking it keeps the background rendered as characters.
  Photos, strong gradients and full-bleed images with no uniform border are not treated as having a background, the checkbox is disabled and the frame
  is left untouched.
- **Manual erase (area erase / colour erase)**: the *Erase* row in *Adjustments* offers two tools — *Area erase* lets you drag a rectangle over the
  preview to remove everything inside it, and *Color erase* lets you click any colour so that every character cell within ±24 per channel of it turns
  into a black space. Only the selected cells change; every other cell keeps its exact character and colour, the source file is never modified, and
  edits can be undone one by one (`Undo`) or dropped at once (`Clear all`). The rules live in `ConversionSettings`, so they apply identically to the
  preview, the filmstrip thumbnails and every export format.
- **The exported Python script opens a Tk window by default**: run the generated `.py` and a black window plays the coloured character animation
  (`Esc` closes, `Space` pauses, `F11` fullscreen); add `--term` to play in the terminal with ANSI colours instead (terminal mode needs only the
  standard library).
- **Any image with more than one frame is treated as an animation**: animated GIF / WebP / APNG are no longer reduced to their first frame; they are
  read frame by frame like a video (backend shown as *Pillow animation*), get the timeline, can be played, trimmed and exported to GIF / MP4 / HTML /
  Shell / Python script and all other formats.
- **A CapCut-style ASCII timeline**: under the preview sits an ASCII filmstrip whose thumbnails are rendered with the current charset / width / colour
  settings. Drag the playhead to scrub, drag either handle (or press `I` / `O`) to set in / out points, use *Current frame only* to keep a single frame,
  and press `Space` to loop the selection. Exports use only the selected range (PNG / JPEG export the frame under the playhead), and an MP4's original
  audio is cut from the same starting point.
- **Preview zoom (display only — never changes the character width)**: the *Preview zoom* control at the top right of the preview offers *Fit to window*
  and 25 %–200 %, plus `−` / `＋` buttons and `Ctrl + mouse wheel`. Large canvases can be inspected whole without exporting, and no matter how you zoom,
  the exported column count is always the *Width (columns)* value on the left.
- **Fullscreen and fixed size from launch**: the app opens fullscreen and fills the screen; the window cannot be shrunk, stretched or resized
  (`resizable(False, False)`, `minsize` = `maxsize` = screen size). Close it with the *Exit* button at the top right or the system window shortcut;
  `Esc` only stops preview playback. The old F11 toggle has been removed.
- **Black canvas, grey surfaces**: pure black canvas (`#000000`), near-black panels (`#0a0a0a`), 1 px hairline borders (`#1e1e1e`), every clickable
  control in neutral grey `#2b2b2b` (hover `#3a3a3a`, pressed `#464646`), primary buttons `#4f4f4f`, focus / selection `#e6e6e6`, text in three tiers
  `#f2f2f2` / `#a6a6a6` / `#5c5c5c`. The chrome carries no hue at all — colour belongs to the ASCII picture (see *Visual specification* below).
- **Nine interface languages, English by default**: the language dropdown at the top right switches **live** between English (default) / Español /
  Français / Deutsch / 日本語 / 繁體中文 / 简体中文 / 한국어 / العربية — every label, button, hint, export result and error message changes immediately
  with no restart. `python main.py --lang CODE` picks the startup language.
- **Large files stay smooth, and playback does not stutter**: decoding, ASCII rendering and preview scaling for `▶ Play selection` all run on worker
  threads; the Tk main thread only swaps one `PhotoImage` per frame. GIF metadata is read by parsing GIF blocks directly (the 10 MB
  `test/ninjafrog_ascii.gif` opens in about 0.2–0.4 s instead of about 19 s); per-channel blending is about 2× faster than the old single tensor and
  pixel-identical; preview bitmaps scale with `BOX` / `BILINEAR`; playback is capped at 30 fps; filmstrip thumbnails pause during playback and
  irrelevant widget refreshes are skipped. Measured: a 3.4 MB portrait MP4 and a 23.7 MB 4K WebM play at about 27–28 fps with a worst-case Tk
  heartbeat gap of 22–32 ms (previously every frame blocked the main thread for 70–180 ms).
- **Maximum input file size: 5 MB**: files over the limit are refused as soon as they are chosen, with a localised error dialog
  (`File too large: clip.mp4 is 6.5 MB, exceeding the 5 MB limit.`). The limit can be changed with the `ASCII_ANIMATION_MAX_INPUT_MB` environment
  variable (see *Input support*).
- Long videos are processed on a background thread with progress reported through a queue and can be cancelled at any time; output files are written
  atomically, so a failure or cancellation never leaves a half-written file behind.

---

## 1. Installation and running

Requirements: Python 3.10+ (the official Windows / macOS installers bundle tkinter; on Linux run `sudo apt install python3-tk`).

```bash
cd ascii-animation-tools
pip install -r requirements.txt
python main.py                      # start the GUI (fullscreen, English UI)
python main.py path/to/image.png    # start and load a file immediately
python main.py --lang ja            # start with the Japanese UI (--lang=ja also works)
python main.py path/to/image.png --lang zh-CN
```

`--lang` accepts `en` (default), `es`, `fr`, `de`, `ja`, `zh-TW`, `zh-CN`, `ko`, `ar`; an unknown code prints the valid codes and exits with code 2.
The language can still be changed at any time from the dropdown at the top right.

Dependencies (`requirements.txt`):

| Package | Purpose | Required |
| --- | --- | --- |
| Pillow | image reading, PNG/JPEG/GIF encoding, glyph atlas rendering | yes |
| numpy | brightness, character mapping, atlas blending (fully vectorised) | yes |
| imageio-ffmpeg | bundled FFmpeg binary (video decoding, GIF writing, MP4 encoding and audio mux) | yes (needed for MP4 export) |
| opencv-python-headless | fallback video decoder when FFmpeg is missing | optional |
| imageio | fallback video decoder when FFmpeg is missing | optional |

---

## 2. Interface and controls

The window **opens fullscreen** and fills the entire screen, locked to the screen size (`resizable(False, False)`, both `minsize` and `maxsize`
equal to the screen size) — it cannot be shrunk, stretched or resized. On screens smaller than 1920×1080 the layout falls back to a compact
variant (`degraded=True`). The layout uses grid/pack weights; the preview stage is `sticky="nsew"` with `weight=1` so it grows proportionally
at fullscreen sizes. The title bar holds the language dropdown (English by default) and the *Exit* button; all UI copy is English by default and
switches live to the other eight languages (see below).

**Visual specification (black canvas, grey surfaces)** — the chrome uses only black, white and grey so colour is reserved for the ASCII picture;
the palette follows the "black background, grey clickable UI" reference design:

| Role | Value | Usage |
| --- | --- | --- |
| Canvas / panel | `#000000` / `#0a0a0a` | pure black window and content area; sidebar, cards and status bar are near-black panels separated by 1 px `#1e1e1e` lines |
| Clickable surface (grey) | `#2b2b2b` (hover `#3a3a3a`, pressed `#464646`) | every button, dropdown, editable entry, slider track, progress track, scrollbar |
| Primary button | `#4f4f4f` with `#6a6a6a` border (hover `#5c5c5c`, pressed `#454545`) | *Start conversion* |
| Text tiers | `#f2f2f2` / `#a6a6a6` / `#5c5c5c` | primary text, labels and hints, disabled text |
| Focus / selection | `#e6e6e6` | entry focus border, slider thumb, progress fill, checked checkbox / selected radio dot, card title marker |
| Read-only / disabled controls | `#141414` | read-only path entry, disabled entries and checkboxes, text `#5c5c5c` |

Disabled buttons become "ghost" outline buttons in the panel colour (1 px `#1e1e1e` border + grey text), matching the reference. The preview stage is
always pure black; selection highlights use grey `#3a3a3a`; the timeline is monochrome (white playhead, light-grey in handle `#e6e6e6`, grey out
handle `#8a8a8a`). The UI font prefers `Segoe UI` (Chinese / Japanese / Korean / Arabic fall back through system font linking, verified for all nine
languages), while the ASCII preview uses a monospaced font. Status-bar text is semantically coloured (success light green `#9ed3a5`, warning
`#e6c07b`, error `#f29b9b`); nothing else in the chrome carries hue. All colours live in the palette constants at the top of `ui.py` and in
`_setup_styles()` (`BG` / `PANEL` / `SURFACE` / `SURFACE_HOVER` / `SURFACE_ACTIVE` / `BORDER` / `TEXT` / `MUTED` / `DIM` / `FOCUS` / `PRIMARY`).

| Area | Contents |
| --- | --- |
| Top right | language dropdown (9 languages, shown in their native names, English default, switches immediately) + *Exit* button |
| Input file | file picker (filtered by supported formats) and file name / resolution / frame rate / frame count / backend / audio-track info |
| Character set | default `@%#*+=-:.` (dense to sparse; glyphs are matched by measured coverage, so order does not matter); up to 96 characters, no control characters |
| Adjustments | Brightness (-100 % to +100 %), Contrast (20 % to 300 %), Width (10 to 240 columns) sliders with live preview; *Color* radio group: *Color* (glyph takes the source colour) / *Mono* (white on black, density only); *Background*: *Remove background* checkbox + detection hint (enabled when a *solid* or *gradient/textured* background is detected); *Erase*: *Area erase* / *Color erase* mutually exclusive tools + *Undo* / *Clear all* buttons + hint (enabled once a file is loaded, see *Manual erase*) |
| Export | Format dropdown (PNG / JPEG / GIF / HTML / Shell / MP4 / Python Script), JPEG quality (JPEG only), MP4 options (MP4 only: *Keep original audio* checkbox + *Video quality (CRF)* dropdown), Python options (Python Script only: *Color output*, *Loop playback*, *Play in Tk window* checkboxes + estimated file size), output path, progress bar, *Start conversion* / *Cancel* |
| Live preview | coloured ASCII preview refreshed as sliders / charset change; scrollbars appear only when the content overflows. Top right: *Preview zoom* `−` / dropdown / `＋` (default *Fit to window*, display only) |
| Timeline · frames & trim | shown only when the input has more than one frame (video, or GIF / WebP / APNG with more than one frame): ASCII filmstrip, playhead, in / out handles, dimmed mask outside the selection, and `▶ Play selection` / `Set in  I` / `Set out  O` / `Current frame only` / `Reset range` buttons |
| Status bar | current status / hint on the left (showing the current export stage while converting), processed frames / total frames on the right |

**MP4 export options**:

- **Keep original audio**: ticked by default. When the input video has an audio track it is kept and encoded as AAC; inputs without audio (or still
  images) untick and disable the checkbox, with the hint "input has no audio track, disabled (silent MP4 output)". OpenCV / imageio backends do not
  detect audio tracks, so the checkbox stays enabled and FFmpeg checks again at export time.
- **Video quality (CRF)**: dropdown with `18` (high quality) / `23` (standard, default) / `28` (small file), mapped to `libx264 -crf`; lower values mean
  better quality and bigger files.
- **Two-stage progress**: when audio needs muxing, the progress bar runs 0–90 % for the "render frames" stage and 90 %→100 % for the "audio mux" stage;
  the progress label and status bar show the current stage in sync (*Rendering frames* / *Muxing audio*). Silent MP4s only have the render stage.

**Python script export options** (shown only when the format is `Python Script`):

- **Color output**: ticked by default. When ticked the generated script outputs coloured characters by default (a 24-bit colour bitmap in the window,
  `\033[38;2;r;g;bm` true-colour ANSI in the terminal); untick it and the script outputs colourless characters by default (`COLOR = False`). Either way
  the colour data stays embedded and `--color` / `--no-color` override the default at runtime. In *Mono* colour mode the frame data only contains white
  glyphs, so the checkbox is disabled automatically.
- **Loop playback**: unticked by default (play once and stop). When ticked the script loops by default (`LOOP = True`); `--once` plays a single pass.
  In window mode the last frame stays on screen after a single pass with the title suffix `finished - Esc to close`; in terminal mode the script exits
  when done.
- **Play in Tk window**: ticked by default. When ticked the generated script opens a Tk window (`WINDOW = True`); `--term` switches to ANSI terminal
  playback at runtime. Untick it and the script uses the terminal by default (`WINDOW = False`); `--window` still opens the window.
- **Estimated file size**: selecting `Python Script` immediately shows "Estimated file size: about X (N frames, estimated from the preview frame;
  deduplication may reduce it)", updated live as the input file, charset, brightness, contrast or width changes. The estimate comes from
  `exporters.python_script.estimate_script_size()`, which encodes the current preview frame with the real encoder and multiplies by the frame count;
  it is usually within 10 % of the actual size (smaller when duplicate frames are deduplicated).

Shortcuts: **Esc** only stops preview playback (it does not resize the window or quit); to close the app use the *Exit* button at the top right or the
system window shortcut (Windows: `Alt + F4`). The fullscreen-fixed window has no F11 toggle and no windowed mode.

### Fullscreen fixed window

- **Fullscreen from launch**: the window sets the `-fullscreen` attribute when created; on platforms that ignore it, it falls back to a full-screen
  `WxH+0+0` geometry.
- **Not resizable**: `resizable(False, False)` with `minsize` / `maxsize` locked to the screen size; dragging the edges, double-clicking the title bar or
  using system resize shortcuts does nothing.
- **Closing and stopping**: the *Exit* button or the system window shortcut closes the app; `Esc` only stops timeline preview playback (status message
  "Preview playback stopped.").
- The placeholder preview shown before a file is loaded also explains this: "Fullscreen: Esc stops preview playback; Alt+F4 or “Exit” (top right) closes the app."

### Interface language (9 languages, English default)

- The *Language* dropdown at the top right lists nine languages in their own scripts: English (default), Español, Français, Deutsch, 日本語, 繁體中文,
  简体中文, 한국어, العربية.
- Choosing one **switches immediately** with no restart: every label, button, radio / checkbox, dropdown hint, placeholder, status bar, file info,
  timeline copy, progress stage, export success / failure / cancel message and every note or validation error produced by the core is updated in sync.
  The loaded file, current frame, playhead, zoom level and export range stay untouched.
- The *Fit to window* label inside the preview zoom dropdown is translated too (e.g. `Fit window`, `ウィンドウに合わせる`) while still mapping to the
  same internal value, so switching language never changes the actual zoom.
- The startup language can be chosen on the command line: `python main.py --lang ja` or `--lang=ja`; an unknown code prints the available codes and exits
  with code 2.
- **Implementation** (`i18n/`): UI source strings are Simplified Chinese, and `zh-CN` is the source language so it needs no catalog; the other eight
  languages each have a catalog module (`_en.py` … `_ar.py`, 302 entries each, with identical key sets and `{name}` placeholders to the English catalog,
  enforced by unit tests). `t(source, **kwargs)` translates UI copy and fills placeholders, falling back to English and then to the Chinese source when a
  translation is missing. `localize_runtime(text)` translates text produced by the core (`converter.py`, `exporters/*`, whose internal messages stay in
  Chinese) by exact match or placeholder-template match, trying templates from longest literal to shortest; captured sub-phrases (such as "silent",
  "looping", "Tk window") are translated recursively, and unknown text is returned unchanged.
- Arabic is written right-to-left and its text displays correctly, but the overall layout is not mirrored yet (`i18n.RTL_LANGUAGES` / `i18n.is_rtl()`
  already expose this for future work).
- The startup language is English by default; the language chosen during a run survives file changes but is not written to any config, so the next
  launch is English again (or whatever `--lang` specifies).

### Timeline · frame picking and trimming (CapCut-style, ASCII-first)

Whenever the input has more than one frame (a video, or an animated GIF / WebP / APNG with more than one frame), the "Timeline · frames & trim" card
appears under the preview on the right:

- **ASCII filmstrip**: thumbnails are not the source frames — they are ASCII art rendered with the current charset, brightness, contrast, width and
  colour / mono setting (generated on a background thread; until a thumbnail is ready its frame number is shown as a placeholder), so what you see on
  the timeline is what will be exported. Changing charset / width / colour redraws the strip with the new settings.
- **Picking frames**: click or drag on the strip to move the white playhead; the top right of the strip and the preview header show
  "Frame p / N · mm:ss.cc / total duration" live. Hovering either handle changes the cursor to `↔`; drag the in (light grey) / out (grey) handles to
  trim, and everything outside the range is dimmed. On a single frame (or a very narrow range) the two handles overlap; dragging then pulls a new range
  out from the anchor frame to one side.
- **Buttons**: `▶ Play selection` (loops the selected range and turns into `⏸ Pause`), `Set in  I`, `Set out  O`, `Current frame only` (collapses the
  range to the frame under the playhead) and `Reset range` (restores the whole clip).
- **Keyboard**: `←` / `→` step one frame (hold `Shift` for 10), `Home` / `End` jump to the first / last frame, `Space` plays / pauses, `I` / `O` set
  in / out points, `R` resets the range. Keys are not hijacked while focus is in an entry, slider, dropdown or button. The mouse wheel over the strip
  also steps frames.
- **Exports use only the selected range**: the range is stored in `ConversionSettings` as `trim_start` / `trim_end` (0-based, inclusive). Every format
  processes only those frames and reports "Trimmed: only frames a–b (n frames) are exported." PNG / JPEG export **the frame under the playhead**; when
  the range is a single frame (*Current frame only*), GIF / MP4 / HTML / Shell / Python script contain just that one frame too. When an MP4 keeps its
  original audio, the audio is cut from `trim_start / fps` so it stays in sync with the picture.
- **Fast preview**: scrubbing and playback switch the preview to bitmap mode (the same rendering as GIF / MP4 export, fitted to the stage at the current
  zoom), avoiding the stutter of refreshing a text widget per character. After playback stops, changing any setting returns to the selectable, copyable
  text preview.
- **Frame-count self-correction**: some containers (e.g. `test/ninjafrog.mp4`) declare one frame more than the decoder can actually produce; when the
  timeline hits an undecodable frame at the end it corrects the total to the real decodable count and reports "The last frames could not be decoded;
  the timeline was corrected to N frames."

### Preview zoom (display only)

- At the top right of the preview header: *Preview zoom* `−` `[Fit to window ▾]` `＋`. Presets are *Fit to window* and 15 % / 25 % / 33 % / 50 % / 67 % /
  75 % / 100 % / 125 % / 150 % / 200 %.
- **Fit to window by default**: the text font size (or bitmap scale) is computed from the current stage size so the whole ASCII picture fits inside the
  preview — even at large widths (e.g. 240 columns) you can see everything without exporting.
- `−` / `＋` step through the presets; `Ctrl + mouse wheel` over the preview zooms in / out; *Fit to window* recalculates when the stage size changes.
- Zooming only changes the preview font pixel size (text preview) or the bitmap display scale (bitmap preview, never larger than the stage); it **never
  changes *Width (columns)* or the exported character width**, and the status bar says "Preview zoom: … (actual N % · display only; character width stays
  C columns)." The chosen zoom survives file changes, handy when working through a batch of similar material.

### Background removal (auto-detect + toggle)

- The last row of *Adjustments* is *Background*: a *Remove background* checkbox and a detection hint. Every frame automatically checks whether its
  border is surrounded by one colour:
  - **Solid background** detected → hint `Solid-color background rgb(252,254,252) detected (100% of border), replaced with black spaces`;
  - **Gradient / textured background** detected → hint `Gradient/textured background rgb(92,98,103) detected (95% of border), replaced with black spaces`;
  - mixed border colours → hint "No uniform background around the edges (kept as is)", the checkbox is disabled and unticked.
- **On by default** (`remove_background=True`): background cells are black spaces with no glyph, consistently across the text preview, filmstrip
  thumbnails, PNG / JPEG / GIF / MP4 / HTML / Shell and Python script. Unticking changes the hint to "…, currently not removed", restores the
  background as ordinary characters and notes in the status bar that background removal is off; ticking it again restores the removal. The preference
  carries over to files loaded later, and the checkbox is temporarily disabled during an export.
- For `test/meme.gif` (a plush toy on a softly lit blue-grey desk), all 30 frames are recognised as a gradient / textured background (background colour
  around `rgb(86–92, 97–99, 93–104)`, covering 91 %–96 % of the border), roughly 80 %–87 % of cells become black spaces, and the toy, the long shadow
  to its left and the desk reflection all remain as characters; the small green bar at the bottom right and the slightly warm bottom edge remain because
  they differ from the background by more than the tolerance. Solid-border material (`example_animation.gif` on white, `flower_example.gif` on a dark
  backing) behaves as before.

### Manual erase (area / colour)

Automatic background removal only handles "same colour all around the border"; anything unwanted inside the subject (leftover shadow, small corner
objects, a decorative colour) can be removed by hand:

- **Where**: the *Erase* row at the bottom of *Adjustments* has two mutually exclusive tools, *Area erase* and *Color erase*, plus *Undo* and
  *Clear all* buttons. Tools are disabled until a file is loaded and while exporting; loading another file clears every erase rule, so nothing leaks
  into the new file.
- **Area erase**: tick it, then press and drag on the preview (text mode). Cells under the drag are highlighted in grey as a selection and cleared on
  release; cleared cells become black spaces (character `" "`, colour `(0, 0, 0)`, no glyph) and the status bar reports
  "Erased area: rows r0–r1, columns c0–c1 (n cells)". The selection is stored as normalised `(left, top, right, bottom)` in `ConversionSettings.erase_rects`,
  so it still covers the same part of the picture after changing *Width*.
- **Color erase**: tick it and click any character cell in the preview. The tool reads that cell's colour in the **original picture** (the scaled source
  image, unaffected by brightness / contrast / previous erases) and then clears every cell in the frame within `ERASE_COLOR_TOLERANCE = 24` per channel
  of that colour — not only the clicked area, and without requiring a connection to the border — so a whole colour family (subject, shadow or
  decoration) disappears together. The status bar reports "Erased colour rgb(r,g,b): n cells of similar colour turned into black spaces". Clicking the
  same colour twice is refused with a hint that it is already in the erase list. Already-erased cells can still be picked (the original colour is read),
  which makes it easy to remove several colours in a row.
- **Undo / Clear all**: *Undo* reverts the most recent area or colour erase one at a time in reverse order and restores the picture exactly; *Clear all*
  drops every manual erase at once and returns to the automatic result.
- **Only the selected cells are affected**: erasing turns only the cells in the hit mask into spaces and black; every other cell keeps the same
  character, colour and atlas index as without erasing (asserted cell by cell in the unit tests), and automatic background removal is unaffected. Source
  files are opened read-only, and their bytes are unchanged after export.
- **Identical in every output**: the rules are part of `ConversionSettings`; the preview, filmstrip thumbnails (the signature includes the erase rules,
  so edits redraw them), frame-by-frame playback and all seven exports call the same `frame_to_ascii`, so results always agree.
- **Interaction details**: `Esc` cancels the current erase tool (existing erases stay); starting playback, dragging the timeline playhead or starting an
  export leaves the erase tool automatically; erase works in the text preview and is exited (with the selection highlight removed) when the preview
  switches to bitmap mode. Color erase matches against the original colours in both colour and mono modes, so it works in mono mode too.
- Erase rules are validated in `ConversionSettings.validated()`: rectangle coordinates are clamped to 0–1 and sorted, degenerate rectangles dropped,
  colours clamped to 0–255 and deduplicated.

---

## 3. Input support

| Type | Formats | Reader |
| --- | --- | --- |
| Still images | PNG, JPG, JPEG, WEBP, BMP, single-frame GIF | Pillow |
| Animated images | animated GIF, animated WebP, APNG (any image with more than one frame) | Pillow, frame by frame with compositing (backend *Pillow animation*; treated as animation by both the UI and every export) |
| Video | MP4, MKV, AVI, MOV, WebM | FFmpeg decoded to a frame sequence; OpenCV / imageio as fallbacks |

Edge cases that are handled:

- **Animation detection**: `probe_animated_image()` reads `n_frames`; anything above 1 is treated as motion (`kind="video"`, backend *Pillow
  animation*, no audio track), gets the timeline and all animated export formats. A GIF / WebP / APNG with a single frame stays a still image.
- **Animated frame delays**: the average frame rate is computed from the per-frame delays (e.g. 18 frames in 0.9 s → 20.00 fps); frames with a delay of
  0 or below 20 ms (browsers usually treat them as 100 ms) are counted as `ANIMATED_DEFAULT_DELAY_MS = 100 ms` and a note is shown; when delays differ,
  the animation is flagged as variable frame rate (VFR), processed at the average fps and a note is shown.
- **Videos without audio**: converted normally, with the status note "the input video has no audio track; it will be converted to a silent animation".
- **Variable frame rate (VFR)**: when `avg_frame_rate` and `r_frame_rate` from ffprobe or `ffmpeg -i` differ by more than 5 %, the input is treated as
  VFR, normalised to the average fps and reported in the UI.
- **Very long videos**: the default frame limit is `DEFAULT_MAX_FRAMES = 1800`; beyond it a confirmation dialog appears (only the first 1800 frames are
  processed) and the status bar notes the truncation; exports likewise process only the first 1800 frames.
- **Images with an alpha channel**: composited onto black before conversion — transparent areas are either detected as background (black spaces) or
  mapped to sparse glyphs coloured `(0, 0, 0)` that are invisible on the pure black canvas; white-backed characters never appear.
- **Unreadable frame rate**: assumed to be 25 fps and noted.
- **Frame limit**: `DEFAULT_MAX_FRAMES = 1800` applies to animated images too; the timeline shows at most the first 1800 frames and the trim range cannot
  exceed that limit.
- **Maximum file size (5 MB by default)**: `converter.MAX_INPUT_FILE_MB = 5`, enforced centrally by `check_input_file_size()` at the entry of
  `media_kind()`, so the file picker, drag-and-drop, `load_preview()`, `prepare_source()` and exports all honour it. Oversized files raise
  `AsciiAnimationError`; the UI shows a *Cannot open file* dialog and puts `File too large: clip.mp4 is 6.5 MB, exceeding the 5 MB limit.` in the status
  bar (translated into all nine languages). Set the `ASCII_ANIMATION_MAX_INPUT_MB` environment variable before launching to raise or lower the limit
  (decimals allowed, e.g. `12.5`; invalid values fall back to 5). The file info area also shows the current limit ("Maximum file size: 5 MB."). The
  limit applies to input files only; exported files are not restricted.

---

## 4. Output formats (seven)

| Format | Description |
| --- | --- |
| **PNG** | The selected frame (the frame under the timeline playhead; for a still image, the only frame) rendered as an HD bitmap: 16×32 px per character (100 columns → 1600 px wide) using a pre-rendered bold monospace glyph atlas blended with NumPy |
| **JPEG** | Same logic as PNG with adjustable quality (1–100, default 90, `subsampling=0` keeps coloured glyph edges crisp) |
| **GIF** | Frames rendered and assembled into an animation (selected range only). Frame delays follow the input frame rate (GIF has 10 ms granularity and a 50 fps cap; deviations are reported). Videos prefer FFmpeg (`palettegen`/`paletteuse` in a single-pass pipeline); without FFmpeg, for animated images or stills, Pillow is used |
| **MP4** | Frames in the selected range rendered as 16×32 px-per-character HD bitmaps and encoded by FFmpeg as H.264 (`libx264`, `yuv420p`, adjustable `-crf`, `+faststart`) at the input frame rate. If the input has an audio track and *Keep original audio* is ticked, the original audio (from `trim_start / fps`) is muxed back as AAC (192 kbps); with no audio track or the option unticked the output is a silent MP4. Audio/video duration mismatch is kept within 0.1 s (see below) |
| **HTML** | A single self-contained `.html` with no external resources; every frame (selected range only) is embedded run-length encoded and drawn with a `monospace` font and `<span style="color:rgb(r,g,b)">` on a pure black `#000000` page with no cell backgrounds (background cells are spaces). Includes play/pause, previous/next frame, a progress bar and `Space` / `←` / `→` shortcuts |
| **Shell** | An executable `.sh` (chmod 755) with the frames (selected range only) embedded as `frame_N()` functions, played with `clear` + `printf '%b\n'` and paced by `sleep "$FRAME_DELAY"`. Loops by default; `bash file.sh --once` plays a single pass |
| **Python Script** | A standalone `.py` player: running it opens a **Tk window** playing the coloured character animation (bitmap compositing; `Esc` / `Space` / `F11`), while `--term` switches to ANSI terminal playback (`print` + `time.sleep`, standard library only, optional `colorama`). Frame data (selected range only) is embedded at the top of the file as Python literals; supports `--fps`, `--loop`, `--once`, `--color`, `--no-color`, `--window`, `--term` (see below) |

Shell escaping works in three layers: colour runs are first assembled into semantic strings containing real ESC bytes (foreground only,
`\x1b[38;2;r;g;bm` + text + `\x1b[0m` reset; no background colour) → because `printf '%b'` interprets literal backslashes as escapes, literal `\` is
doubled and ESC is written as `\033` → the whole thing is wrapped in POSIX single quotes, with a single quote written as `'\''`. Inside single quotes
`$`, backticks, `"` and `\` are never executed, so `$()`, `'`, `"`, `\` in a custom charset cannot cause command injection. Playback needs a terminal
with 24-bit true-colour foreground support.

### Python script export (`exporters/python_script.py`)

The generated `.py` imports nothing from this project: top-level imports are only `argparse / os / sys / time`; `tkinter`, `PIL`, `numpy` (for window
playback) and `ctypes`, `msvcrt`, `colorama` (terminal compatibility) are imported optionally inside functions. Charset, brightness and contrast are
baked into the frame data at export time and cannot be changed at runtime.

**File layout (data at the top of the script)**

- `FPS` / `LOOP` / `COLOR` / `WINDOW` / `COLS` / `ROWS` / `CHARSET`: playback defaults baked in at export time; `CHARSET` lets the window player build
  its glyph atlas directly without scanning every frame.
- `PALETTE = (0xRRGGBB, ...)`: **compact colour encoding**. Colours used 3 or more times go into the palette and are referenced by a 1–2 character
  base-36 code (`0`–`z` for 36 single-character codes, `10`–`zz` for 1296 two-character codes); rare colours used fewer than 3 times are written
  directly as 6 hex digits `rrggbb`. The code length (1–2 vs 6 characters) distinguishes the two forms and is far more compact than `(r, g, b)` tuples or
  19-byte ANSI sequences per run.
- `FRAMES = [...]`: **deduplicated unique frames**, each a list of rows; a row is either
  - a plain string `'      '` — a blank row without colour data (background space rows cost only a short literal); or
  - a flat tuple with colour markers `('a','@@@','0','   ')` — `colour code, text, colour code, text…` alternating.
  The colour runs come from `converter.frame_color_runs(frame, levels=32)`, shared with the HTML / Shell exporters.
- `TIMELINE`: `None` when all frames are unique and played in order; otherwise `(frame index, repeat count)` pairs (run-length encoded).
  **Simple deduplication**: identical frames (adjacent or across segments, e.g. looping animations) are stored once and `TIMELINE` records how many ticks
  each frame plays, so total duration (tick count) and frame rate stay exactly the same.

**Playback logic and command line**

```bash
python player.py                 # opens a Tk window by default (Esc closes, Space pauses, F11 fullscreen)
python player.py --loop          # loop playback (window or terminal); Ctrl+C stops terminal playback
python player.py --fps 30        # override the frame rate (must be positive, otherwise exit code 2)
python player.py --term          # play in the terminal with ANSI (clear + print + sleep)
python player.py --window        # force the Tk window (exit code 1 if no window can be created; no silent fallback)
python player.py --color         # force 24-bit colour (colour bitmap in the window, ANSI true-colour in the terminal)
python player.py --no-color      # no colour: white glyphs in the window, plain characters in the terminal
python player.py --once          # scripts that loop by default play a single pass
```

**Tk window playback (default mode)**

- **Rendering**: at startup each character of `CHARSET` is rasterised once into a coverage atlas using a monospace font (Consolas / Menlo /
  DejaVu Sans Mono etc.; override with `ASCII_ANIMATION_FONT`). Every frame decodes its runs into character indices and a colour array and NumPy
  composites the whole bitmap in one pass (pure black background + coloured glyphs, the same logic as GIF/MP4 export), which is then placed in a Tk
  `PhotoImage`. There is no per-character Canvas drawing, so a 100×89 frame with about 6000 colour runs still holds a steady 24 fps.
- **Window sizing**: the character cell size is chosen from the screen size (capped at roughly one million pixels per frame to keep the frame rate),
  and the window is centred; resizing keeps the picture centred; on Windows DPI awareness is declared first so scaled displays stay sharp.
- **Interaction**: `Esc` closes, `Space` pauses / resumes, `F11` toggles fullscreen; after a single pass the last frame stays and the title gains
  `(finished - Esc to close)`. Frame scheduling uses `root.after()` and drops frames when behind to stay real-time without accumulating delay.
- **Dependencies and fallback**: window playback needs the standard-library `tkinter` plus the installed `Pillow` and `NumPy` (which this tool already
  requires). If any is missing, there is no graphical display or no window can be created, the script prints `falling back to terminal playback` to
  stderr and switches to the terminal automatically; an explicit `--window` instead fails with exit code 1. `--term` always uses the terminal path.

**Terminal playback (`--term` or when no window is available)**

- **Clearing**: in a real terminal it emits ANSI `\033[H\033[2J` (and hides the cursor with `\033[?25l` during playback, restoring `\033[0m\033[?25h`
  at the end); old Windows consoles without VT support fall back to `cls`; when stdout is redirected to a pipe or file nothing is cleared and no escape
  sequences are emitted beyond separators.
- **Frame rate**: each frame has a deadline computed from `time.perf_counter()`; after `print(..., flush=True)` the script sleeps for the remaining
  time, so long playback never drifts.
- **Windows terminals**: `_enable_windows_vt()` turns on `ENABLE_VIRTUAL_TERMINAL_PROCESSING (0x0004)` and `ENABLE_PROCESSED_OUTPUT (0x0001)` through
  `GetConsoleMode` / `SetConsoleMode`; on failure it tries `colorama.just_fix_windows_console()` / `colorama.init()` (optional dependency); if none is
  available it degrades to colourless output rather than printing raw escape sequences. Linux / macOS terminals use ANSI directly; `NO_COLOR` is
  respected.
- **No mojibake**: the script is UTF-8 (with `# -*- coding: utf-8 -*-`), Windows consoles go through Python's UTF-16 console API, and when stdout is
  redirected it is reconfigured to UTF-8 so non-ASCII charsets (e.g. `汉字`) come out intact.
- **Cancellation**: exports check the cancel event for every frame and leave no partial file behind (atomic writes).

### MP4 export pipeline (two-step)

`exporters/mp4.py` splits "render + encode" and "audio mux" into two steps to make debugging and diagnosis easy:

1. **Render + encode the silent video**: ASCII frames are rendered to RGB bitmaps and piped into FFmpeg as `rawvideo`:
   `-f rawvideo -pix_fmt rgb24 -s WxH -framerate N/D -i - -an -c:v libx264 -preset medium -crf 23 -pix_fmt yuv420p -r N/D -movflags +faststart`
   (16×32 character cells make both dimensions even, as yuv420p requires).
2. **Audio mux** (only when the input has audio and *Keep original audio* is ticked):
   `-i silent.mp4 [-ss trim_start_seconds] -i original -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -af apad -shortest -movflags +faststart`
   (`-ss` is added before the second `-i` only when the timeline trim has `trim_start > 0`, taking audio from `trim_start / fps`). The video stream is
   copied without re-encoding; `apad` + `-shortest` align the audio length exactly with the rendered video — longer audio is cut, shorter audio (e.g.
   after a long video was truncated by the frame limit) is padded with silence, so the A/V duration mismatch stays far below 0.1 s. After muxing,
   ffprobe (or `ffmpeg -i`) verifies that the output really has an audio stream and that the A/V duration difference is within
   `MP4_AV_TOLERANCE = 0.1` s.

Other details:

- **Frame rate**: the output frame rate is taken from the input video (rational approximation, e.g. 30000/1001); still images export a single-frame silent
  MP4 at 25 fps.
- **VFR input**: frames are decoded one by one and re-timed to a constant frame rate at the detected average fps, matching the original duration, with a
  note in the message.
- **No FFmpeg**: raises the explicit error "FFmpeg not found, cannot export MP4. Install FFmpeg and add it to PATH, or run pip install imageio-ffmpeg and
  retry." The UI shows an error dialog; it never fails silently and never leaves a partial file.
- **Cancellation**: cancelling during either the render or the mux stage terminates the FFmpeg child process and removes temporary files; existing
  output files are untouched.
- **Audio detection**: during probing, `converter.py` decides `has_audio` via ffprobe (`codec_type == "audio"`) or the `Audio:` stream in `ffmpeg -i`
  output; `probe_streams()` / `has_audio_stream()` can further read the output file's codecs, pixel format, frame rate and audio/video durations.

---

## 5. Rendering pipeline

1. **Reading**: still images → Pillow to RGB; animated images → `_PillowVideo` seeks frame by frame with Pillow and composites the full picture
   (handling disposal); videos → FFmpeg decodes through a `rawvideo rgb24` pipe at the target grid size (`scale=cols:rows:flags=area`), with
   `-fps_mode passthrough` to keep every original frame (automatically dropped and retried on FFmpeg < 5.1).
   **Frame ranges**: `prepare_source()` truncates at `DEFAULT_MAX_FRAMES`, then `resolve_frame_range()` clamps `ConversionSettings.trim_start` /
   `trim_end` (0-based, inclusive) to the available range; `FrameSequence(start_frame=...)` makes each backend start at that frame (FFmpeg uses input
   `-ss (start-0.5)/fps` for accurate seeking, OpenCV / imageio skip the first `start` frames, `_PillowVideo` seeks directly).
   **UI preview** uses `FrameGrabber` for random access: a thread-safe LRU cache (8 frames) plus a persistent Pillow handle; single video frames are
   decoded with FFmpeg `-ss (idx-0.5)/fps -frames:v 1`. Filmstrip, scrubbing and playback all fetch frames through it without blocking each other.
2. **Grid**: `cols = width`, `rows = round(cols × H / W × 0.5)` (character cell aspect ratio 0.5), capped at 400 rows.
3. **Character mapping** (`frame_to_ascii`, fully vectorised):
   `luminance = 0.2126R + 0.7152G + 0.0722B`; brightness / contrast adjustment is
   `lum = (lum − 127.5) × contrast + 127.5 + brightness × 255` (clipped to 0–255), giving the target brightness `t = lum / 255`.
   **Glyphs are chosen by measured ink coverage**: `glyph_coverages(charset)` uses the rendered atlas (`HD_STYLE`) to measure how much of each cell
   every character actually inks — for the default charset in the bold atlas: `@` 0.47, `%` 0.30, `#` 0.31, `*` 0.16, `+` 0.16, `=` 0.15, `-` 0.05,
   `:` 0.08, `.` 0.05 — and `glyph_index_for_luminance()` then picks, per cell, the glyph whose coverage is closest to `t`. The order of characters in
   the charset therefore no longer affects brightness (writing ` .:-=+*#%@` backwards gives the same result), and a 50 % grey is no longer mapped to
   `+` (which only inks 16 %) making the picture three times darker — the root cause of the frog failing to stand out in dark footage.
   **Colour / mono**: with `monochrome=False` (default) the glyph colour is the cell's source colour; with `monochrome=True` every glyph is white
   `(255, 255, 255)` and light and shade come from character density alone.
   **Background removal** (`remove_background=True`, on by default; every frame runs detection and stores the result in `ASCIIFrame.background_info`,
   even when removal is off, so the UI can show it and drive the toggle):
   - **Solid layer**: the median of the outermost ring of cells (first and last row plus first and last column; the whole frame for single-row / column
     images) is the candidate colour. If at least `BG_MIN_BORDER_FRACTION = 0.6` of border cells are within `BG_TOLERANCE = 6` per channel of it and
     the border is not "the same colour family drifting", it is a solid background; the final background colour is then the median of all cells within
     `BG_REFINE_RADIUS = 32` of the candidate — which lets a screen recording with a pure-black outer border and a slightly lighter terminal backing
     pick the inner colour accurately. The tolerance is deliberately small (6/255): in dark ASCII footage such as `flower_example.gif` the glyph cells
     are only slightly brighter than the backing, and a loose tolerance would erase the glyphs too.
   - **Gradient / textured layer** (`detect_background()`): if 85 % (`BG_TEXTURED_MIN_BORDER_FRACTION`) or more of the border cells lie within ±32
     (`BG_SOFT_TOLERANCE`) of the median and that covers at least 12 % more than the solid layer (`BG_TEXTURED_MIN_GAIN`), the border is one colour
     family with drifting tone (e.g. the softly lit blue-grey desk in `test/meme.gif`, cell-to-cell differences up to ~20/255). A 5-bit colour binning
     with `BG_BIN_SIZE = 8` finds the most frequent border colour cluster, its median is the seed, and the median of border cells within ±32 of the
     seed becomes the background colour; if the background family covers less than 60 % of the border there is no background.
   - **Mask** (`background_mask()`): cells within the tolerance per channel of the background colour are candidates. A solid background removes every
     candidate; a gradient / textured background removes only candidates **4-connected to the frame border** (`_border_connected()`, an explicit-stack
     flood fill), so small regions inside the subject that happen to match the background (the blue-grey details on the plush toy) are not erased.
   - Removed cells get character `" "`, colour `(0, 0, 0)`, atlas index of a space, and are marked in `ASCIIFrame.background` (a `(rows, cols)` boolean
     mask); all other cells keep their source symbol and colour. With `remove_background=False` the mask is `None` while `background_info` still records
     the detection result.
   - When border colours are not uniform (photos, strong gradients, left/right splits, noisy borders) `detect_background()` returns `None` and the
     frame is left alone. `detect_background_color()` remains as a backwards-compatible wrapper returning the background colour (with custom
     thresholds it uses the original solid-colour estimate).
   - **Manual erase** (`erase_rects` / `erase_colors`): after the automatic background mask, `erase_mask()` merges the area rectangles
     (`erase_rect_mask()`, normalised coordinates mapped to the current grid, right / bottom exclusive) and the picked colours (`erase_color_mask()`,
     whole frame, `ERASE_COLOR_TOLERANCE = 24` per channel) into a manual mask, unions it with the background mask and turns every hit cell into a space /
     `(0, 0, 0)`; cells that are not hit keep their character, colour and index. `ASCIIFrame.source_rgb` additionally stores the grid source colours
     before brightness / contrast adjustment and before erasing, for the UI colour picker (which always uses the original colours).
4. **Bitmap rendering** (`render_ascii_frame`): the pre-rendered glyph atlas (bold Consolas; 16×32 px HD cells, with `@` inking about 0.47 of a cell
   at font size 30) yields a per-cell coverage mask; each cell is blended as
   `background + (glyph colour − background) × coverage`, blended one channel at a time in float32 and emitted in a single `transpose/reshape` with no
   per-character loop. The background is fixed to pure black `BACKGROUND_RGB = (0, 0, 0)` and **no cell background is painted**; the glyph colour is
   the cell's source colour (white in mono mode). Cells marked in `ASCIIFrame.background` and space characters have their coverage forced to 0, so
   their pixels are pure black `(0, 0, 0)` — the background is "black spaces", not a texture filled with glyphs; the preview stage and HTML page
   background are `#000000` too. The picture therefore expresses light and colour purely through symbol density and symbol colour: bright, vivid areas
   are dense bright glyphs, dark areas are sparse dark glyphs that melt into the black background.
5. **Colour runs** (`frame_color_runs`): source colours are quantised to 32 levels and merged into runs `(r, g, b, text)` of equal colour, shared by the
   preview, HTML and Shell exporters (foreground only, never a background colour); background cells are space runs of colour `(0, 0, 0)` that leave no
   ink in HTML / Shell / preview.

### Loading large files and "Play selection" performance

The whole path was optimised for multi-megabyte material (`test/videoplayback.mp4` 3.4 MB, `test/videoplayback.webm` 23.7 MB,
`test/ninjafrog_ascii.gif` 10 MB):

| Stage | Optimisation | Measured effect |
| --- | --- | --- |
| Animated image probe | `_probe_gif_fast()` parses GIF headers / control extensions / image descriptors byte by byte to count frames and delays instead of decoding every frame with Pillow (results identical to Pillow; WebP / APNG still go through Pillow) | `ninjafrog_ascii.gif` load **19.0 s → 0.2–0.4 s**; probing 13 sample GIFs takes ≤ 13 ms each |
| Animated frame decode | `_pil_to_grid_rgb()` premultiplies alpha and resizes straight to the target grid with `BOX` / `BILINEAR`, replacing "convert the whole frame to RGBA → composite → resize" | 2160×3834 GIF: about **440–510 ms → 93 ms** per frame (max pixel difference ≤ 1) |
| Bitmap render | `render_ascii_frame()` blends one channel at a time in float32 instead of building a full `(rows, cols, cell_h, cell_w, 3)` float tensor | 100×89 frame **56–115 ms → 24 ms**; 240×213 frame **623 ms → 265 ms** (pixel-identical) |
| Playback pipeline | Decode thread `_playback_worker` → render thread `_play_render_worker` (render + preview bitmap scaling) → UI thread only swaps a `PhotoImage`; queues keep only the newest frame and drop stale ones; `PREVIEW_PLAY_MAX_FPS = 30` cap | 3.4 MB MP4: **110–114 frames shown in 4 s (27.5–28.5 fps)**, Tk heartbeat avg 15.5–16.3 ms / max 21.7–22.1 ms; 23.7 MB WebM: 109–113 frames (27–28 fps), max 30.4–32.2 ms |
| Preview scaling | `_fit_preview_bitmap()` scales once to the stage size and zoom factor, using `BOX` at ratios ≤ 0.6 and `BILINEAR` otherwise | 2160×3834 → 0.75× **264 ms → 116 ms** |
| Widget refresh | `_update_background_state()` / `_update_erase_state()` cache the last widget state (`_bg_widget_key` / `_erase_widget_key`) and touch no Tk widget when nothing changed; the Python size estimate is skipped during playback | removes a per-frame sidebar relayout that pushed Tk timers to ~50 ms; timers are back to 16.7 ms |
| Filmstrip | Thumbnail generation pauses during playback (`_thumbs_done` marks completion) and resumes automatically 200 ms after stopping; existing thumbnails are reused; animated images skip the last-frame verification | playback no longer competes with thumbnail work for the GIL / CPU |

The playback threads only run numpy and Pillow code (never holding the GIL for long), and the Tk main thread does nothing per frame except build one
`ImageTk.PhotoImage` and call `configure` once. When the material itself is enormous (e.g. a 4K video at 240 columns × 213 rows renders in about
185 ms per frame), the playback frame rate drops naturally to what rendering can sustain (about 5 fps), but the UI stays responsive (worst heartbeat
22.7 ms) — buttons never stop reacting and the window never freezes.

---

## 6. FFmpeg dependency and fallbacks

Lookup order (`find_ffmpeg` / `find_ffprobe`):

1. environment variables `ASCII_ANIMATION_FFMPEG` / `FFMPEG_BINARY` (ffprobe: `ASCII_ANIMATION_FFPROBE` / `FFPROBE_BINARY`)
2. system `PATH`
3. the executable bundled with `imageio-ffmpeg`; for ffprobe, also the directory next to ffmpeg

Without ffprobe, the stderr of `ffmpeg -i` is parsed to obtain resolution, frame rate, frame count and audio-track info.

Video decoding backends (`ASCII_ANIMATION_BACKEND`):

| Value | Behaviour |
| --- | --- |
| `auto` (default) | try FFmpeg → OpenCV → imageio in order |
| `ffmpeg` / `opencv` / `imageio` | use only the named backend |

- With no FFmpeg at all: `pip install opencv-python-headless` or `pip install imageio` (if neither is installed, video input is unavailable while still
  images and PNG / JPEG / GIF / HTML / Shell export keep working, GIF via Pillow; **MP4 export requires FFmpeg** and reports a clear error instead of
  failing silently).
- GIF writer only: `ASCII_ANIMATION_GIF_WRITER=pillow` forces Pillow, `=ffmpeg` forces FFmpeg (an error if not found).
- Rendering font: system monospace fonts such as `consola.ttf` / `consolab.ttf` are looked up by default; `ASCII_ANIMATION_FONT` names a specific file.

| Environment variable | Effect |
| --- | --- |
| `ASCII_ANIMATION_FFMPEG` / `FFMPEG_BINARY` | path to ffmpeg |
| `ASCII_ANIMATION_FFPROBE` / `FFPROBE_BINARY` | path to ffprobe |
| `ASCII_ANIMATION_BACKEND` | `auto` / `ffmpeg` / `opencv` / `imageio` |
| `ASCII_ANIMATION_GIF_WRITER` | `auto` / `ffmpeg` / `pillow` |
| `ASCII_ANIMATION_FONT` | monospace font file for the glyph atlas |
| `ASCII_ANIMATION_TEST_BASH` | POSIX bash used by the tests to execute `.sh` scripts |
| `ASCII_ANIMATION_MAX_INPUT_MB` | maximum input file size in MB (default 5, decimals allowed; invalid values fall back to 5) |

---

## 7. Project structure

```
ascii-animation-tools/
├── main.py              # entry point: DPI awareness, optional input file and --lang argument, starts the UI
├── ui.py                # Tkinter UI: theme/DPI, fullscreen fixed layout, live 9-language switch, preview & zoom, ASCII timeline (filmstrip/frames/trim/playback), background export thread + queues
├── i18n/
│   ├── __init__.py      # language registry (default en, 9 languages), t() translation with placeholders, localize_runtime() template matching for core messages
│   ├── _en.py           # English (302 entries)
│   ├── _es.py           # Español
│   ├── _fr.py           # Français
│   ├── _de.py           # Deutsch
│   ├── _ja.py           # 日本語
│   ├── _zh_tw.py        # 繁體中文
│   ├── _ko.py           # 한국어
│   └── _ar.py           # العربية
├── converter.py         # core: format detection, animated-image probe (Pillow animation), FFmpeg/OpenCV/imageio readers, FrameGrabber random access, trim ranges, character mapping, background detection, manual erase (rects / colours), atlas rendering, stream probing, input size limit
├── exporters/
│   ├── __init__.py      # export format registry, path normalisation, atomic writes, export_media dispatch
│   ├── png.py           # HD PNG
│   ├── jpeg.py          # JPEG (adjustable quality)
│   ├── gif.py           # animated GIF (FFmpeg pipeline / Pillow fallback)
│   ├── mp4.py           # MP4 (libx264 / yuv420p, two-step: silent video + original-audio AAC mux)
│   ├── html.py          # standalone HTML player
│   ├── shell.py         # executable Shell player script
│   └── python_script.py # standalone Python player (palette short codes, frame dedup, TIMELINE, size estimate)
├── tests/
│   ├── test_core.py     # unit tests for the core and all seven exports (44 tests)
│   ├── test_i18n.py     # i18n unit tests (22 tests: catalog keys/placeholders across 9 languages, translation and fallback, core message localisation, --lang parsing, ui.py literal coverage)
│   └── test_ui_smoke.py # UI smoke tests (16 tests: fullscreen fixed window, live 9-language switch, preview, all-format export, MP4 options and two-stage progress, Python options and size estimate, mono mode, background-removal toggle, manual erase (area / colour / undo / export), animated timeline frames/trim/playback, preview zoom, truncation prompt, cancel, size limit, playback responsiveness)
├── requirements.txt
├── LICENSE              # MIT License
├── .gitignore
└── README.md
```

---

## 8. Tests

```bash
cd ascii-animation-tools
python -m unittest discover -s tests -v
```

82 tests in total (44 core + 22 i18n + 16 UI smoke), covering charset validation, grid computation, character mapping with brightness / contrast,
**glyph selection by measured coverage** (mid-grey lands on `@`, charset order independent, single-character charsets), **mono mode** (white glyphs /
black background / grey-consistent exported bitmap), colour runs, atlas rendering, reading every image format, **animated images treated as motion**
(multi-frame GIF / WebP / APNG → `kind="video"`, Pillow animation backend, zero delays treated as 100 ms, differing delays flagged VFR, single-frame GIF
stays still), **random access and trimming** (`FrameGrabber` random access matches sequential decoding frame by frame, `trim_start/trim_end` validation
and clamping, trimmed animated GIF exports only the selected frames and reports "Trimmed", FFmpeg seek accuracy on trimmed video, trimmed MP4 audio cut
from the trim start), **background removal as black spaces** (white / dark backgrounds, low tolerance keeps glyph cells, non-uniform borders untouched,
PNG corner pixels pure black, HTML background rows all spaces; **gradient / textured backgrounds**: ±18/255 border tone drift still recognised as
"gradient / textured background", only border-connected cells of the same family removed, same-coloured patches and dark shadows inside the subject kept,
`background_info` recorded when removal is off, `ConversionSettings(remove_background=False)` removes no cells and all remaining cells are identical to
the enabled case, strong gradients / left-right splits / interleaved colours / noisy borders not misjudged, end-to-end through GIF reading),
**manual erase** (rectangle mask geometry and mapping on a smaller grid, colour erase removes the same colour family while keeping colours outside the
tolerance, rule validation (clamp / sort / dedupe), manual erase coexists with automatic background removal, still available with background removal off,
erased cells black in mono mode while the rest stay white, `PreviewData.make_frame` and PNG / animated GIF exports share the same rules, erased cells pure
black while all others are identical to the unerased case), three video backends, VFR detection, frame-limit truncation, PNG/JPEG/GIF/HTML/Shell/MP4/
Python Script exports (including `node --check` for HTML, byte-exact replay of Shell scripts in real bash plus command-injection checks, and running
Python scripts in a "standard library only" environment), cancellation leaving existing output intact, progress callbacks, and in the UI: **fullscreen
fixed window** (fullscreen at launch, `resizable(False, False)`, `minsize`/`maxsize` equal to the screen size, no F11 / windowed mode, Esc only stops
playback), **live 9-language switching** (English default, placeholder / status / file info / buttons / format hints / timeline copy / range hints / zoom
hints updated per language, the "Fit to window" label mapped back to the internal value in Arabic, unknown language labels reset), preview interaction,
all-format background export, MP4 options (audio checkbox disabling logic, CRF dropdown) and two-stage progress, Python options (colour / loop / window
checkboxes, size estimate changing with width, disabled while exporting), mono mode (radio switching, preview and PNG export grey-consistent, Python
colour checkbox disabled in sync), **background-removal toggle** (checkbox disabled with a hint before loading / on gradient images, auto-ticked with the
"gradient / textured background… replaced with black spaces" hint after loading a textured GIF, corner cells black spaces while the subject, same-coloured
patches and shadows inside the subject stay, unticking restores characters with a "currently not removed" hint synced to `ConversionSettings`, ticking
restores removal, PNG corner pixels switch between pure black and inked with the toggle, the off preference persists across files, disabled again in the
placeholder state), **manual erase** (disabled with a hint initially, dragging an area in the preview erases only cells inside it while all other cells'
characters / colours / indices are identical to the baseline, `source_rgb` unchanged, clicking a colour erases all cells of that colour and repeated picks
are refused, `Esc` cancels the tool but keeps the rules, `Undo` restores one by one and `Clear all` restores everything, PNG export shows pure black in
erased pixels and ink elsewhere, source file bytes unchanged, switching files clears the rules, animated GIF erase rules enter the filmstrip signature
and trigger thumbnail redraw, playback exits the erase tool, erase buttons and hints translated after switching language), **timeline** (multi-frame GIF
enters the timeline and shows Pillow animation, filmstrip thumbnails generated, scrubbing preview and playhead / counter in sync, keyboard ←/→/Shift/Home,
I/O in / out points with "Current frame only" / "Reset range", trimmed GIF exports only the selected frames, single-frame PNG pixel-identical to the
selected frame, playback loops only the selected range, setting changes after stopping return to the text preview, still images hide the timeline),
**preview zoom** (default "Fit to window", 50 % halves the font size while content and column count stay the same, −/＋ and the wheel step through
presets, bitmap preview scales with the zoom, zoom persists across files without affecting width), truncation prompt and cancel.

**Performance and upload limit** (5 new tests):

- Core `test_fast_gif_probe_matches_pillow`: the block-level GIF probe (`_probe_gif_fast`) matches Pillow's frame-by-frame reading exactly (frame count,
  duration, frame rate, loop flag) on GIFs with uniform frames, mixed zero delays, disposal and no-loop extensions; still GIFs return `None` to fall
  back to the Pillow path.
- Core `test_grid_decode_matches_full_size_compositing`: `_pil_to_grid_rgb` (premultiplied alpha, then resize straight to the target grid) differs by at
  most 1 in the maximum pixel value from the old `fit_array_to_grid(_pil_to_rgb(...))` across RGBA / RGB / palettised-with-transparency at 4 target sizes.
- Core `test_input_file_size_limit`: default limit 5 MB, `ASCII_ANIMATION_MAX_INPUT_MB` override (decimals and invalid-value fallback),
  `media_kind` / `load_preview` / `prepare_source` all raising `AsciiAnimationError` for oversized files.
- UI `test_oversize_file_is_refused`: a 6 MB sparse file is refused by `load_file`, the status bar says "File too large" and "5 MB", an error dialog is
  shown, the same file is accepted after raising the environment variable, and a normal file still loads afterwards.
- UI `test_playback_stays_responsive_on_large_files`: plays `test/videoplayback.mp4` (3.4 MB), `test/videoplayback.webm` (23.7 MB) and
  `test/ninjafrog_ascii.gif` (10 MB) for 1.5 s through the real Tk event loop (temporarily lifting the upload limit for the test), asserting load < 5 s,
  at least 2 frames rendered, the preview in bitmap mode and a worst-case main-thread heartbeat gap < 0.15 s; skipped automatically when the files are
  absent.

i18n tests (`tests/test_i18n.py`, 22 tests): nine language codes / native names / English default, the eight catalogs sharing the English key set, every
translation non-empty with the same placeholder set as the source, the English catalog genuinely translating everything except the progress format
`{stage} · {current} / {total}`, `t()` placeholder filling and template retention on missing arguments, `ValueError` for unknown languages, missing
translations falling back to English and then to the Chinese source, `localize_runtime()` for exact messages / template messages (export results,
trim notes, progress stages, validation errors, the file-too-large message) / captured sub-phrases ("silent", "keep original audio", "with audio (AAC)"),
unknown text returned unchanged, all 99 placeholder templates matching their own shape in all 8 languages, `main._parse_args` handling `--lang CODE` /
`--lang=CODE` / positional arguments, unknown language exit code 2, and an AST audit that every `t()` / `_reg_text()` / `_set_status_t()` / card and
slider title literal in `ui.py` exists in the catalog and that all `FORMAT_HINTS` values are translated.

MP4 tests verify: a video with audio exports `h264` + `aac` streams, `yuv420p` pixel format, frame rate matching the input, A/V duration difference
≤ 0.1 s, audio alignment on truncated video, no audio stream when the input has no audio or "Keep original audio" is off, the extra audio check for the
OpenCV backend, VFR input normalised to the average frame rate, single-frame MP4 from a still image, and a clear error when FFmpeg is missing.

Python script tests actually run the exported `.py` in a temporary directory with `python -I -S` (isolated mode, no site, third-party packages
unimportable): `FRAMES` position at the top and top-level imports limited to the standard library (AST check), 12 frames printed line by line matching
`frame_to_chars`, `--color` emitting only `\x1b[38;2;r;g;bm` and `\x1b[0m` and being byte-identical to `--no-color` once escapes are stripped, `--fps`
changing the actual duration (24 fps ≈ 0.5 s for 12 frames) and invalid `--fps 0` returning code 2, `--loop` playing at least two passes in a row,
`COLOR/LOOP` defaults baked in and overridden by `--color/--once`, a still video's 6 frames deduplicated to 1 embedded frame while `TIMELINE = ((0, 6),)`
still plays all 6 ticks, the estimated size within 0.6–1.6× the real size, and charsets containing quotes / backslashes / `$` / backticks / Chinese
surviving `repr()` escaping unchanged.
Window playback tests: `WINDOW = True/False` and `CHARSET` baked into the script, a standard-library-only environment prompting and falling back to
terminal playback, explicit `--window` returning code 1 without printing characters when no window can be opened, and `python_window=False` defaulting
to the terminal; on a machine with a Tk display plus Pillow and NumPy, window playback is actually started for 2.5 s to confirm it neither crashes nor
falls back.

- Shell script execution checks need POSIX bash: Git Bash is preferred on Windows and the check is skipped when none is found; HTML syntax checks need
  `node` and are skipped when missing.
- The tests generate the sample images / videos they need (using FFmpeg or the OpenCV / imageio backends).
- If ffprobe is unavailable, `probe_streams()` falls back to parsing `ffmpeg -i` (using container durations for audio and video); set
  `ASCII_ANIMATION_FFPROBE` to enable exact per-stream duration checks.

---

## 9. FAQ

- **`ModuleNotFoundError: No module named 'tkinter'`**: the current Python lacks Tk; on Windows / macOS use the official installer, on Linux run
  `sudo apt install python3-tk`.
- **A video will not open**: make sure `imageio-ffmpeg` is installed, or install `opencv-python-headless` / `imageio` as a fallback; you can also point
  `ASCII_ANIMATION_FFMPEG` at an existing ffmpeg.
- **Shell script colours look wrong**: the script uses 24-bit true-colour ANSI foreground sequences (no background colours); use a terminal with
  truecolor support such as Windows Terminal, iTerm2 or GNOME Terminal — old consoles may only show 16 colours or no colour.
- **GIF frame rate differs slightly from the input**: GIF frame delays have 10 ms granularity and a 50 fps cap; the export message reports the actual
  frame rate.
- **How does the background turn into black spaces?** Each frame inspects the outermost ring of cells (solid colour first, then "same colour family with
  drifting tone"), and cells judged to be background are emitted as spaces with colour `(0, 0, 0)` and no glyph — so in PNG/JPEG/GIF/MP4 those pixels
  are pure black `(0, 0, 0)`, and the HTML page background and preview stage are `#000000` too. Whether the source has a white background
  (`example_animation.gif`), a dark backing (`flower_example.gif`, the terminal background in `example.mov`) or a softly lit blue-grey desk
  (`test/meme.gif`), the result is black plus subject glyphs only. To keep the background, untick *Remove background* in *Adjustments → Background*.
- **Why was no background removed from my image?** Background removal only activates when at least 60 % of the border cells share one colour (within
  6/255 for solid, or within ±32 for gradient / textured backgrounds). Photos, strong gradients, left/right splits and full-bleed illustrations with
  non-uniform borders keep every glyph (the canvas is still pure black), and the checkbox shows "No uniform background around the edges" and is disabled.
  This is a deliberate trade-off so large areas of similar colour in a photo are never mistaken for background and wiped out.
- **White parts of the subject vanish on white-backed material**: solid backgrounds are matched by "same colour as the background", so areas identical to
  the background (e.g. the white inner side of the headband in `example_animation.gif`) become black spaces as well; to keep them, use a subject colour
  different from the background or material with a non-solid border.
- **Where did the background of `meme.gif` go, and why are the shadow and reflection still there?** The desk is the same colour family with a gradient,
  so after detection as a "gradient / textured background" only **border-connected** cells within ±32 of the background colour are removed: the desk
  becomes black spaces while the plush toy, the long shadow to its left (more than 50 darker than the desk) and the desk reflection (brightness and hue
  differ from the desk beyond the tolerance) stay as glyphs, which makes the character stand out. The small green bar at the bottom right and the
  slightly warm bottom edge also stay because they are outside the tolerance; if they bother you, lower *Brightness* or reduce *Width* before exporting.
  Regions inside the subject that happen to match the background colour (the blue-grey details on the toy) are not removed because they are not connected
  to the border.
- **How do I remove unwanted parts / a certain colour from the picture?** In *Adjustments → Erase* tick *Area erase* and drag a rectangle over the preview,
  or tick *Color erase* and click the colour you want gone — every character cell within ±24 per channel turns into a black space. Erasing only changes
  the selected cells, keeps every other character and colour, and never modifies the source file; *Undo* steps back one edit at a time and *Clear all*
  restores the automatic result, while `Esc` cancels the active tool. The rules apply to the preview, timeline thumbnails and all export formats alike,
  and are cleared when you switch files.
- **Can colour erase delete other colours / affect other cells?** Colour matching compares each channel against a tolerance of 24, so colours outside it
  are never erased; erased cells merely become spaces and black, and every other cell stays identical (asserted cell by cell in the unit tests);
  automatic background removal is not affected either. Erase rules live only in the current session's settings; source files are never written to.
- **I want to remove the shadow too**: this tool only removes regions matching the surrounding background colour family and does not detect shadows on
  purpose. Try raising contrast / brightness so the shadow separates from the background, click it away with *Color erase*, or use a PNG with an alpha
  channel (transparent areas become black spaces once composited onto black).
- **The picture looks too dark / dark details are hard to see**: character mapping is calibrated by measured ink coverage (mid-tones land on dense glyphs
  such as `#`/`%`/`@`), so dark footage no longer collapses into sparse dots; if you still want to lift or deepen the background, adjust *Brightness* /
  *Contrast*, or use a denser charset (e.g. `@%#&8$Q0OZmwqpdbkhao*+=-:;,. `). Remember that the average cell brightness of glyph-only ASCII is capped
  by the densest glyph's coverage (about 47 % in the bold atlas); very bright areas are expressed by "dense glyphs + bright colour", not by filled blocks.
- **I want classic white-on-black ASCII art**: switch *Color* in *Adjustments* to *Mono* and every glyph turns white, with light and shade expressed by
  density alone. The mode applies to every export format (PNG / JPEG / GIF / MP4 / HTML / Shell / Python), while colour mode keeps the source pixel
  colours.
- **GIF / MP4 files got bigger after the new renderer**: with calibration, many medium-brightness glyphs that used to be squashed into sparse dots now
  appear, increasing ink area and colour count (e.g. the GIF of `test/ninjafrog.mp4` went from about 4.9 MB to about 11.4 MB). That is the direct result
  of a brighter, richer picture; to control size, reduce *Width (columns)* (GIF/MP4 pixel dimensions shrink linearly with the column count, so the
  effect on file size is stronger), switch to mono mode (a single colour, much smaller), or set the MP4 CRF to 28.
- **The input is already dark-background ASCII animation**: such material has very sparse ink, and averaging each cell dilutes the colours with the black
  background, so the conversion comes out darker than the source — an inherent loss of sampling an existing ASCII picture a second time. Background removal
  only removes cells almost exactly equal to the backing, so glyph cells are never erased and the characters of `flower_example.gif` survive intact.
- **MP4 export says "FFmpeg not found"**: MP4 requires FFmpeg; run `pip install imageio-ffmpeg`, install system FFmpeg and add it to PATH, or point
  `ASCII_ANIMATION_FFMPEG` at it.
- **The MP4 has no sound / I want a silent video**: check that the input video really has an audio track, the format is MP4 and *Keep original audio* is
  ticked; to remove sound on purpose, untick it (the hint changes to "off: silent MP4 output"). With the OpenCV / imageio backend the UI shows "audio
  unknown" and FFmpeg checks again at export time.
- **The MP4 is too large**: set CRF to 28 or reduce *Width (columns)* — bitmap dimensions shrink linearly with the column count, so size drops quickly.
- **How do I run the Python script?** Double-click it or run `python output.py` — by default it opens a Tk window playing the coloured character
  animation (`Esc` closes, `Space` pauses, `F11` fullscreen; the last frame stays after a single pass). To play in a terminal add `--term` (optionally
  with `--loop`, `--fps 30`, `--color`, `--no-color`, `--once`); or untick *Play in Tk window* in the UI so the script defaults to the terminal.
  Terminal playback needs only the Python 3 standard library; window playback additionally uses the installed `Pillow` and `NumPy` (already required by
  this tool) and prints a notice and falls back to terminal playback when they are missing.
- **The Python script does not open a window**: window playback needs `tkinter` (bundled with the official Python on Windows / macOS; `python3-tk` on
  Linux), `Pillow`, `NumPy` and a graphical desktop. The script prints the reason to stderr and switches to terminal playback (or use `--term` directly);
  an explicit `--window` exits with code 1 and reports what is missing when no window can be opened.
- **No colour in the Python script window**: check whether `--no-color` was used, or *Color output* was unticked / *Mono* colour mode was chosen at export
  time; `--color` forces colour. In terminal mode colour is only emitted to a real terminal by default; when stdout is redirected to a file or pipe it
  turns colourless automatically (so escape sequences do not pollute the text), and old Windows consoles without VT support and without `colorama` also
  degrade to colourless, avoiding garbled `←[38;2;…` output.
- **The Python script is large**: the script uses palette short codes (1–2 characters) instead of 6-digit hex colours and merges same-colour runs per
  line; identical frames are deduplicated (`TIMELINE` records repeat counts), so looping or static clips shrink noticeably. If it is still too big,
  reduce *Width (columns)* or use a shorter charset with stronger colour contrast; a 100×50, 18-frame animation converted directly from an animated GIF
  comes out at about 174 KB as a Python script, smaller than the Shell script (266 KB) and HTML (198 KB) for the same content.
- **Can the Python script keep the original audio?** No — it plays a character animation with no audio channel (the export message notes this when the
  input has audio); export MP4 if you need sound.
- **Why does an animated GIF no longer use only its first frame?** GIF / WebP / APNG files with more than one frame are always treated as animations
  (timeline, playback, trimming and every export are available). If you want just one frame, select it on the timeline, click *Current frame only*, then
  export PNG / JPEG (or any format).
- **Why is the exported PNG / JPEG frame N instead of the first frame?** PNG / JPEG export the frame under the timeline playhead; drag the playhead back to
  the first frame or click *Reset range* and pick again. All other formats export the selected range only (with *Current frame only*, GIF / MP4 / HTML /
  Shell / Python script contain just that one frame too).
- **The preview is too large / too small**: the *Preview zoom* control at the top right of the preview defaults to *Fit to window*, which scales the
  whole picture into the preview area automatically; you can also pick 25 %–200 %, click `−` / `＋` or use `Ctrl + mouse wheel`. Zoom only affects the
  display — the exported character width is always *Width (columns)* on the left — so there is no need to export or change the width just to see the
  whole picture.
- **Timeline thumbnails start as frame-number placeholders**: the filmstrip thumbnails are ASCII art rendered on a background thread with the current
  settings (each video thumbnail needs its own decoded frame), so they usually appear one after another within a second or two; changing charset / width /
  colour briefly returns them to placeholders while they redraw. Clicking the strip to scrub or pressing play switches the preview to bitmap mode to stay
  smooth; after stopping, change any setting to return to the selectable text preview.
- **The timeline total is one frame less than the file info says**: some containers declare one frame more than the decoder can produce (e.g.
  `test/ninjafrog.mp4` declares 121 frames, 120 are decodable). When the preview hits an undecodable frame at the end it corrects the timeline to the
  real count and reports it in the status bar; this is normal.
- **The MP4 audio is out of sync after trimming**: when keeping original audio, the MP4 cuts audio from `trim_start / fps` seconds so it lines up with
  the start of the selected picture. With VFR input or a trim point on material whose audio and video are not aligned, the offset may be slightly larger;
  use constant-frame-rate material or turn *Keep original audio* off.
- **Will loading large files / clicking "▶ Play selection" stutter?** No. Decoding, ASCII rendering and preview bitmap scaling all run on background
  threads, and the UI thread only swaps one image per frame. Measured, `test/videoplayback.mp4` (3.4 MB, 1080×1920, 30 fps) and
  `test/videoplayback.webm` (23.7 MB, 4K, 29.97 fps) play at about 27–28 fps with worst-case event-loop pauses of 22–32 ms;
  `test/ninjafrog_ascii.gif` (10 MB, 2160×3834) opens in about 0.2–0.4 s and plays at about 7.5–9.5 fps without freezing the UI. If the material has a
  very large resolution and *Width* is pushed to 240 columns, rendering a single frame itself takes 150–250 ms, so the playback frame rate drops
  accordingly (a compute limit, not a frozen UI); reduce *Width* or the preview zoom to trade resolution for a higher playback rate.
- **Is there a size limit for uploads?** Yes — a single input file may be at most **5 MB** by default. Larger files are refused as soon as they are picked,
  with a *Cannot open file* dialog and the message `File too large: clip.mp4 is 6.5 MB, exceeding the 5 MB limit.` (shown in the status bar too, translated
  into all nine languages); loading never starts. To change the limit, set the `ASCII_ANIMATION_MAX_INPUT_MB` environment variable before launching
  (in MB, decimals allowed, e.g. `25` or `2.5`). The limit applies to input files only; exported files are not restricted.
- **How do I change the interface language? Why is it English at startup?** English is the default. Pick a language from the *Language* dropdown at the
  top right and the whole UI switches **immediately**, no restart needed; to start in a fixed language run `python main.py --lang zh-CN` (or `--lang ja`
  etc.; valid codes `en/es/fr/de/ja/zh-TW/zh-CN/ko/ar`). The choice only applies to the current run and is not saved, so the next launch is English
  again or whatever `--lang` specifies.
- **Does switching language reset the loaded file, playhead or export range?** No. Switching only refreshes the interface text: the file, current frame,
  timeline selection, zoom level, charset and all settings stay exactly as they were; the status bar re-shows the last status message in the new language
  (e.g. a zoom hint, range hint or "Loaded …").
- **Why can't the window be shrunk or stretched? How do I quit?** This is the intended fullscreen-fixed design — the app opens fullscreen,
  `resizable(False, False)` and both the minimum and maximum size are locked to the screen size, so neither dragging nor system shortcuts can change it.
  To close the program click the *Exit* button at the top right or press `Alt + F4` (`Cmd + Q` on macOS); pressing `Esc` only stops the looping timeline
  preview and never quits the program.
- **Why isn't the Arabic UI laid out right-to-left?** Arabic text itself displays right-to-left correctly, but the overall layout (control positions) is
  not mirrored yet and still runs left-to-right like the other languages; `i18n.RTL_LANGUAGES` / `i18n.is_rtl()` already expose the direction for future
  work.

---

## 10. License

Released under the [MIT License](LICENSE) © 2026 MYismyDear.

Third-party dependencies keep their own licenses: Pillow (MIT-CMU / HPND), NumPy (BSD-3-Clause) and imageio-ffmpeg
(BSD-2-Clause; its bundled FFmpeg binary is distributed under its own LGPL/GPL terms). FFmpeg is not part of this repository —
it is only invoked as an external executable for video decoding, GIF writing and MP4 encoding.

