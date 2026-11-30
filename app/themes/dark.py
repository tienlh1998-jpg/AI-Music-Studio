"""Professional studio dark QSS stylesheet for AI Music Studio."""

DARK_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #121418;
    color: #E6EAF2;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}

#Sidebar {
    background-color: #161920;
    border-right: 1px solid #262C38;
}

#AppBrandTitle {
    font-size: 17px;
    font-weight: 700;
    color: #FFFFFF;
}

#AppBrandSubtitle {
    font-size: 11px;
    color: #8B95A7;
}

QListWidget#NavList {
    background-color: transparent;
    border: none;
    outline: none;
    padding: 4px;
}

QListWidget#NavList::item {
    padding: 9px 12px;
    margin: 2px 4px;
    border-radius: 6px;
    color: #B8C1D1;
}

QListWidget#NavList::item:hover {
    background-color: #212632;
    color: #FFFFFF;
}

QListWidget#NavList::item:selected {
    background-color: #2A3B5E;
    color: #FFFFFF;
    font-weight: 600;
    border-left: 3px solid #4F8CFF;
}

#TopBar {
    background-color: #161920;
    border-bottom: 1px solid #262C38;
}

QFrame[card="true"] {
    background-color: #1B1F27;
    border: 1px solid #2A303C;
    border-radius: 8px;
}

QLabel#ViewHeader {
    font-size: 20px;
    font-weight: 700;
    color: #FFFFFF;
}

QLabel#SectionTitle {
    font-size: 14px;
    font-weight: 600;
    color: #E6EAF2;
}

QLabel#MockBanner {
    background-color: #3A2C12;
    border: 1px solid #D97706;
    border-radius: 6px;
    color: #FDE68A;
    padding: 10px 12px;
    font-weight: 600;
}

QLabel#PlannedBadge {
    background-color: #29233B;
    border: 1px solid #7C3AED;
    border-radius: 6px;
    color: #DDD6FE;
    padding: 6px 10px;
    font-weight: 700;
}

QPushButton {
    background-color: #252B37;
    color: #E6EAF2;
    border: 1px solid #353E4F;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #2F3746;
    border-color: #4F8CFF;
}

QPushButton:pressed {
    background-color: #1F2430;
}

QPushButton:disabled {
    background-color: #1B1F27;
    color: #5C6577;
    border-color: #262C38;
}

QPushButton[primary="true"] {
    background-color: #3B76F6;
    border-color: #4F8CFF;
    color: #FFFFFF;
    font-weight: 600;
}

QPushButton[primary="true"]:hover {
    background-color: #4F8CFF;
}

QLineEdit, QComboBox, QSpinBox, QPlainTextEdit {
    background-color: #14171D;
    color: #E6EAF2;
    border: 1px solid #2D3442;
    border-radius: 6px;
    padding: 6px 10px;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QPlainTextEdit:focus {
    border-color: #4F8CFF;
}

QTableWidget {
    background-color: #14171D;
    alternate-background-color: #191D25;
    border: 1px solid #2A303C;
    border-radius: 6px;
    gridline-color: #232834;
    selection-background-color: #2A3B5E;
}

QHeaderView::section {
    background-color: #1D222C;
    color: #B8C1D1;
    border: none;
    border-bottom: 1px solid #2A303C;
    padding: 6px 8px;
    font-weight: 600;
}

QProgressBar {
    background-color: #14171D;
    border: 1px solid #2A303C;
    border-radius: 4px;
    text-align: center;
    color: #E6EAF2;
}

QProgressBar::chunk {
    background-color: #3B76F6;
    border-radius: 3px;
}

QStatusBar {
    background-color: #161920;
    border-top: 1px solid #262C38;
    color: #9AA5B8;
}
"""
