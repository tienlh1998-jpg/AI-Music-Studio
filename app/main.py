"""Application entrypoint for AI Music Studio."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from app.themes.dark import DARK_STYLESHEET
from app.ui.context import AppContext
from app.ui.main_window import MainWindow


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI Music Studio Desktop Application")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Optional override directory for settings, SQLite DB, and logs.",
    )
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Launch, verify all views render, and exit cleanly after 250ms.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    qt_app = QApplication(sys.argv)
    qt_app.setApplicationName("AI Music Studio")
    qt_app.setStyleSheet(DARK_STYLESHEET)

    ctx = AppContext(data_dir=args.data_dir)
    window = MainWindow(ctx)
    window.show()

    if args.smoke_test:
        def _finish_smoke() -> None:
            for idx in range(window.nav_list.count()):
                window.nav_list.setCurrentRow(idx)
            window.close()
            qt_app.quit()

        QTimer.singleShot(250, _finish_smoke)

    return qt_app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
