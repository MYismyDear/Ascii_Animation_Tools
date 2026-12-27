"""Internationalisation (i18n) for the ascii-animation-tools user interface.

Source strings are Chinese (the language the UI was written in).  Every other
language lives in a catalog module (``_en.py`` … ``_ar.py``) that maps the
source string to its translation.  The source language (``zh-CN``) needs no
catalog: it is the identity.

``t(source, **kwargs)`` returns the translation of a UI string in the active
language and fills ``{name}`` placeholders.  ``localize_runtime(text)``
translates messages produced by the core modules (``converter.py`` and
``exporters/*``, which keep Chinese internal messages) by matching them
against the placeholder templates of the active catalog, so the UI can show
export results, notes, progress stages and errors in the selected language
without touching the conversion core.

Missing translations fall back to English and then to the source string.
"""

from __future__ import annotations

import importlib
import re
from typing import Any, Optional

#: Language used when the application starts.
DEFAULT_LANGUAGE = "en"
#: Language the source strings are written in (no catalog needed).
SOURCE_LANGUAGE = "zh-CN"

#: (code, native name shown in the language menu, English name)
LANGUAGES: tuple[tuple[str, str, str], ...] = (
    ("en", "English", "English"),
    ("es", "Español", "Spanish"),
    ("fr", "Français", "French"),
    ("de", "Deutsch", "German"),
    ("ja", "日本語", "Japanese"),
    ("zh-TW", "繁體中文", "Traditional Chinese"),
    ("zh-CN", "简体中文", "Simplified Chinese"),
    ("ko", "한국어", "Korean"),
    ("ar", "العربية", "Arabic"),
)
LANGUAGE_CODES: tuple[str, ...] = tuple(code for code, _, _ in LANGUAGES)
LANGUAGE_NAMES: dict[str, str] = {code: native for code, native, _ in LANGUAGES}
#: Languages written right-to-left (layout mirroring is not applied; the
#: information is exposed for callers that want to align text themselves).
RTL_LANGUAGES = frozenset({"ar", "he", "fa", "ur"})

_CATALOG_MODULES = {
    "en": "_en",
    "es": "_es",
    "fr": "_fr",
    "de": "_de",
    "ja": "_ja",
    "zh-TW": "_zh_tw",
    "ko": "_ko",
    "ar": "_ar",
}

_catalogs: dict[str, dict[str, str]] = {}
_current: str = DEFAULT_LANGUAGE
_placeholder_re = re.compile(r"\{(\w+)\}")
# language -> [(compiled regex, translated template, placeholder names)]
_pattern_cache: dict[str, list[tuple[re.Pattern[str], str, tuple[str, ...]]]] = {}


# ---------------------------------------------------------------------------
# Language selection
# ---------------------------------------------------------------------------

def get_language() -> str:
    """Return the active language code."""
    return _current


def set_language(code: str) -> str:
    """Activate ``code`` (must be one of :data:`LANGUAGE_CODES`)."""
    global _current
    if code not in LANGUAGE_CODES:
        raise ValueError(f"Unsupported language: {code}")
    _current = code
    return code


def language_label(code: str) -> str:
    """Native name of a language code (as shown in the language menu)."""
    return LANGUAGE_NAMES.get(code, code)


def language_labels() -> tuple[str, ...]:
    """Native names of every supported language, in menu order."""
    return tuple(native for _, native, _ in LANGUAGES)


def is_rtl(code: Optional[str] = None) -> bool:
    return (code or _current) in RTL_LANGUAGES


# ---------------------------------------------------------------------------
# Catalogs and translation
# ---------------------------------------------------------------------------

def _catalog(code: str) -> dict[str, str]:
    """Load (and cache) the catalog of ``code``; the source language is empty."""
    if code == SOURCE_LANGUAGE:
        return {}
    if code not in _catalogs:
        module = importlib.import_module(f"{__name__}.{_CATALOG_MODULES[code]}")
        _catalogs[code] = dict(module.MESSAGES)
    return _catalogs[code]


def has_key(source: str) -> bool:
    """True when ``source`` is a known message key (present in English)."""
    return source in _catalog("en")


def translate(source: str, language: Optional[str] = None, **kwargs: Any) -> str:
    """Translate ``source`` into ``language`` (default: the active language)."""
    lang = language or _current
    text = source
    if lang != SOURCE_LANGUAGE:
        text = _catalog(lang).get(source)
        if text is None:
            text = _catalog("en").get(source, source)
    if kwargs:
        try:
            text = text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            pass
    return text


def t(source: str, **kwargs: Any) -> str:
    """Translate a UI string into the active language and fill placeholders."""
    return translate(source, None, **kwargs)


# ---------------------------------------------------------------------------
# Runtime messages from the conversion core (Chinese source strings)
# ---------------------------------------------------------------------------

def _compile_template(template: str) -> tuple[re.Pattern[str], tuple[str, ...]]:
    """Turn ``"已导出 GIF（{w}×{h} 像素…"`` into an anchored regex.

    Placeholders become non-greedy capture groups ``g0``, ``g1`` … (numbered
    so that a template may use the same placeholder name twice).
    """
    parts = _placeholder_re.split(template)
    regex: list[str] = []
    names: list[str] = []
    for index, part in enumerate(parts):
        if index % 2 == 0:
            regex.append(re.escape(part))
        else:
            names.append(part)
            regex.append(f"(?P<g{len(names) - 1}>.+?)")
    return re.compile("^" + "".join(regex) + "$", re.DOTALL), tuple(names)


def _runtime_patterns(language: str) -> list[tuple[re.Pattern[str], str, tuple[str, ...]]]:
    cached = _pattern_cache.get(language)
    if cached is not None:
        return cached
    patterns: list[tuple[re.Pattern[str], str, tuple[str, ...], int]] = []
    for source, translated in _catalog(language).items():
        if "{" not in source:
            continue
        regex, names = _compile_template(source)
        literal_length = len(_placeholder_re.sub("", source))
        patterns.append((regex, translated, names, literal_length))
    # More specific templates (longer literal text) are tried first.
    patterns.sort(key=lambda item: -item[3])
    cached = [(regex, translated, names) for regex, translated, names, _ in patterns]
    _pattern_cache[language] = cached
    return cached


def _sub_phrase(value: str) -> str:
    """Translate a captured sub-phrase such as ``"无声"`` or ``"循环播放"``."""
    if value in _catalog("en"):
        return translate(value)
    return value


def localize_runtime(text: str) -> str:
    """Translate a message produced by the core modules into the active language.

    Exact catalog hits are returned directly; otherwise the text is matched
    against the placeholder templates (export results, notes, progress stages,
    validation errors, …).  Unknown text is returned unchanged, so the
    function is safe to call on arbitrary strings (paths, product names, …).
    """
    if not text:
        return text
    language = _current
    if language == SOURCE_LANGUAGE:
        return text
    catalog = _catalog(language)
    translated = catalog.get(text)
    if translated is not None:
        return translated
    for regex, template, names in _runtime_patterns(language):
        match = regex.match(text)
        if match is None:
            continue
        values = {name: _sub_phrase(match.group(f"g{index}")) for index, name in enumerate(names)}
        try:
            return template.format(**values)
        except (KeyError, IndexError, ValueError):
            return text
    return text
