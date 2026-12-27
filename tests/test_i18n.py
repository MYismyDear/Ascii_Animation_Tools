"""Tests for the i18n package, the language selector wiring and the --lang flag.

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import ast
import contextlib
import io
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import i18n  # noqa: E402
import main as entry  # noqa: E402

_PLACEHOLDER = re.compile(r"\{(\w+)\}")

EXPECTED_CODES = ("en", "es", "fr", "de", "ja", "zh-TW", "zh-CN", "ko", "ar")
EXPECTED_LABELS = (
    "English",
    "Español",
    "Français",
    "Deutsch",
    "日本語",
    "繁體中文",
    "简体中文",
    "한국어",
    "العربية",
)


class LanguageMetadataTests(unittest.TestCase):
    def test_nine_languages_english_default(self):
        self.assertEqual(i18n.DEFAULT_LANGUAGE, "en")
        self.assertEqual(i18n.LANGUAGE_CODES, EXPECTED_CODES)
        self.assertEqual(i18n.language_labels(), EXPECTED_LABELS)
        self.assertEqual(i18n.LANGUAGE_NAMES, dict(zip(EXPECTED_CODES, EXPECTED_LABELS)))

    def test_language_label_helpers(self):
        self.assertEqual(i18n.language_label("zh-TW"), "繁體中文")
        self.assertEqual(i18n.language_label("ar"), "العربية")
        self.assertEqual(i18n.language_label("unknown"), "unknown")

    def test_rtl_flag(self):
        self.assertTrue(i18n.is_rtl("ar"))
        self.assertFalse(i18n.is_rtl("en"))
        self.assertIn("ar", i18n.RTL_LANGUAGES)


class CatalogTests(unittest.TestCase):
    def test_catalogs_share_keys_and_placeholders(self):
        english = i18n._catalog("en")
        self.assertGreater(len(english), 200)
        self.assertEqual(i18n._catalog(i18n.SOURCE_LANGUAGE), {})
        for code in i18n.LANGUAGE_CODES:
            if code == i18n.SOURCE_LANGUAGE:
                continue
            catalog = i18n._catalog(code)
            with self.subTest(language=code):
                self.assertEqual(set(catalog), set(english))
                for key, value in catalog.items():
                    self.assertIsInstance(value, str)
                    self.assertTrue(value.strip(), f"empty translation: {key!r}")
                    self.assertEqual(
                        sorted(_PLACEHOLDER.findall(value)),
                        sorted(_PLACEHOLDER.findall(key)),
                        f"placeholders differ: {key!r}",
                    )

    def test_english_catalog_translates_every_source_string(self):
        english = i18n._catalog("en")
        identical = {key for key, value in english.items() if key == value}
        # Only the pure "{stage} · {current} / {total}" progress format is
        # legitimately identical to the Chinese source.
        self.assertEqual(identical, {"{stage} · {current} / {total}"})


class TranslateTests(unittest.TestCase):
    def setUp(self):
        self._previous = i18n.get_language()
        i18n.set_language(i18n.DEFAULT_LANGUAGE)

    def tearDown(self):
        i18n.set_language(self._previous)

    def test_default_language_is_english(self):
        self.assertEqual(i18n.get_language(), "en")
        self.assertEqual(i18n.t("退出"), "Exit")
        self.assertEqual(i18n.t("帧 {index} / {total}", index=2, total=9), "Frame 2 / 9")
        self.assertEqual(i18n.translate("退出", "ja"), "終了")
        self.assertEqual(i18n.translate("退出", "ar"), i18n._catalog("ar")["退出"])

    def test_set_language_switches_t(self):
        self.assertEqual(i18n.set_language("ja"), "ja")
        self.assertEqual(i18n.get_language(), "ja")
        self.assertEqual(i18n.t("退出"), "終了")
        self.assertEqual(
            i18n.t("已加载 {name} · 后端 {backend}", name="a.gif", backend="Pillow 动画"),
            i18n.translate("已加载 {name} · 后端 {backend}", "ja", name="a.gif", backend="Pillow 动画"),
        )
        self.assertIn("a.gif", i18n.t("已加载 {name} · 后端 {backend}", name="a.gif", backend="x"))

    def test_source_language_returns_source_strings(self):
        i18n.set_language("zh-CN")
        self.assertEqual(i18n.t("退出"), "退出")
        self.assertEqual(i18n.t("帧 {index} / {total}", index=1, total=3), "帧 1 / 3")
        self.assertEqual(i18n.localize_runtime("已取消"), "已取消")

    def test_unsupported_language_is_rejected(self):
        with self.assertRaises(ValueError):
            i18n.set_language("xx")
        self.assertEqual(i18n.get_language(), "en")

    def test_missing_placeholder_values_leave_template_intact(self):
        self.assertEqual(
            i18n.t("帧 {index} / {total}", index=1),
            i18n.translate("帧 {index} / {total}", "en"),
        )

    def test_missing_translation_falls_back_to_english_then_source(self):
        japanese = i18n._catalog("ja")
        key = "退出"
        saved = japanese.pop(key)
        try:
            self.assertEqual(i18n.translate(key, "ja"), i18n._catalog("en")[key])
        finally:
            japanese[key] = saved
        self.assertEqual(i18n.translate("没有这个键", "ja"), "没有这个键")
        self.assertFalse(i18n.has_key("没有这个键"))
        self.assertTrue(i18n.has_key("退出"))


class RuntimeMessageTests(unittest.TestCase):
    def setUp(self):
        self._previous = i18n.get_language()
        i18n.set_language(i18n.DEFAULT_LANGUAGE)

    def tearDown(self):
        i18n.set_language(self._previous)

    def test_exact_messages_are_translated(self):
        self.assertEqual(i18n.localize_runtime("已取消"), "Cancelled")
        self.assertEqual(i18n.localize_runtime("正在渲染帧"), "Rendering frames")
        self.assertEqual(i18n.localize_runtime("正在合成音频（mux）"), "Muxing audio (mux)")
        self.assertEqual(i18n.localize_runtime("Pillow 动画"), "Pillow animation")
        self.assertEqual(i18n.localize_runtime("转换已取消。"), "Conversion cancelled.")

    def test_templated_messages_are_translated(self):
        self.assertEqual(
            i18n.localize_runtime("已导出高清 PNG（1600×1056 像素）。"),
            "Exported HD PNG (1600×1056 px).",
        )
        self.assertEqual(
            i18n.localize_runtime("已导出 GIF（320×240 像素，8 帧，约 12.50 fps，80 ms/帧）。"),
            "Exported GIF (320×240 px, 8 frames, about 12.50 fps, 80 ms/frame).",
        )
        self.assertEqual(
            i18n.localize_runtime("已导出 GIF（320×240 像素，单帧）。"),
            "Exported GIF (320×240 px, single frame).",
        )
        self.assertEqual(
            i18n.localize_runtime("已裁剪：仅导出第 3–6 帧（共 4 帧）。"),
            "Trimmed: only frames 3–6 (4 frames) are exported.",
        )
        self.assertEqual(
            i18n.localize_runtime("已裁剪：仅导出第 6 帧（共 1 帧）。"),
            "Trimmed: only frame 6 (1 frame) is exported.",
        )
        self.assertEqual(i18n.localize_runtime("正在渲染第 12 帧"), "Rendering frame 12")
        self.assertEqual(i18n.localize_runtime("裁剪起始帧无效。"), "Invalid trim start frame.")
        self.assertEqual(
            i18n.localize_runtime("文件过大：big.mp4 为 6.5 MB，超过最大允许的 5 MB。"),
            "File too large: big.mp4 is 6.5 MB, exceeding the 5 MB limit.",
        )
        self.assertEqual(i18n.t("单个文件最大 {mb} MB。", mb="5"), "Maximum file size: 5 MB.")

    def test_captured_sub_phrases_are_translated(self):
        self.assertEqual(
            i18n.localize_runtime("已导出 MP4（640×360 像素，单帧，CRF 18，无声）。"),
            "Exported MP4 (640×360 px, single frame, CRF 18, silent).",
        )
        self.assertIn(
            "with audio (AAC)",
            i18n.localize_runtime("已导出 MP4（640×360 像素，单帧，CRF 18，含原声（AAC））。"),
        )
        self.assertEqual(
            i18n.localize_runtime("已导出 MP4（640×360 像素，单帧，CRF 18，保留原声）。"),
            "Exported MP4 (640×360 px, single frame, CRF 18, Keep original audio).",
        )

    def test_other_languages_localize_runtime_messages(self):
        i18n.set_language("ja")
        self.assertEqual(i18n.localize_runtime("已取消"), i18n.translate("已取消", "ja"))
        self.assertEqual(
            i18n.localize_runtime("已导出高清 PNG（1600×1056 像素）。"),
            i18n.translate("已导出高清 PNG（{width}×{height} 像素）。", "ja", width=1600, height=1056),
        )
        i18n.set_language("ar")
        self.assertEqual(i18n.localize_runtime("已取消"), i18n.translate("已取消", "ar"))

    def test_every_placeholder_template_matches_its_own_shape(self):
        for code in i18n.LANGUAGE_CODES:
            if code == i18n.SOURCE_LANGUAGE:
                continue
            i18n.set_language(code)
            catalog = i18n._catalog(code)
            for key, translated in catalog.items():
                if "{" not in key:
                    continue
                sample = _PLACEHOLDER.sub("sample", key)
                expected = _PLACEHOLDER.sub("sample", translated)
                with self.subTest(language=code, key=key):
                    self.assertEqual(i18n.localize_runtime(sample), expected)

    def test_unknown_text_is_returned_unchanged(self):
        for text in ("", "hello world", "C:\\tmp\\out.gif", "MP4", "1600×1056"):
            with self.subTest(text=text):
                self.assertEqual(i18n.localize_runtime(text), text)


class EntryPointTests(unittest.TestCase):
    def test_parse_args(self):
        self.assertEqual(entry._parse_args([]), (None, None))
        self.assertEqual(entry._parse_args(["clip.mp4"]), ("clip.mp4", None))
        self.assertEqual(entry._parse_args(["--lang", "ja", "clip.mp4"]), ("clip.mp4", "ja"))
        self.assertEqual(entry._parse_args(["clip.mp4", "--lang", "fr"]), ("clip.mp4", "fr"))
        self.assertEqual(entry._parse_args(["--lang=ar"]), (None, "ar"))
        self.assertEqual(entry._parse_args(["--lang"]), (None, None))
        self.assertEqual(entry._parse_args(["--lang", "ko", "--lang", "de"]), (None, "de"))

    def test_unsupported_language_exits_with_code_2(self):
        try:
            import ui  # noqa: F401
        except Exception as exc:  # pragma: no cover - depends on the host Python build
            self.skipTest(f"UI modules unavailable: {exc}")
        previous = i18n.get_language()
        try:
            for args in (["--lang", "xx"], ["--lang=xx"]):
                stderr = io.StringIO()
                with contextlib.redirect_stderr(stderr):
                    code = entry.main(args)
                self.assertEqual(code, 2)
                self.assertIn("Unsupported language: xx", stderr.getvalue())
                self.assertIn(", ".join(EXPECTED_CODES), stderr.getvalue())
                self.assertEqual(i18n.get_language(), previous)
        finally:
            i18n.set_language(previous)


class UiCatalogCoverageTests(unittest.TestCase):
    """Every literal UI string passed to the translation helpers is in the catalogs."""

    @classmethod
    def setUpClass(cls):
        cls.english = i18n._catalog("en")
        cls.tree = ast.parse((ROOT / "ui.py").read_text(encoding="utf-8"))

    def _literal_keys(self) -> list[tuple[str, int]]:
        keys: list[tuple[str, int]] = []
        for node in ast.walk(self.tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
            if name == "t" and node.args:
                arg = node.args[0]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    keys.append((arg.value, node.lineno))
            elif name == "_set_status_t" and node.args:
                arg = node.args[0]
                self.assertIsInstance(arg, ast.Constant, f"_set_status_t needs a literal source string at line {node.lineno}")
                keys.append((arg.value, node.lineno))
            elif name == "_reg_text" and len(node.args) > 2:
                arg = node.args[2]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    keys.append((arg.value, node.lineno))
                else:
                    # _card / _add_slider register their `title` parameter;
                    # the literal titles are collected at the call sites below.
                    self.assertEqual(ast.unparse(arg), "title", f"line {node.lineno}")
            elif name == "_card" and len(node.args) >= 2:
                arg = node.args[1]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    keys.append((arg.value, node.lineno))
            for kw in node.keywords:
                if kw.arg == "title" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    keys.append((kw.value.value, node.lineno))
        return keys

    def test_all_ui_literals_have_catalog_entries(self):
        keys = self._literal_keys()
        self.assertGreater(len({key for key, _ in keys}), 140)
        missing = sorted({f"{key!r} (line {line})" for key, line in keys if key not in self.english})
        self.assertEqual(missing, [])

    def test_non_literal_t_calls_use_known_indirections(self):
        allowed = {"title", "source", "FORMAT_HINTS.get(fmt, '')"}
        found = set()
        for node in ast.walk(self.tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if not (isinstance(func, ast.Name) and func.id == "t" and node.args):
                continue
            arg = node.args[0]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                continue
            found.add(ast.unparse(arg))
        self.assertEqual(found, allowed)

    def test_format_hints_and_card_titles_are_translated(self):
        hints = None
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "FORMAT_HINTS" for target in node.targets
            ):
                hints = ast.literal_eval(node.value)
        self.assertIsInstance(hints, dict)
        self.assertEqual(len(hints), 7)
        for fmt, hint in hints.items():
            self.assertIn(hint, self.english, f"FORMAT_HINTS[{fmt!r}] is not translated")
        collected = {key for key, _ in self._literal_keys()}
        expected_titles = {"输入文件", "字符集", "画面调节", "导出", "亮度", "对比度", "宽度（字符列数）"}
        self.assertTrue(expected_titles.issubset(collected), expected_titles - collected)
        for title in expected_titles:
            self.assertIn(title, self.english)


if __name__ == "__main__":
    unittest.main(verbosity=2)
