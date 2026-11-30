"""PySide6 desktop UI startup and navigation verification tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.ui.context import AppContext
from app.ui.main_window import NAV_ITEMS, MainWindow


@pytest.mark.ui
def test_main_window_launches_with_all_12_views_and_switches_language(
    qtbot: object, tmp_path: Path
) -> None:
    ctx = AppContext(data_dir=tmp_path / "app_data")
    window = MainWindow(ctx)
    qtbot.addWidget(window)  # type: ignore[attr-defined]
    window.show()

    assert window.nav_list.count() == 12
    assert len(NAV_ITEMS) == 12

    # Switch through every single view to ensure zero runtime widget errors
    for idx in range(window.nav_list.count()):
        window.nav_list.setCurrentRow(idx)
        assert window.stack.currentIndex() == idx

    # Verify live Vietnamese -> English language toggle
    assert ctx.i18n.language == "vi"
    assert window.nav_list.item(0).text() == "Tổng quan"
    window._toggle_language()
    assert ctx.i18n.language == "en"
    assert window.nav_list.item(0).text() == "Dashboard"

    window.close()
