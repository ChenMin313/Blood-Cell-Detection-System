"""
智能检测页 - 模型选择 / 图片检测 / 视频检测 / 最近结果预览
"""
import os
import cv2
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QPushButton, QFileDialog, QListWidget, QListWidgetItem, QSplitter
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage


class DetectionPanel(QWidget):
    image_selected = pyqtSignal(str, object)
    video_selected = pyqtSignal(str)
    detect_image_clicked = pyqtSignal()
    detect_video_clicked = pyqtSignal()
    stop_video_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._image_path = None
        self._video_path = None
        self._result_records = []
        self._current_idx = -1
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        # ── 模型选择 ──
        grp_model = QGroupBox("模型选择")
        grp_model.setObjectName("ControlCard")
        gl = QVBoxLayout(grp_model)
        gl.setSpacing(8)

        row_m = QHBoxLayout()
        self.btn_select_model = QPushButton("选择模型")
        self.btn_select_model.setObjectName("PrimaryButton")
        self.lbl_model_path = QLabel("未加载模型")
        self.lbl_model_path.setWordWrap(True)
        self.lbl_model_path.setStyleSheet("color: #889; font-size: 10pt;")
        row_m.addWidget(self.btn_select_model)
        row_m.addWidget(self.lbl_model_path, 1)
        gl.addLayout(row_m)

        model_info_row = QHBoxLayout()
        self.lbl_model_status = QLabel("占位检测模式")
        self.lbl_model_status.setObjectName("StatusDisconnected")
        model_info_row.addWidget(self.lbl_model_status)
        model_info_row.addStretch()
        gl.addLayout(model_info_row)

        layout.addWidget(grp_model)

        # ── 图片检测 ──
        grp_img = QGroupBox("图片检测")
        grp_img.setObjectName("ControlCard")
        gil = QVBoxLayout(grp_img)
        gil.setSpacing(8)

        row_i1 = QHBoxLayout()
        self.btn_select_image = QPushButton("选择图片")
        self.btn_select_image.setObjectName("PrimaryButton")
        self.btn_image_detect = QPushButton("图片检测")
        self.btn_image_detect.setObjectName("SuccessButton")
        row_i1.addWidget(self.btn_select_image)
        row_i1.addWidget(self.btn_image_detect)
        gil.addLayout(row_i1)

        self.lbl_image_path = QLabel("未选择图片")
        self.lbl_image_path.setWordWrap(True)
        self.lbl_image_path.setStyleSheet("color: #889; font-size: 10pt;")
        gil.addWidget(self.lbl_image_path)

        self.lbl_image_info = QLabel("")
        self.lbl_image_info.setStyleSheet("color: #666; font-size: 10pt;")
        gil.addWidget(self.lbl_image_info)

        layout.addWidget(grp_img)

        # ── 视频检测 ──
        grp_vid = QGroupBox("视频检测")
        grp_vid.setObjectName("ControlCard")
        gvl = QVBoxLayout(grp_vid)
        gvl.setSpacing(8)

        row_v1 = QHBoxLayout()
        self.btn_select_video = QPushButton("选择视频")
        self.btn_select_video.setObjectName("PrimaryButton")
        self.btn_video_detect = QPushButton("开始检测")
        self.btn_video_detect.setObjectName("SuccessButton")
        self.btn_video_stop = QPushButton("停止")
        self.btn_video_stop.setObjectName("DangerButton")
        self.btn_video_stop.setEnabled(False)
        row_v1.addWidget(self.btn_select_video)
        row_v1.addWidget(self.btn_video_detect)
        row_v1.addWidget(self.btn_video_stop)
        gvl.addLayout(row_v1)

        self.lbl_video_path = QLabel("未选择视频")
        self.lbl_video_path.setWordWrap(True)
        self.lbl_video_path.setStyleSheet("color: #889; font-size: 10pt;")
        gvl.addWidget(self.lbl_video_path)
        layout.addWidget(grp_vid)

        # ── 最近检测记录 ──
        grp_rec = QGroupBox("最近检测记录")
        grp_rec.setObjectName("ControlCard")
        grl = QVBoxLayout(grp_rec)
        grl.setSpacing(6)

        self.list_records = QListWidget()
        self.list_records.setMaximumHeight(140)
        self.list_records.itemClicked.connect(self._on_record_clicked)
        grl.addWidget(self.list_records)

        nav_row = QHBoxLayout()
        self.btn_prev = QPushButton("上一张")
        self.btn_next = QPushButton("下一张")
        self.btn_open_dir = QPushButton("打开目录")
        nav_row.addWidget(self.btn_prev)
        nav_row.addWidget(self.btn_next)
        nav_row.addWidget(self.btn_open_dir)
        grl.addLayout(nav_row)

        self.lbl_record_idx = QLabel("")
        self.lbl_record_idx.setStyleSheet("color: #666; font-size: 10pt;")
        grl.addWidget(self.lbl_record_idx)

        layout.addWidget(grp_rec)
        layout.addStretch()

    def set_model_status(self, loaded, path=""):
        if loaded:
            self.lbl_model_path.setText(path)
            self.lbl_model_path.setStyleSheet("color: #237B4B; font-size: 10pt;")
            self.lbl_model_status.setText("模型已加载")
            self.lbl_model_status.setObjectName("StatusConnected")
            self.lbl_model_status.setStyleSheet("border-radius: 10px; padding: 3px 8px; background-color: #D4EDDA; color: #155724; font-size: 10pt;")
        else:
            self.lbl_model_path.setText(path or "未加载模型")
            self.lbl_model_status.setText("占位检测模式")
            self.lbl_model_status.setObjectName("StatusDisconnected")
            self.lbl_model_status.setStyleSheet("border-radius: 10px; padding: 3px 8px; background-color: #FFF3CD; color: #856404; font-size: 10pt;")

    def set_image_info(self, text):
        self.lbl_image_info.setText(text)

    def add_record(self, task_type, file_name, elapsed, detection_count):
        label = f"[{task_type}] {file_name} | 耗时: {elapsed:.3f}s | 目标: {detection_count}"
        item = QListWidgetItem(label)
        self.list_records.insertItem(0, item)
        self._result_records.insert(0, {
            "task_type": task_type,
            "file_name": file_name,
            "elapsed": elapsed,
            "detection_count": detection_count,
        })

    def _on_record_clicked(self, item):
        idx = self.list_records.row(item)
        self._current_idx = idx
        self.lbl_record_idx.setText(f"当前: {idx + 1} / {len(self._result_records)}")

    def clear_records(self):
        self.list_records.clear()
        self._result_records.clear()
        self._current_idx = -1
        self.lbl_record_idx.setText("")
