# app/history_window.py (PyQt6 version) - fixed timestamp parsing + robustness

import os
import csv
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QHBoxLayout, QLineEdit, QPushButton,
    QComboBox, QFileDialog, QDateEdit, QMessageBox
)
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import QEvent, Qt, QSize, QDate, QTimer

from app.image_viewer import ImageViewer
from src import theme_manager
from src.app_identity import apply_window_icon
from src.theme_manager import (
    get_table_style,
    get_widget_style,
    register_widget,
    dispatcher
)
from src.icon_loader import load_icon
from src.window_utils import (
    apply_mica_effect,
    configure_operational_workspace,
    enforce_maximized,
    prepare_mica_window,
    show_operational_workspace,
)

THUMB_SIZE = 80




class ClickableLabel(QLabel):
    """Thumbnail that opens full image on click."""
    def __init__(self, path=None, parent=None):
        super().__init__(parent)
        self.path = path

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if hasattr(self.parent(), "on_thumbnail_clicked"):
                self.parent().on_thumbnail_clicked(self.path)
        super().mousePressEvent(event)


class HistoryWindow(QWidget):

    ICON_SIZE = QSize(22, 22)

    def __init__(self, database=None):
        super().__init__()
        prepare_mica_window(self, "HistoryWindow")
        apply_window_icon(self)
        configure_operational_workspace(self)

        self._owns_db = database is None
        if database is not None:
            self.db = database
        else:
            from app.database import DatabaseHelper
            self.db = DatabaseHelper()

        self.setWindowTitle("Analytics & Records | Sentinel")
        self.setMinimumSize(1000, 620)

        self.all_rows = []
        self.filtered_rows = []
        self._viewer = None

        self.init_ui()
        self.load_all_rows()
        self.apply_filters_and_refresh()

        register_widget(self)
        try:
            dispatcher.theme_changed.connect(self.update_theme)
        except:
            pass

    # -----------------------------------------------------------
    def update_theme(self, *_):
        self.table.setStyleSheet(get_table_style())
        self.title_label.setStyleSheet(
            "font-size:18px; font-weight:600; " + get_widget_style()
        )
        apply_mica_effect(self)
        self.update_icons()

    # -----------------------------------------------------------
    def center_window(self):
        qr = self.frameGeometry()
        cp = self.screen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    # -----------------------------------------------------------
    def init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(0)

        panel = QWidget()
        panel.setObjectName("HistoryPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(18, 16, 18, 18)
        layout.setSpacing(12)
        root.addWidget(panel)

        self.title_label = QLabel("License Plate Detection History")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet(
            "font-size:18px; font-weight:600; " + get_widget_style()
        )
        layout.addWidget(self.title_label)

        # ---------------- Toolbar ----------------
        toolbar = QHBoxLayout()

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
        self.type_combo.addItems(["CAR", "MOTORBIKE", "TRUCK", "BUS", "AUTO", "UNKNOWN"])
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
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Plate", "Frame", "Plate Text", "Confidence",
            "Vehicle Type", "Timestamp", "ID"
        ])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setIconSize(QSize(THUMB_SIZE, THUMB_SIZE))
        self.table.verticalHeader().setDefaultSectionSize(THUMB_SIZE + 8)
        self.table.setColumnHidden(6, True)
        self.table.setStyleSheet(get_table_style())
        self.table.cellDoubleClicked.connect(self.on_row_double_click)

        header = self.table.horizontalHeader()
        for i in range(7):
            if i == 2:
                header.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
            else:
                header.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)

        layout.addWidget(self.table)

    # -----------------------------------------------------------
    def show_workspace(self):
        show_operational_workspace(self)

    # -----------------------------------------------------------
    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            QTimer.singleShot(0, lambda: enforce_maximized(self))

    # -----------------------------------------------------------
    def load_all_rows(self):
        """
        Load rows from DB into self.all_rows.
        Parse timestamps robustly - try microsecond format first, then fallback.
        """
        rows = self.db.get_history()
        self.all_rows = rows

        dates = []

        for r in rows:
            ts = r[5]

            if not ts:
                continue

            # Try full microsecond format first, then fallback to short format
            parsed = None
            try:
                parsed = datetime.strptime(ts, "%Y%m%d_%H%M%S_%f")
            except Exception:
                try:
                    parsed = datetime.strptime(ts, "%Y%m%d_%H%M%S")
                except Exception:
                    parsed = None

            if parsed:
                dates.append(parsed)

        if dates:
            dates.sort()
            self.date_start.setDate(
                QDate(dates[0].year, dates[0].month, dates[0].day)
            )
            self.date_end.setDate(
                QDate(dates[-1].year, dates[-1].month, dates[-1].day)
            )

    # -----------------------------------------------------------
    def on_filter_changed(self, *_):
        self.apply_filters_and_refresh()

    # -----------------------------------------------------------
    def apply_filters_and_refresh(self):
        q = (self.search_input.text() or "").upper().strip()
        start = self.date_start.date().toPyDate()
        end = self.date_end.date().toPyDate()
        vtype = self.type_combo.currentText()

        filtered = []

        for r in self.all_rows:
            # expect tuple: id, track_id, plate_text, confidence, vehicle_class, timestamp, full_frame, plate_crop
            rec_id, _, plate_text, confidence, vehicle_class, timestamp, full_frame, plate_crop = r

            # search filter
            if q and q not in (plate_text or "").upper():
                continue

            # timestamp parsing - robust attempt
            try:
                ts = timestamp or ""
                parsed = None
                try:
                    parsed = datetime.strptime(ts, "%Y%m%d_%H%M%S_%f").date()
                except Exception:
                    try:
                        parsed = datetime.strptime(ts, "%Y%m%d_%H%M%S").date()
                    except Exception:
                        parsed = None

                if parsed is None:
                    # if timestamp couldn't be parsed, skip this row (avoid crash)
                    continue

                dt = parsed
            except Exception:
                continue

            # date range filter
            if not (start <= dt <= end):
                continue

            # vehicle type filter
            if vtype != "All":
                if (vehicle_class or "").upper() != vtype:
                    continue


            filtered.append(r)

        self.filtered_rows = filtered
        self.refresh_table()

    # -----------------------------------------------------------
    def refresh_table(self):
        self.table.setRowCount(len(self.filtered_rows))

        for row_i, r in enumerate(self.filtered_rows):
            rec_id, track_id, plate_text, confidence, vehicle_class, timestamp, full_frame, plate_crop = r

            plate_lbl = ClickableLabel(path=plate_crop, parent=self)
            plate_lbl.setPixmap(self.load_thumbnail(plate_crop))
            plate_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setCellWidget(row_i, 0, plate_lbl)

            frame_lbl = ClickableLabel(path=full_frame, parent=self)
            frame_lbl.setPixmap(self.load_thumbnail(full_frame))
            frame_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setCellWidget(row_i, 1, frame_lbl)

            item = QTableWidgetItem(plate_text or "")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row_i, 2, item)
            try:
                conf_item = QTableWidgetItem(f"{float(confidence):.2f}")
                conf_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row_i, 3, conf_item)
            except:
                self.table.setItem(row_i, 3, QTableWidgetItem("0.00"))

            vname = vehicle_class or "UNKNOWN"
            veh_item = QTableWidgetItem(vname)
            veh_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row_i, 4, veh_item)

            

            # Format timestamp for display (robust)
            formatted = timestamp or ""
            try:
                if timestamp:
                    try:
                        dt = datetime.strptime(timestamp, "%Y%m%d_%H%M%S_%f")
                    except Exception:
                        dt = datetime.strptime(timestamp, "%Y%m%d_%H%M%S")
                    formatted = dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                formatted = timestamp or ""

            self.table.setItem(row_i, 5, QTableWidgetItem(formatted))
            self.table.setItem(row_i, 6, QTableWidgetItem(str(rec_id)))

    # -----------------------------------------------------------
    def load_thumbnail(self, path):
        # If path missing or file doesn't exist, return a blank colored pixmap
        if not path or not os.path.exists(path):
            img = QImage(THUMB_SIZE, THUMB_SIZE, QImage.Format.Format_RGB32)
            img.fill(
                Qt.GlobalColor.darkGray
                if theme_manager.current_theme != "LIGHT"
                else Qt.GlobalColor.lightGray
            )
            return QPixmap.fromImage(img)

        # Safe scaling with PyQt6 enums
        return QPixmap(path).scaled(
            THUMB_SIZE, THUMB_SIZE,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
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
        item = self.table.item(row, 6)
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
                    "id", "plate_text", "confidence",
                    "vehicle_class", "timestamp",
                    "full_frame_path", "plate_crop_path"
                ])
                for r in self.filtered_rows:
                    rec_id, _, plate_text, confidence, vehicle_class, timestamp, full_frame, plate_crop = r
                    writer.writerow([
                        rec_id,
                        plate_text,
                        confidence,
                        vehicle_class,
                        timestamp,
                        full_frame,
                        plate_crop
                    ])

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
            item = self.table.item(s.row(), 6)
            if item:
                ids.append(int(item.text()))

        if not ids:
            return

        if QMessageBox.question(
            self, "Confirm Delete",
            f"Delete {len(ids)} selected records?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        ) != QMessageBox.StandardButton.Yes:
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
        # Refresh style and re-apply filters in case DB changed while window hidden
        self.table.setStyleSheet(get_table_style())
        apply_mica_effect(self)
        enforce_maximized(self)
        # reload rows and refresh to pick up any new entries
        try:
            self.load_all_rows()
            self.apply_filters_and_refresh()
        except:
            pass
        super().showEvent(event)

    # -----------------------------------------------------------
    def closeEvent(self, event):
        theme_manager.unregister_widget(self)
        if self._owns_db:
            try:
                self.db.close()
            except Exception:
                pass
        super().closeEvent(event)
