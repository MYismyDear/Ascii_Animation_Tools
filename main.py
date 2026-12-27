"""Entry point for ascii-animation-tools.

Usage:
    python main.py [input_file] [--lang CODE]

The UI starts in English; ``--lang`` selects another UI language for this run
(es, fr, de, ja, zh-TW, zh-CN, ko, ar).  The language can also be changed at
any time from the selector in the top-right corner of the window.
"""

from __future__ import annotations

import ctypes
import os
import sys


def _enable_dpi_awareness() -> None:
    """Tell Windows this process handles DPI itself so Tk stays crisp."""
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # system DPI aware
        return
    except Exception:
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def _parse_args(args: list[str]) -> tuple[str | None, str | None]:
    """Split ``--lang CODE`` from the optional input file argument."""
    language = None
    rest: list[str] = []
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--lang" and index + 1 < len(args):
            language = args[index + 1]
            index += 2
            continue
        if arg.startswith("--lang="):
            language = arg.split("=", 1)[1]
            index += 1
            continue
        rest.append(arg)
        index += 1
    input_file = next((arg for arg in rest if not arg.startswith("-")), None)
    return input_file, language


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    input_file, language = _parse_args(args)
    _enable_dpi_awareness()
    try:
        import i18n
        import ui
    except ModuleNotFoundError as exc:
        print(f"缺少依赖：{exc.name}。请先运行：pip install -r requirements.txt", file=sys.stderr)
        return 1
    if language is not None:
        try:
            i18n.set_language(language)
        except ValueError:
            print(
                f"Unsupported language: {language}. Choose from: {', '.join(i18n.LANGUAGE_CODES)}",
                file=sys.stderr,
            )
            return 2
    ui.run(input_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
