"""
批量检测页 - 文件夹选择 / 批量检测 / 结果预览列表
"""
import os
import cv2
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QPushButton, QFileDialog, QListWidget, QListWidgetItem,
    QProgressBar
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage


class BatchPanel(QWidget):
    folder_selected = pyqtSignal(str)
    batch_detect_clicked = pyqtSignal()
    batch_stop_clicked = pyqtSignal()
    preview_requested = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._folder_path = None
        self._results = []
        self._current_idx = -1
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        # ── 文件夹选择 ──
        grp_folder = QGroupBox("文件夹批量检测")
        grp_folder.setObjectName("ControlCard")
        gfl = QVBoxLayout(grp_folder)
        gfl.setSpacing(8)

        frow = QHBoxLayout()
        self.btn_select_folder = QPushButton("选择文件夹")
        self.btn_select_folder.setObjectName("PrimaryButton")
        self.btn_batch_detect = QPushButton("批量检测")
        self.btn_batch_detect.setObjectName("SuccessButton")
        self.btn_batch_stop = QPushButton("停止批量检测")
        self.btn_batch_stop.setObjectName("DangerButton")
        self.btn_batch_stop.setVisible(False)
        frow.addWidget(self.btn_select_folder)
        frow.addWidget(self.btn_batch_detect)
        frow.addWidget(self.btn_batch_stop)
        gfl.addLayout(frow)

        self.lbl_folder_path = QLabel("未选择文件夹")
        self.lbl_folder_path.setWordWrap(True)
        self.lbl_folder_path.setStyleSheet("color: #889; font-size: 10pt;")
        gfl.addWidget(self.lbl_folder_path)

        self.lbl_folder_info = QLabel("")
        self.lbl_folder_info.setStyleSheet("color: #666; font-size: 10pt;")
        gfl.addWidget(self.lbl_folder_info)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        gfl.addWidget(self.progress_bar)

        self.lbl_progress = QLabel("")
        self.lbl_progress.setStyleSheet("color: #334E68; font-size: 10pt;")
        gfl.addWidget(self.lbl_progress)

        layout.addWidget(grp_folder)

        # ── 结果预览列表 ──
        grp_results = QGroupBox("检测结果预览")
        grp_results.setObjectName("ControlCard")
        grl = QVBoxLayout(grp_results)
        grl.setSpacing(6)

        self.list_results = QListWidget()
        self.list_results.setMaximumHeight(160)
        self.list_results.itemClicked.connect(self._on_result_clicked)
        grl.addWidget(self.list_results)

        nav_row = QHBoxLayout()
        self.btn_prev_result = QPushButton("上一张")
        self.btn_next_result = QPushButton("下一张")
        self.btn_open_result_dir = QPushButton("打开目录")
        nav_row.addWidget(self.btn_prev_result)
        nav_row.addWidget(self.btn_next_result)
        nav_row.addWidget(self.btn_open_result_dir)
        grl.addLayout(nav_row)

        self.lbl_result_idx = QLabel("")
        self.lbl_result_idx.setStyleSheet("color: #666; font-size: 10pt;")
        grl.addWidget(self.lbl_result_idx)

        layout.addWidget(grp_results)
        layout.addStretch()

    def set_folder_info(self, image_count):
        self.lbl_folder_info.setText(f"检测到 {image_count} 张图片")

    def set_progress(self, done, total, filename=""):
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(done)
        self.lbl_progress.setText(f"已完成 {done} / {total}  |  {filename}")

    def add_result(self, file_name, source_path, result_path, detection_count):
        label = f"{file_name} | 目标: {detection_count}"
        item = QListWidgetItem(label)
        item.setData(Qt.ItemDataRole.UserRole, result_path)
        item.setData(Qt.ItemDataRole.UserRole + 1, source_path)
        self.list_results.addItem(item)
        self._results.append({
            "file_name": file_name,
            "source_path": source_path,
            "result_path": result_path,
            "detection_count": detection_count,
        })

    def _on_result_clicked(self, item):
        idx = self.list_results.row(item)
        if 0 <= idx < len(self._results):
            self._current_idx = idx
            r = self._results[idx]
            self.lbl_result_idx.setText(f"当前: {idx + 1} / {len(self._results)}")
            self.preview_requested.emit(r["source_path"], r["result_path"])

    def prev_result(self):
        if self._current_idx > 0:
            self.list_results.setCurrentRow(self._current_idx - 1)

    def next_result(self):
        if self._current_idx < len(self._results) - 1:
            self.list_results.setCurrentRow(self._current_idx + 1)

    def clear_results(self):
        self.list_results.clear()
        self._results.clear()
        self._current_idx = -1
        self.progress_bar.setVisible(False)
        self.lbl_progress.setText("")
        self.lbl_result_idx.setText("")
