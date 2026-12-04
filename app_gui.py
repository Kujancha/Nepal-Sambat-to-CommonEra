#PyQt6 desktop interface for the historical Nepal Sambat date finder.

import re
import sys
from datetime import date, datetime

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from nschron.core import convert, NAMES, NEWAR


TITHI_NAMES = (
    "Pratipadā (Pratipada)", "Dvitīyā (Dwitiya)", "Tṛtīyā (Tritiya)",
    "Caturthī (Chaturthi)", "Pañcamī (Panchami)", "Ṣaṣṭhī (Shashthi)",
    "Saptamī (Saptami)", "Aṣṭamī (Ashtami)", "Navamī (Navami)",
    "Daśamī (Dashami)", "Ekādaśī (Ekadashi)", "Dvādaśī (Dwadashi)",
    "Trayodaśī (Trayodashi)", "Caturdaśī (Chaturdashi)",
    "Pūrṇimā (Purnima) / Amāvasyā (Amavasya)",
)

WEEKDAY_CHOICES = [
    ("Unknown / not recorded", None),
    ("Monday / Somavāra", "monday"),
    ("Tuesday / Maṅgalavāra", "tuesday"),
    ("Wednesday / Budhavāra", "wednesday"),
    ("Thursday / Brihaspativara", "thursday"),
    ("Friday / Śukravāra", "friday"),
    ("Saturday / Śanivāra", "saturday"),
    ("Sunday / Ādityavāra", "sunday"),
]

HEADERS = [
    "Gregorian", "Weekday", "Month", "Newar", "Paksha", "Tithi",
    "Adhika", "Solar ingresses",
]

MONTHS = ("January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December")
_ISO = re.compile(r"^\s*(-?\d+)-(\d{1,2})-(\d{1,2})")


def format_gregorian(value):
    """Return e.g. '7 December 1722'.

    Accepts a date/datetime or an ISO-style string. Astronomical year 0 and
    below are shown as BCE (year 0 = 1 BCE). Unknown input falls back to str().
    """
    if isinstance(value, (date, datetime)):
        y, m, d = value.year, value.month, value.day
    else:
        match = _ISO.match(str(value))
        if not match:
            return str(value)
        y, m, d = map(int, match.groups())
    year = f"{y}" if y > 0 else f"{1 - y} BCE"
    return f"{d} {MONTHS[m - 1]} {year}"


def tithi_choices(paksha):
    names = list(TITHI_NAMES)
    names[-1] = (
        "Pūrṇimā (full moon)" if paksha == "shukla"
        else "Amāvasyā (new moon)"
    )
    return [(f"{n + 1:02d} — {name}", n + 1)
            for n, name in enumerate(names)]


class NoWheelComboBox(QComboBox):
    """Combo box that ignores the scroll wheel unless it has focus."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, event):
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()


class NoWheelSpinBox(QSpinBox):
    """Spin box that ignores the scroll wheel unless it has focus."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, event):
        if self.hasFocus():
            super().wheelEvent(event)
        else:
            event.ignore()


class CopyableTable(QTableWidget):
    """Table with Ctrl+C, a context menu, and date/row copy helpers."""

    def _rows(self):
        rows = sorted({i.row() for i in self.selectedIndexes()})
        return rows or list(range(self.rowCount()))

    def copy_rows(self):
        lines = [
            "\t".join(self.item(r, c).text()
                      for c in range(self.columnCount()))
            for r in self._rows()
        ]
        if lines:
            QApplication.clipboard().setText("\n".join(lines))

    def copy_dates(self):
        lines = [self.item(r, 0).text() for r in self._rows()]
        if lines:
            QApplication.clipboard().setText("\n".join(lines))

    def keyPressEvent(self, event):
        if event.matches(QKeySequence.StandardKey.Copy):
            self.copy_rows()
        else:
            super().keyPressEvent(event)

    def contextMenuEvent(self, event):
        if self.rowCount() == 0:
            return
        menu = QMenu(self)
        menu.addAction("Copy date(s)", self.copy_dates)
        menu.addAction("Copy full row(s)", self.copy_rows)
        menu.exec(event.globalPos())


class ChronologyWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Historical Nepal Sambat Date Finder")
        self.resize(1120, 720)
        self.setMinimumSize(850, 580)
        self._build_ui()
        self._apply_style()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        page = QVBoxLayout(root)
        page.setContentsMargins(28, 24, 28, 24)
        page.setSpacing(18)

        heading = QLabel("Historical Nepal Sambat date finder")
        heading.setObjectName("heading")
        page.addWidget(heading)

        intro = QLabel(
            "Research prototype  ·  Choose the standardized meaning, "
            "regardless of spelling in the manuscript.\n"
            "Dates are proleptic Gregorian."
        )
        intro.setObjectName("intro")
        intro.setWordWrap(True)
        page.addWidget(intro)

        panel = QFrame()
        panel.setObjectName("panel")
        form_grid = QGridLayout(panel)
        form_grid.setContentsMargins(20, 18, 20, 18)
        form_grid.setHorizontalSpacing(22)
        form_grid.setVerticalSpacing(14)
        form_grid.setColumnStretch(0, 1)
        form_grid.setColumnStretch(1, 1)

        self.year = NoWheelSpinBox()
        self.year.setRange(-100000, 100000)
        self.year.setValue(822)
        self.year.setKeyboardTracking(False)
        self.year.setToolTip("Nepal Sambat year (NS)")

        self.month = NoWheelComboBox()
        self.month.addItem("Unknown / not recorded", None)
        for i in range(12):
            self.month.addItem(f"{NAMES[i]} / {NEWAR[i]}", NAMES[i])

        self.paksha = NoWheelComboBox()
        self.paksha.addItem("Śukla / Sukla / Sudi — bright", "shukla")
        self.paksha.addItem("Kṛṣṇa / Krishna / Badi — dark", "krishna")

        self.tithi = NoWheelComboBox()
        self.tithi.setToolTip(
            "Tithi 15 is Pūrṇimā (full moon) in the bright fortnight and "
            "Amāvasyā (new moon) in the dark fortnight."
        )
        self.paksha.currentIndexChanged.connect(self._refresh_tithis)
        self._refresh_tithis()

        self.weekday = NoWheelComboBox()
        for label, value in WEEKDAY_CHOICES:
            self.weekday.addItem(label, value)

        self.occurrence = NoWheelComboBox()
        self.occurrence.addItems([
            "Any / unknown",
            "Ordinary month only",
            "Intercalary month only",
        ])
        self.occurrence.setToolTip(
            "Intercalary (adhika) months are the extra lunar months "
            "inserted to keep the lunar calendar aligned with the sun."
        )

        fields = [
            ("Nepal Sambat year", self.year),
            ("Lunar month — Sanskrit / Newar", self.month),
            ("Pakṣa (lunar fortnight)", self.paksha),
            ("Tithi — number and traditional name", self.tithi),
            ("Weekday (optional)", self.weekday),
            ("Month occurrence (optional)", self.occurrence),
        ]
        for index, (label, widget) in enumerate(fields):
            row, col = divmod(index, 2)
            field_box = QWidget()
            field_layout = QVBoxLayout(field_box)
            field_layout.setContentsMargins(0, 0, 0, 0)
            field_layout.setSpacing(6)
            caption = QLabel(label)
            caption.setObjectName("fieldLabel")
            field_layout.addWidget(caption)
            field_layout.addWidget(widget)
            form_grid.addWidget(field_box, row, col)

        page.addWidget(panel)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        actions.addStretch()

        self.copy_button = QPushButton("Copy dates")
        self.copy_button.setObjectName("secondaryButton")
        self.copy_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_button.setToolTip(
            "Copy the selected dates (or all dates if none are selected)"
        )
        self.copy_button.setEnabled(False)
        actions.addWidget(self.copy_button)

        self.find_button = QPushButton("Find Gregorian candidates")
        self.find_button.setObjectName("primaryButton")
        self.find_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.find_button.setShortcut("Ctrl+Return")
        self.find_button.setToolTip("Ctrl+Enter")
        self.find_button.clicked.connect(self.find_candidates)
        actions.addWidget(self.find_button)
        page.addLayout(actions)

        results_title = QLabel("Candidate dates")
        results_title.setObjectName("sectionTitle")
        page.addWidget(results_title)

        self.table = CopyableTable(0, len(HEADERS))
        self.table.setHorizontalHeaderLabels(HEADERS)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.table.setSelectionMode(
            QTableWidget.SelectionMode.ExtendedSelection
        )
        self.table.setAlternatingRowColors(True)
        self.table.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.cellDoubleClicked.connect(self._copy_cell)
        self.copy_button.clicked.connect(self._copy_dates_clicked)
        page.addWidget(self.table, 1)

        self.status = QLabel("Enter the date details, then find candidates.")
        self.status.setObjectName("status")
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        page.addWidget(self.status)

    # ------------------------------------------------------------- helpers
    def _refresh_tithis(self, *_):
        previous = self.tithi.currentData() or 15
        self.tithi.blockSignals(True)
        self.tithi.clear()
        for label, value in tithi_choices(self.paksha.currentData()):
            self.tithi.addItem(label, value)
        index = self.tithi.findData(previous)
        self.tithi.setCurrentIndex(index if index >= 0 else 14)
        self.tithi.blockSignals(False)

    def _set_status(self, text, error=False):
        self.status.setText(text)
        self.status.setProperty("error", error)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)

    def _copy_dates_clicked(self):
        self.table.copy_dates()
        count = len(self.table._rows())
        self._set_status(f"Copied {count} date(s) to the clipboard.")

    def _copy_cell(self, row, col):
        text = self.table.item(row, col).text()
        QApplication.clipboard().setText(text)
        self._set_status(f"Copied: {text}")

    # -------------------------------------------------------------- search
    def find_candidates(self):
        self.find_button.setEnabled(False)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        QApplication.processEvents()
        try:
            occurrence = {
                "Any / unknown": None,
                "Ordinary month only": False,
                "Intercalary month only": True,
            }[self.occurrence.currentText()]

            candidates = convert(
                ns_year=self.year.value(),
                month=self.month.currentData(),
                paksha=self.paksha.currentData(),
                tithi=int(self.tithi.currentData()),
                weekday=self.weekday.currentData(),
                intercalary=occurrence,
            )

            self.table.setRowCount(len(candidates))
            for row, candidate in enumerate(candidates):
                values = [
                    format_gregorian(candidate.gregorian),
                    candidate.weekday,
                    candidate.month,
                    candidate.newar_month,
                    candidate.paksha,
                    candidate.tithi,
                    "Yes" if candidate.intercalary else "No",
                    candidate.solar_ingresses,
                ]
                for col, value in enumerate(values):
                    text = str(value)
                    item = QTableWidgetItem(text)
                    item.setToolTip(text)
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignLeft
                        | Qt.AlignmentFlag.AlignVCenter
                    )
                    self.table.setItem(row, col, item)

            self.copy_button.setEnabled(bool(candidates))

            if candidates:
                self._set_status(
                    f"{len(candidates)} candidate(s) using "
                    "astronomical_baseline_v1. Proleptic Gregorian dates. "
                    "Double-click a cell, press Ctrl+C, or right-click to copy."
                )
            else:
                self._set_status(
                    "No matching dates. Try leaving weekday or month as "
                    "Unknown."
                )

        except (ValueError, RuntimeError, OverflowError) as exc:
            self.table.setRowCount(0)
            self.copy_button.setEnabled(False)
            self._set_status(f"Error: {exc}", error=True)
        finally:
            QApplication.restoreOverrideCursor()
            self.find_button.setEnabled(True)

    # --------------------------------------------------------------- style
    def _apply_style(self):
        self.setStyleSheet("""
            QWidget {
                color: #202938;
                font-family: "Noto Sans", "Segoe UI", sans-serif;
                font-size: 13px;
            }
            QMainWindow, QWidget#root {
                background: #f4f6fa;
            }
            QLabel {
                background: transparent;
            }
            QLabel#heading {
                color: #17243a;
                font-size: 25px;
                font-weight: 700;
            }
            QLabel#intro {
                color: #5c6879;
                font-size: 12px;
            }
            QLabel#fieldLabel {
                color: #3d4b61;
                font-size: 12px;
                font-weight: 600;
            }
            QFrame#panel {
                background: #ffffff;
                border: 1px solid #e1e6ee;
                border-radius: 12px;
            }
            QComboBox, QSpinBox {
                background: #ffffff;
                border: 1px solid #d5dce6;
                border-radius: 7px;
                padding: 9px 10px;
                min-height: 20px;
            }
            QComboBox:hover, QSpinBox:hover {
                border: 1px solid #a9b8d0;
            }
            QComboBox:focus, QSpinBox:focus {
                border: 1px solid #5279bd;
            }
            QComboBox::drop-down {
                border: 0;
                width: 24px;
            }
            QComboBox QAbstractItemView {
                background: #ffffff;
                border: 1px solid #d5dce6;
                selection-background-color: #dce8fa;
                selection-color: #17243a;
                outline: 0;
            }
            QPushButton {
                border-radius: 8px;
                padding: 11px 20px;
                font-weight: 600;
            }
            QPushButton#primaryButton {
                background: #2857a4;
                color: white;
                border: 0;
            }
            QPushButton#primaryButton:hover { background: #204987; }
            QPushButton#primaryButton:pressed { background: #193b70; }
            QPushButton#primaryButton:disabled {
                background: #9db3d6;
                color: #eef2f9;
            }
            QPushButton#secondaryButton {
                background: transparent;
                color: #2857a4;
                border: 1px solid #2857a4;
            }
            QPushButton#secondaryButton:hover { background: #e6eefa; }
            QPushButton#secondaryButton:pressed { background: #d5e2f6; }
            QPushButton#secondaryButton:disabled {
                color: #9db3d6;
                border: 1px solid #c3d0e4;
            }
            QLabel#sectionTitle {
                color: #25344b;
                font-size: 16px;
                font-weight: 700;
            }
            QTableWidget {
                background: white;
                alternate-background-color: #f7f9fc;
                border: 1px solid #e1e6ee;
                border-radius: 8px;
                gridline-color: #e9edf3;
                selection-background-color: #dce8fa;
                selection-color: #17243a;
            }
            QTableWidget::item {
                padding: 4px 8px;
            }
            QTableWidget::item:selected {
                background: #dce8fa;
                color: #17243a;
            }
            QHeaderView::section {
                background: #edf1f7;
                color: #35445a;
                padding: 10px 8px;
                border: 0;
                border-bottom: 1px solid #dce3ed;
                font-weight: 700;
            }
            QLabel#status {
                color: #586679;
                background: #eaf0f8;
                border-radius: 7px;
                padding: 10px 12px;
            }
            QLabel#status[error="true"] {
                color: #9b2c2c;
                background: #fff0f0;
            }
            QToolTip {
                background: #ffffff;
                color: #202938;
                border: 1px solid #d5dce6;
                padding: 4px 6px;
            }
        """)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Historical Nepal Sambat Date Finder")
    window = ChronologyWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()