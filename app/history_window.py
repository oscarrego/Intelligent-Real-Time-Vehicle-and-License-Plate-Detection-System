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

from app.database import DatabaseHelper
from app.image_viewer import ImageViewer

THUMB_SIZE = 80   # Medium thumbnails

# Map YOLO class ID -> Label
VEHICLE_CLASS_MAP = {
    0: "CAR",
    1: "BIKE",
    2: "TRUCK",
    3: "BUS",
    4: "AUTO",
    5: "UNKNOWN"
}


class ClickableLabel(QLabel):
    """QLabel that emits clicked with an associated payload (path)."""
    def __init__(self, path=None, parent=None):
        super().__init__(parent)
        self.path = path

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # re-emit by calling parent's handler if exists
            if hasattr(self.parent(), "on_thumbnail_clicked"):
                self.parent().on_thumbnail_clicked(self.path)
        super().mousePressEvent(event)


class HistoryWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Plate Detection History — Dashboard")
        self.setGeometry(300, 180, 1000, 640)

        self.db = DatabaseHelper()

        # raw rows from DB
        self.all_rows = []  # list of tuples as returned by DB
        # filtered rows shown in table
        self.filtered_rows = []

        self.init_ui()
        self.load_all_rows()
        self.apply_filters_and_refresh()

    # ---------------- UI ----------------
    def init_ui(self):
        layout = QVBoxLayout(self)

        # Title
        title = QLabel("📄 License Plate Detection — History Dashboard")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size:18px; font-weight:bold;")
        layout.addWidget(title)

        # Toolbar (Search, Date range, Type, Export, Delete)
        toolbar = QHBoxLayout()

        # Search by plate text
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search plate text...")
        self.search_input.textChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.search_input)

        # Date range: start / end
        self.date_start = QDateEdit(calendarPopup=True)
        self.date_start.setDisplayFormat("yyyy-MM-dd")
        self.date_end = QDateEdit(calendarPopup=True)
        self.date_end.setDisplayFormat("yyyy-MM-dd")
        # defaults: no restriction -> set wide range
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
        self.type_combo.addItem("All")
        # Add names from VEHICLE_CLASS_MAP
        for k in sorted(VEHICLE_CLASS_MAP.keys()):
            self.type_combo.addItem(VEHICLE_CLASS_MAP[k], userData=k)
        self.type_combo.currentIndexChanged.connect(self.on_filter_changed)
        toolbar.addWidget(self.type_combo)

        # Export CSV
        self.export_btn = QPushButton("⬇ Export CSV")
        self.export_btn.clicked.connect(self.export_csv)
        toolbar.addWidget(self.export_btn)

        # Delete selected
        self.delete_btn = QPushButton("🗑 Delete Selected")
        self.delete_btn.clicked.connect(self.delete_selected)
        toolbar.addWidget(self.delete_btn)

        layout.addLayout(toolbar)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "",  # plate crop thumbnail
            "",  # full frame thumbnail
            "Plate Text",
            "Confidence",
            "Vehicle Type",
            "Timestamp",
            "ID"  # hidden id (for actions)
        ])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setIconSize(QSize(THUMB_SIZE, THUMB_SIZE))
        self.table.verticalHeader().setDefaultSectionSize(THUMB_SIZE + 8)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)

        # hide the ID column visually but keep for data
        self.table.setColumnHidden(6, True)

        # keep dark-mode friendly stylesheet (unchanged)
        self.table.setStyleSheet("""
            QHeaderView::section {
                background-color: #2b2b2b;
                color: white;
                padding: 6px;
                font-size: 14px;
                border: 1px solid #444;
            }
            QTableWidget {
                background-color: #1e1e1e;
                color: white;
                gridline-color: #444;
                font-size: 13px;
            }
        """)

        # double-click row to open full frame
        self.table.cellDoubleClicked.connect(self.on_cell_double_clicked)

        layout.addWidget(self.table)
        self.setLayout(layout)

    # ---------------- Data ----------------
    def load_all_rows(self):
        """Load all rows from DB into memory (self.all_rows)."""
        rows = self.db.get_history()
        # rows: id, plate_text, confidence, vehicle_class, timestamp, full_frame_path, plate_crop_path
        self.all_rows = rows

        # ensure date widgets have sensible min/max
        try:
            if rows:
                # parse first timestamp (they are ordered DESC by id)
                dates = [datetime.strptime(r[4], "%Y%m%d_%H%M%S") for r in rows]
                earliest = min(dates)
                latest = max(dates)
                self.date_start.setDate(QDate(earliest.year, earliest.month, earliest.day))
                self.date_end.setDate(QDate(latest.year, latest.month, latest.day))
        except Exception:
            pass

    def apply_filters_and_refresh(self):
        """Apply filters (search, date, type) to all_rows and refresh table."""
        q = self.search_input.text().strip().upper()
        start_qdate = self.date_start.date().toPyDate()
        end_qdate = self.date_end.date().toPyDate()
        # inclusive end: include whole day
        selected_type_index = self.type_combo.currentIndex()
        selected_type_data = None
        if selected_type_index > 0:
            selected_type_data = self.type_combo.currentData()  # integer class id
        # build filtered list
        filtered = []
        for r in self.all_rows:
            rec_id, plate_text, confidence, vehicle_class, timestamp_str, full_frame, plate_crop = r

            # plate text filter
            if q and q not in (plate_text or "").upper():
                continue

            # date filter
            try:
                dt = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S").date()
            except Exception:
                continue
            if dt < start_qdate or dt > end_qdate:
                continue

            # vehicle type
            if selected_type_data is not None and int(vehicle_class) != int(selected_type_data):
                continue

            filtered.append(r)

        self.filtered_rows = filtered
        self.refresh_table()

    def refresh_table(self):
        """Clear table and populate using self.filtered_rows"""
        self.table.setRowCount(len(self.filtered_rows))
        for row_i, row in enumerate(self.filtered_rows):
            rec_id, plate_text, confidence, vehicle_class, timestamp_str, full_frame, plate_crop = row

            # Plate crop thumbnail (clickable)
            crop_label = ClickableLabel(path=plate_crop, parent=self)
            crop_pix = self.load_thumbnail(plate_crop)
            crop_label.setPixmap(crop_pix)
            crop_label.setAlignment(Qt.AlignCenter)
            crop_label.path = plate_crop
            self.table.setCellWidget(row_i, 0, crop_label)

            # Full frame thumbnail (clickable)
            frame_label = ClickableLabel(path=full_frame, parent=self)
            frame_pix = self.load_thumbnail(full_frame)
            frame_label.setPixmap(frame_pix)
            frame_label.setAlignment(Qt.AlignCenter)
            frame_label.path = full_frame
            self.table.setCellWidget(row_i, 1, frame_label)

            # Plate text
            self.table.setItem(row_i, 2, QTableWidgetItem(plate_text))
            # Confidence
            self.table.setItem(row_i, 3, QTableWidgetItem(f"{float(confidence):.2f}"))
            # Vehicle type (name)
            vehicle_name = VEHICLE_CLASS_MAP.get(int(vehicle_class), "UNKNOWN")
            self.table.setItem(row_i, 4, QTableWidgetItem(vehicle_name))
            # Timestamp (format to readable)
            try:
                dt = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                ts_readable = dt.strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                ts_readable = timestamp_str
            self.table.setItem(row_i, 5, QTableWidgetItem(ts_readable))
            # ID (hidden)
            self.table.setItem(row_i, 6, QTableWidgetItem(str(rec_id)))

    # ---------------- UI helpers ----------------
    def load_thumbnail(self, path):
        """Return QPixmap scaled thumbnail (fallback placeholder if missing)."""
        if not path or not os.path.exists(path):
            img = QImage(THUMB_SIZE, THUMB_SIZE, QImage.Format_RGB32)
            img.fill(Qt.darkGray)
            return QPixmap.fromImage(img)
        pix = QPixmap(path)
        return pix.scaled(THUMB_SIZE, THUMB_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    # ---------------- Events ----------------
    def on_filter_changed(self, *_):
        self.apply_filters_and_refresh()

    def on_thumbnail_clicked(self, path):
        """Open clicked image in ImageViewer."""
        if not path or not os.path.exists(path):
            QMessageBox.warning(self, "Not found", "Image not available.")
            return
        viewer = ImageViewer(path, title=os.path.basename(path))
        viewer.show()
        viewer.raise_()
        # Keep reference so it doesn't get garbage-collected
        self._viewer = viewer

    def on_cell_double_clicked(self, row, col):
        """Double-click any cell -> open full frame (column 1)"""
        # get full frame path from hidden ID column's row data
        try:
            item = self.table.item(row, 6)
            if not item:
                return
            rec_id = int(item.text())
            # find row in filtered_rows by id
            for r in self.filtered_rows:
                if int(r[0]) == rec_id:
                    full_frame = r[5]
                    self.on_thumbnail_clicked(full_frame)
                    return
        except Exception:
            pass

    # ---------------- Actions ----------------
    def export_csv(self):
        """Export current filtered rows to CSV."""
        if not self.filtered_rows:
            QMessageBox.information(self, "No data", "Nothing to export.")
            return
        fname, _ = QFileDialog.getSaveFileName(self, "Export CSV", "plate_history.csv", "CSV files (*.csv)")
        if not fname:
            return

        try:
            with open(fname, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["id", "plate_text", "confidence", "vehicle_class", "timestamp", "full_frame_path", "plate_crop_path"])
                for r in self.filtered_rows:
                    writer.writerow(r)
            QMessageBox.information(self, "Exported", f"Exported {len(self.filtered_rows)} rows to:\n{fname}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to export CSV:\n{e}")

    def delete_selected(self):
        """Delete the selected row(s) with confirmation."""
        sel = self.table.selectionModel().selectedRows()
        if not sel:
            QMessageBox.information(self, "No selection", "Please select one or more rows to delete.")
            return

        # collect IDs
        ids = []
        for model_index in sel:
            row = model_index.row()
            id_item = self.table.item(row, 6)
            if id_item:
                try:
                    ids.append(int(id_item.text()))
                except Exception:
                    pass

        if not ids:
            QMessageBox.information(self, "No valid ID", "Cannot determine selected record IDs.")
            return

        # confirm
        resp = QMessageBox.question(self, "Confirm Delete", f"Delete {len(ids)} selected record(s)? This will also remove image files.", QMessageBox.Yes | QMessageBox.No)
        if resp != QMessageBox.Yes:
            return

        deleted = 0
        for rid in ids:
            ok = self.db.delete_plate_history(rid)
            if ok:
                deleted += 1
                # also remove from self.all_rows
                self.all_rows = [r for r in self.all_rows if int(r[0]) != rid]

        if deleted:
            QMessageBox.information(self, "Deleted", f"Deleted {deleted} record(s).")
        else:
            QMessageBox.warning(self, "Not deleted", "No records deleted (check logs).")

        # refresh table
        self.apply_filters_and_refresh()
