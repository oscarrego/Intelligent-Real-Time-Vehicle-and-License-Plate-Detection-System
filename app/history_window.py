# app/history_window.py

import os
import csv
from datetime import datetime

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QHBoxLayout, QLineEdit, QPushButton,
    QComboBox, QFileDialog, QDateEdit, QMessageBox
)
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import Qt, QSize, QDate

from app.image_viewer import ImageViewer
from src.theme_manager import (
    get_table_style,
    get_widget_style,
    current_theme,
    register_widget,          # NEW
    dispatcher                # NEW
)
from src.icon_loader import load_icon

THUMB_SIZE = 80

VEHICLE_CLASS_MAP = {
    0: "CAR",
    1: "MOTORBIKE",
    2: "TRUCK",
    3: "BUS",
    4: "AUTO",
    5: "UNKNOWN"
}


class ClickableLabel(QLabel):
    """Thumbnail that opens full image on click."""
    def __init__(self, path=None, parent=None):
        super().__init__(parent)
        self.path = path

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if hasattr(self.parent(), "on_thumbnail_clicked"):
                self.parent().on_thumbnail_clicked(self.path)
        super().mousePressEvent(event)


class HistoryWindow(QWidget):

    ICON_SIZE = QSize(22, 22)

    def __init__(self, database=None):
        super().__init__()

        # Shared DB
        if database is not None:
            self.db = database
        else:
            from app.database import DatabaseHelper
            self.db = DatabaseHelper()

        self.setWindowTitle("License Plate History — AutoVision Pro")
        self.setGeometry(300, 180, 1100, 650)

        self.all_rows = []
        self.filtered_rows = []
        self._viewer = None

        self.init_ui()
        self.center_window()
        self.load_all_rows()
        self.apply_filters_and_refresh()

        # REGISTER FOR THEME UPDATES
        register_widget(self)                    # NEW
        try:
            dispatcher.theme_changed.connect(self.update_theme)  # NEW
        except:
            pass

    # -----------------------------------------------------------
    def update_theme(self, *_):
        """Apply theme styles when theme changes."""
        self.table.setStyleSheet(get_table_style())
        self.title_label.setStyleSheet("font-size:18px; font-weight:600; " + get_widget_style())
        self.update_icons()                      # NEW

    # -----------------------------------------------------------
    def center_window(self):
        qr = self.frameGeometry()
        cp = self.screen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    # -----------------------------------------------------------
    def init_ui(self):
        layout = QVBoxLayout(self)

        # Title
        self.title_label = QLabel("License Plate Detection History")     # NEW (save reference)
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setStyleSheet("font-size:18px; font-weight:600; " + get_widget_style())
        layout.addWidget(self.title_label)

        # ---------------- Toolbar ----------------
        toolbar = QHBoxLayout()

        # Search box
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search plate text...")
        self.search_input.textChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.search_input)

        # Date filter
        self.date_start = QDateEdit(calendarPopup=True)
        self.date_end = QDateEdit(calendarPopup=True)
        self.date_start.setDisplayFormat("yyyy-MM-dd")
        self.date_end.setDisplayFormat("yyyy-MM-dd")
        self.date_start.setDate(QDate(2000, 1, 1))
        self.date_end.setDate(QDate.currentDate())
        self.date_start.dateChanged.connect(self.on_filter_changed)
        self.date_end.dateChanged.connect(self.on_filter_changed)

        toolbar.addWidget(QLabel("From:"))
        toolbar.addWidget(self.date_start)
        toolbar.addWidget(QLabel("To:"))
        toolbar.addWidget(self.date_end)

        # Vehicle type filter
        self.type_combo = QComboBox()
        self.type_combo.addItem("All", None)
        for k in sorted(VEHICLE_CLASS_MAP.keys()):
            self.type_combo.addItem(VEHICLE_CLASS_MAP[k], k)
        self.type_combo.currentIndexChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.type_combo)

        # Export CSV
        self.export_btn = QPushButton("Export CSV")
        self.export_btn.setIcon(load_icon("download"))
        self.export_btn.setIconSize(self.ICON_SIZE)
        self.export_btn.clicked.connect(self.export_csv)
        toolbar.addWidget(self.export_btn)

        # Delete
        self.delete_btn = QPushButton("Delete Selected")
        self.delete_btn.setIcon(load_icon("trash-can"))
        self.delete_btn.setIconSize(self.ICON_SIZE)
        self.delete_btn.clicked.connect(self.delete_selected)
        toolbar.addWidget(self.delete_btn)

        layout.addLayout(toolbar)

        # ---------------- Table ----------------
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Plate", "Frame", "Plate Text", "Confidence",
            "Vehicle Type", "Track ID", "Timestamp", "ID"
        ])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setIconSize(QSize(THUMB_SIZE, THUMB_SIZE))
        self.table.verticalHeader().setDefaultSectionSize(THUMB_SIZE + 8)
        self.table.setColumnHidden(7, True)
        self.table.setStyleSheet(get_table_style())
        self.table.cellDoubleClicked.connect(self.on_row_double_click)

        header = self.table.horizontalHeader()
        for i in range(8):
            if i == 2:
                header.setSectionResizeMode(i, QHeaderView.Stretch)
            else:
                header.setSectionResizeMode(i, QHeaderView.ResizeToContents)

        layout.addWidget(self.table)

    # -----------------------------------------------------------
    def load_all_rows(self):
        rows = self.db.get_history()
        self.all_rows = rows

        # auto set date range
        dates = []
        for r in rows:
            try:
                dt = datetime.strptime(r[5], "%Y%m%d_%H%M%S")
                dates.append(dt)
            except:
                pass

        if dates:
            self.date_start.setDate(QDate(dates[0].year, dates[0].month, dates[0].day))
            self.date_end.setDate(QDate(dates[-1].year, dates[-1].month, dates[-1].day))

    # -----------------------------------------------------------
    def on_filter_changed(self, *_):
        self.apply_filters_and_refresh()

    # -----------------------------------------------------------
    def apply_filters_and_refresh(self):
        q = (self.search_input.text() or "").upper().strip()
        start = self.date_start.date().toPyDate()
        end = self.date_end.date().toPyDate()
        vtype = self.type_combo.currentData()

        filtered = []

        for r in self.all_rows:
            rec_id, track_id, plate_text, confidence, vehicle_class, timestamp, full_frame, plate_crop = r

            if q and q not in (plate_text or "").upper():
                continue

            try:
                dt = datetime.strptime(timestamp, "%Y%m%d_%H%M%S").date()
            except:
                continue

            if not (start <= dt <= end):
                continue

            if vtype is not None and int(vehicle_class) != int(vtype):
                continue

            filtered.append(r)

        self.filtered_rows = filtered
        self.refresh_table()

    # -----------------------------------------------------------
    def refresh_table(self):
        self.table.setRowCount(len(self.filtered_rows))

        for row_i, r in enumerate(self.filtered_rows):
            rec_id, track_id, plate_text, confidence, vehicle_class, timestamp, full_frame, plate_crop = r

            # Plate thumbnail
            plate_lbl = ClickableLabel(path=plate_crop, parent=self)
            plate_lbl.setPixmap(self.load_thumbnail(plate_crop))
            plate_lbl.setAlignment(Qt.AlignCenter)
            self.table.setCellWidget(row_i, 0, plate_lbl)

            # Frame thumbnail
            frame_lbl = ClickableLabel(path=full_frame, parent=self)
            frame_lbl.setPixmap(self.load_thumbnail(full_frame))
            frame_lbl.setAlignment(Qt.AlignCenter)
            self.table.setCellWidget(row_i, 1, frame_lbl)

            self.table.setItem(row_i, 2, QTableWidgetItem(plate_text))
            self.table.setItem(row_i, 3, QTableWidgetItem(f"{float(confidence):.2f}"))

            vname = VEHICLE_CLASS_MAP.get(int(vehicle_class), "UNKNOWN")
            self.table.setItem(row_i, 4, QTableWidgetItem(vname))
            self.table.setItem(row_i, 5, QTableWidgetItem(str(track_id)))

            try:
                dt = datetime.strptime(timestamp, "%Y%m%d_%H%M%S")
                formatted = dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                formatted = timestamp
            self.table.setItem(row_i, 6, QTableWidgetItem(formatted))

            self.table.setItem(row_i, 7, QTableWidgetItem(str(rec_id)))

    # -----------------------------------------------------------
    def load_thumbnail(self, path):
        if not path or not os.path.exists(path):
            img = QImage(THUMB_SIZE, THUMB_SIZE, QImage.Format_RGB32)
            img.fill(Qt.darkGray if current_theme != "LIGHT" else Qt.lightGray)
            return QPixmap.fromImage(img)

        return QPixmap(path).scaled(
            THUMB_SIZE, THUMB_SIZE,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

    # -----------------------------------------------------------
    def on_thumbnail_clicked(self, path):
        if not path or not os.path.exists(path):
            QMessageBox.warning(self, "Missing", "Image not found.")
            return

        viewer = ImageViewer(path, title=os.path.basename(path))
        viewer.show()
        viewer.raise_()
        self._viewer = viewer

    # -----------------------------------------------------------
    def on_row_double_click(self, row, col):
        item = self.table.item(row, 7)
        if not item:
            return

        rec_id = int(item.text())

        for r in self.filtered_rows:
            if int(r[0]) == rec_id:
                self.on_thumbnail_clicked(r[6])
                break

    # -----------------------------------------------------------
    def export_csv(self):
        if not self.filtered_rows:
            QMessageBox.information(self, "No data", "Nothing to export.")
            return

        fname, _ = QFileDialog.getSaveFileName(
            self, "Export CSV", "plate_history.csv", "CSV Files (*.csv)"
        )
        if not fname:
            return

        try:
            with open(fname, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "id", "track_id", "plate_text", "confidence",
                    "vehicle_class", "timestamp",
                    "full_frame_path", "plate_crop_path"
                ])
                for r in self.filtered_rows:
                    writer.writerow(r)

            QMessageBox.information(self, "Exported", f"Saved to:\n{fname}")

        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    # -----------------------------------------------------------
    def delete_selected(self):
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            QMessageBox.information(self, "No selection", "Select rows to delete.")
            return

        ids = []
        for s in selected:
            item = self.table.item(s.row(), 7)
            if item:
                ids.append(int(item.text()))

        if not ids:
            return

        if QMessageBox.question(
            self, "Confirm Delete",
            f"Delete {len(ids)} selected records?",
            QMessageBox.Yes | QMessageBox.No
        ) != QMessageBox.Yes:
            return

        deleted = 0
        for rid in ids:
            if self.db.delete_plate_history(rid):
                deleted += 1
                self.all_rows = [r for r in self.all_rows if int(r[0]) != rid]

        QMessageBox.information(self, "Deleted", f"{deleted} records removed.")
        self.apply_filters_and_refresh()

    # -----------------------------------------------------------
    def update_icons(self):
        """Reload toolbar icons when theme changes."""
        try:
            self.export_btn.setIcon(load_icon("download"))
            self.export_btn.setIconSize(self.ICON_SIZE)
        except:
            pass

        try:
            self.delete_btn.setIcon(load_icon("trash-can"))
            self.delete_btn.setIconSize(self.ICON_SIZE)
        except:
            pass

    # -----------------------------------------------------------
    def showEvent(self, event):
        self.table.setStyleSheet(get_table_style())
        super().showEvent(event)
