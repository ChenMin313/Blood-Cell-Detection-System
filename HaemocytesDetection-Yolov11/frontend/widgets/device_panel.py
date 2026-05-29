"""
Device control page.

This page keeps the modern card layout while adapting the original
cameraControl.py, motor.py and imageProcess.py controllers through a hidden
QTreeWidget. The hardware/algorithm implementation remains in the legacy
modules; this file only restores controls, layout, signal wiring and guards.
"""
import os
import sys
import importlib.util

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QScrollArea,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def _ensure_legacy_image_module():
    """Prefer project image.py over the image/ data folder for legacy imports."""
    image_py = os.path.join(PROJECT_ROOT, "image.py")
    current = sys.modules.get("image")
    if current is not None and hasattr(current, "LowFrequencyFilter"):
        return
    if os.path.exists(image_py):
        spec = importlib.util.spec_from_file_location("image", image_py)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        sys.modules["image"] = module


_ensure_legacy_image_module()

from cameraControl import CameraController, GXIPY_AVAILABLE
from imageProcess import ImageProcessing
from motor import MotorController


LABEL_WIDTH = 110
CONTROL_HEIGHT = 34


class DevicePanel(QWidget):
    """Modern device panel that connects to the original device controllers."""

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self.setObjectName("DevicePanel")
        self.main_window = main_window
        self._cam_ctrl = None
        self._motor_ctrl = None
        self._img_proc = None

        self._tree = QTreeWidget()
        self._tree.setVisible(False)
        self._build_tree_structure()

        self.livePreview = QLabel()
        self.livePreview.setMinimumSize(320, 128)
        self.livePreview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.livePreview.setStyleSheet(
            "background-color: #1A1A2E; border: 1px solid #333; border-radius: 6px;"
        )

        self._init_ui()
        self._init_controllers()
        self._restore_visible_button_texts()
        self._apply_button_fonts()

        self._cam_status_timer = QTimer(self)
        self._cam_status_timer.timeout.connect(self._update_cam_status)
        self._cam_status_timer.start(500)

        self._clarity_timer = QTimer(self)
        self._clarity_timer.timeout.connect(self._clarity_update)
        self._clarity_timer.start(1000)

    @property
    def treeWidget(self):
        return self._tree

    @property
    def correct_plus(self):
        return self.main_window.correct_plus if self.main_window else None

    @property
    def correct_minus(self):
        return self.main_window.correct_minus if self.main_window else None

    @property
    def label_focus(self):
        return self.main_window.label_focus if self.main_window else None

    @property
    def label_phase(self):
        return self.main_window.label_phase if self.main_window else None

    def _build_tree_structure(self):
        self._tree.setColumnCount(2)
        self._tree.setHeaderLabels(["名称", "控件"])

        cam_item = QTreeWidgetItem(self._tree, ["相机控制"])
        for name in [
            "扫描相机",
            "打开相机",
            "开启预览",
            "图像采集",
            "曝光时间(us)",
            "相机增益(dB)",
            "采集时间(s)",
            "定时采集",
        ]:
            QTreeWidgetItem(cam_item, [name])

        motor_item = QTreeWidgetItem(self._tree, ["电机控制"])
        for name in [
            "串口号",
            "扫描串口",
            "打开串口",
            "电机选择",
            "电机使能",
            "关闭电机",
            "电机X",
            "电机Y",
            "电机Z",
        ]:
            QTreeWidgetItem(motor_item, [name])

        img_item = QTreeWidgetItem(self._tree, ["图像处理"])
        for name in [
            "当前图像清晰度",
            "更新配准",
            "图像配准",
            "离焦距离(mm)",
            "相位恢复",
        ]:
            QTreeWidgetItem(img_item, [name])

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        content = QWidget()
        content.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        self._build_camera_card(layout)
        self._build_motor_card(layout)
        self._build_image_process_card(layout)
        layout.addStretch()

        self.scroll_area.setWidget(content)
        main_layout.addWidget(self.scroll_area)

    def _new_card_layout(self, title):
        card = QGroupBox(title)
        card.setObjectName("ControlCard")
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        grid = QGridLayout(card)
        grid.setContentsMargins(14, 18, 14, 14)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        grid.setColumnMinimumWidth(0, LABEL_WIDTH)
        grid.setColumnStretch(0, 0)
        grid.setColumnStretch(1, 1)
        return card, grid

    def _add_row(self, grid, row, label_text, control):
        label = QLabel(label_text)
        label.setObjectName("FieldLabel")
        label.setFixedWidth(LABEL_WIDTH)
        label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(label, row, 0)
        grid.addWidget(control, row, 1)

    def _button_row(self, *buttons):
        box = QWidget()
        box.setStyleSheet("background: transparent;")
        row = QHBoxLayout(box)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        for button in buttons:
            self._fit_control(button)
            row.addWidget(button, 1)
        return box

    def _fit_control(self, widget):
        widget.setMinimumHeight(CONTROL_HEIGHT)
        widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        if isinstance(widget, QPushButton):
            widget.setMinimumWidth(116)

    def _restore_visible_button_texts(self):
        """Keep the visible card buttons readable after legacy controllers are attached."""
        button_texts = {
            "btn_scan_cam": "扫描相机",
            "btn_open_cam": "打开相机",
            "btn_preview": "开启预览",
            "btn_capture": "图像采集",
            "btn_close_cam": "关闭设备",
            "btn_scan_port": "扫描串口",
            "btn_serial_toggle": "打开串口",
            "btn_motor_enable": "电机使能",
            "btn_motor_disable": "关闭电机",
            "btn_update_reg": "更新配准",
            "btn_do_reg": "图像配准",
            "btn_phase_retrieval": "相位恢复",
        }
        for attr, text in button_texts.items():
            button = getattr(self, attr, None)
            if button is not None:
                button.setText(text)
                button.setToolTip(text)
                button.setAccessibleName(text)

    def _apply_button_fonts(self):
        font = QFont("Microsoft YaHei UI", 10)
        font.setBold(True)
        for button in self.findChildren(QPushButton):
            button.setFont(font)

    def _build_camera_card(self, outer_layout):
        self.cam_card, grid = self._new_card_layout("相机控制模块")

        self.lbl_cam_status = QLabel("未连接")
        self.lbl_cam_status.setObjectName("StatusDisconnected")
        self._add_row(grid, 0, "状态", self.lbl_cam_status)

        self.btn_scan_cam = QPushButton("扫描相机")
        self.btn_scan_cam.setObjectName("PrimaryButton")
        self.btn_open_cam = QPushButton("打开相机")
        self.btn_preview = QPushButton("开启预览")
        self.btn_preview.setObjectName("SuccessButton")
        self.btn_capture = QPushButton("图像采集")
        self.btn_close_cam = QPushButton("关闭相机")
        self.btn_close_cam.setObjectName("DangerButton")

        self._add_row(grid, 1, "相机扫描", self.btn_scan_cam)
        self._add_row(grid, 2, "相机开关", self.btn_open_cam)
        self._add_row(grid, 3, "预览/采集", self._button_row(self.btn_preview, self.btn_capture))

        self.edit_exposure = QLineEdit("5")
        self.edit_gain = QLineEdit("0")
        self.edit_acq_time = QLineEdit("1")
        for edit in (self.edit_exposure, self.edit_gain, self.edit_acq_time):
            self._fit_control(edit)
        self._add_row(grid, 4, "曝光时间(us)", self.edit_exposure)
        self._add_row(grid, 5, "相机增益(dB)", self.edit_gain)
        self._add_row(grid, 6, "采集时间(s)", self.edit_acq_time)

        self.chk_timed = QCheckBox("定时采集")
        self.chk_timed.setMinimumHeight(CONTROL_HEIGHT)
        self.chk_timed.setStyleSheet("QCheckBox { padding-left: 0px; }")
        self._add_row(grid, 7, "定时采集", self.chk_timed)
        self._add_row(grid, 8, "关闭设备", self.btn_close_cam)

        self._add_row(grid, 9, "实时预览", self.livePreview)
        outer_layout.addWidget(self.cam_card)

    def _build_motor_card(self, outer_layout):
        self.motor_card, grid = self._new_card_layout("电机控制模块")

        self.lbl_serial_status = QLabel("未打开")
        self.lbl_serial_status.setObjectName("StatusDisconnected")
        self._add_row(grid, 0, "状态", self.lbl_serial_status)

        self.combo_port = QComboBox()
        self.btn_scan_port = QPushButton("扫描串口")
        self.btn_scan_port.setObjectName("PrimaryButton")
        self.btn_serial_toggle = QPushButton("打开串口")
        self.btn_serial_toggle.setObjectName("SuccessButton")
        self.combo_motor = QComboBox()
        self.combo_motor.addItems(["MotorX", "MotorY", "MotorZ"])
        self.btn_motor_enable = QPushButton("电机使能")
        self.btn_motor_disable = QPushButton("关闭电机")
        self.btn_motor_disable.setObjectName("WarningButton")

        for widget in (self.combo_port, self.btn_scan_port, self.btn_serial_toggle, self.combo_motor):
            self._fit_control(widget)
        self._add_row(grid, 1, "串口号", self.combo_port)
        self._add_row(grid, 2, "串口扫描", self.btn_scan_port)
        self._add_row(grid, 3, "串口开关", self.btn_serial_toggle)
        self._add_row(grid, 4, "电机", self.combo_motor)
        self._add_row(grid, 5, "电机操作", self._button_row(self.btn_motor_enable, self.btn_motor_disable))

        self.edit_motor_X = QLineEdit("19200")
        self.edit_motor_Y = QLineEdit("19200")
        self.edit_motor_Z = QLineEdit("19200")
        for edit in (self.edit_motor_X, self.edit_motor_Y, self.edit_motor_Z):
            self._fit_control(edit)
        self._add_row(grid, 6, "电机X", self.edit_motor_X)
        self._add_row(grid, 7, "电机Y", self.edit_motor_Y)
        self._add_row(grid, 8, "电机Z", self.edit_motor_Z)

        outer_layout.addWidget(self.motor_card)

    def _build_image_process_card(self, outer_layout):
        self.img_proc_card, grid = self._new_card_layout("图像处理模块")

        self.lbl_clarity_val = QLabel("未识别到图像")
        self.lbl_clarity_val.setObjectName("StatusTag")
        self._add_row(grid, 0, "当前图像清晰度", self.lbl_clarity_val)

        self.btn_update_reg = QPushButton("更新配准")
        self.btn_update_reg.setObjectName("PrimaryButton")
        self.btn_do_reg = QPushButton("图像配准")
        self.edit_defocus = QLineEdit("1")
        self.btn_phase_retrieval = QPushButton("相位恢复")
        self.btn_phase_retrieval.setObjectName("SuccessButton")
        for widget in (self.btn_update_reg, self.btn_do_reg, self.edit_defocus, self.btn_phase_retrieval):
            self._fit_control(widget)

        self._add_row(grid, 1, "配准参考", self.btn_update_reg)
        self._add_row(grid, 2, "图像配准", self.btn_do_reg)
        self._add_row(grid, 3, "离焦距离(mm)", self.edit_defocus)
        self._add_row(grid, 4, "相位恢复", self.btn_phase_retrieval)

        help_label = QLabel(
            "流程：打开相机或加载图像 -> 确认原始图像 -> 更新配准 -> 图像配准 -> "
            "输入离焦距离 -> 相位恢复。结果显示在左侧结果区和“图像处理”页。"
        )
        help_label.setWordWrap(True)
        help_label.setStyleSheet("color: #5C6F82; font-size: 9.5pt;")
        self._add_row(grid, 5, "使用流程", help_label)

        outer_layout.addWidget(self.img_proc_card)

    def _init_controllers(self):
        try:
            self._cam_ctrl = CameraController(self)
            self.btn_scan_cam.clicked.connect(self._on_scan_camera)
            self.btn_open_cam.clicked.connect(self._on_open_camera)
            self.btn_preview.clicked.connect(self._on_preview_camera)
            self.btn_capture.clicked.connect(self._on_capture_image)
            self.btn_close_cam.clicked.connect(self._on_close_cam)
            self.chk_timed.stateChanged.connect(self._on_timed_acq)
            self.edit_exposure.returnPressed.connect(self._on_set_exposure)
            self.edit_gain.returnPressed.connect(self._on_set_gain)
        except Exception as exc:
            print(f"相机控制器初始化失败: {exc}")
            self._cam_ctrl = None

        try:
            self._motor_ctrl = MotorController(self)
            self.btn_scan_port.clicked.connect(self._on_scan_ports)
            self.btn_serial_toggle.clicked.connect(self._on_serial_toggle)
            self.btn_motor_enable.clicked.connect(self._on_motor_enable)
            self.btn_motor_disable.clicked.connect(self._on_motor_disable)
            self.edit_motor_X.returnPressed.connect(self._on_move_x)
            self.edit_motor_Y.returnPressed.connect(self._on_move_y)
            self.edit_motor_Z.returnPressed.connect(self._on_move_z)
            self.combo_port.currentTextChanged.connect(self._sync_port_to_motor)
            self.combo_motor.currentTextChanged.connect(self._sync_motor_sel)
            self._motor_ctrl.serialScan()
            self._sync_ports_from_motor()
            self._sync_motor_positions_from_ctrl()
        except Exception as exc:
            print(f"电机控制器初始化失败: {exc}")
            self._motor_ctrl = None

        try:
            self._img_proc = ImageProcessing(self)
            if self._cam_ctrl is not None:
                self._img_proc.cameraController = self._cam_ctrl
            self.btn_update_reg.clicked.connect(self._on_update_registration)
            self.btn_do_reg.clicked.connect(self._on_image_registration)
            self.btn_phase_retrieval.clicked.connect(self._on_phase_retrieval)
        except Exception as exc:
            print(f"图像处理控制器初始化失败: {exc}")
            self._img_proc = None

    def _message(self, text, icon=QMessageBox.Icon.Warning):
        if self.main_window and hasattr(self.main_window, "statusbar"):
            self.main_window.statusbar.showMessage(text, 5000)
        box = QMessageBox(self)
        box.setIcon(icon)
        box.setWindowTitle("提示")
        box.setText(text)
        box.exec()

    def _on_scan_camera(self):
        if self._cam_ctrl is None or not GXIPY_AVAILABLE:
            self._message("未检测到相机或相机驱动不可用")
            return
        try:
            self._cam_ctrl.btn_camScan()
            if not getattr(self._cam_ctrl, "camera_scan_success", False):
                self._message("未检测到相机或相机驱动不可用")
        except Exception as exc:
            print(f"扫描相机失败: {exc}")
            self._message("未检测到相机或相机驱动不可用")

    def _on_open_camera(self):
        if self._cam_ctrl is None:
            self._message("相机打开失败或硬件未连接")
            return
        try:
            self._cam_ctrl.btn_camOnorOff()
            if not getattr(self._cam_ctrl, "open_camera_flag", False):
                self._message("相机打开失败或硬件未连接")
        except Exception as exc:
            print(f"打开相机失败: {exc}")
            self._message("相机打开失败或硬件未连接")

    def _on_preview_camera(self):
        if self._cam_ctrl is None:
            self._message("相机打开失败或硬件未连接")
            return
        try:
            self._cam_ctrl.btn_camPreview()
            if not getattr(self._cam_ctrl, "open_camera_flag", False):
                self._message("相机打开失败或硬件未连接")
        except Exception as exc:
            print(f"开启预览失败: {exc}")
            self._message("相机打开失败或硬件未连接")

    def _on_capture_image(self):
        if self._cam_ctrl is None:
            self._message("相机打开失败或硬件未连接")
            return
        try:
            self._cam_ctrl.btn_saveImage()
            self._display_current_camera_image()
            if not getattr(self._cam_ctrl, "open_camera_flag", False):
                self._message("相机打开失败或硬件未连接")
        except Exception as exc:
            print(f"图像采集失败: {exc}")
            self._message("相机打开失败或硬件未连接")

    def _on_set_exposure(self):
        if self._cam_ctrl and self._cam_ctrl.open_camera_flag:
            self._cam_ctrl.lineEdit_expTime.setText(self.edit_exposure.text())
            self._cam_ctrl.btn_setExposure()

    def _on_set_gain(self):
        if self._cam_ctrl and self._cam_ctrl.open_camera_flag:
            self._cam_ctrl.lineEdit_cmosGain.setText(self.edit_gain.text())
            self._cam_ctrl.btn_setGain()

    def _on_timed_acq(self, state):
        if self._cam_ctrl is None:
            self.chk_timed.blockSignals(True)
            self.chk_timed.setChecked(False)
            self.chk_timed.blockSignals(False)
            self._message("相机打开失败或硬件未连接")
            return
        try:
            self._cam_ctrl.lineEdit_timeAcquisition.setText(self.edit_acq_time.text() or "1")
            self._cam_ctrl.checkBox_timeAcquisition.setCheckState(
                Qt.CheckState.Checked if state == Qt.CheckState.Checked.value else Qt.CheckState.Unchecked
            )
            self._cam_ctrl.toggleTimeAcquisition(state)
        except Exception as exc:
            print(f"定时采集失败: {exc}")
            self._message("相机打开失败或硬件未连接")

    def _on_close_cam(self):
        if self._cam_ctrl is None:
            self._message("相机打开失败或硬件未连接")
            return
        try:
            if self._cam_ctrl.start_flag == 1:
                self._cam_ctrl.btn_camPreview()
            if self._cam_ctrl.open_camera_flag:
                self._cam_ctrl.btn_camOnorOff()
        except Exception as exc:
            print(f"关闭相机失败: {exc}")
            self._message("相机打开失败或硬件未连接")

    def _display_current_camera_image(self):
        if not self.main_window or self._cam_ctrl is None:
            return
        image = getattr(self._cam_ctrl, "image", None)
        if image is not None and hasattr(self.main_window, "img_original"):
            self.main_window.img_original.set_image(image)

    def _update_cam_status(self):
        if self._cam_ctrl is None:
            self._set_status_label(self.lbl_cam_status, "未连接", False)
            self.btn_open_cam.setText("打开相机")
            self.btn_preview.setText("开启预览")
            return

        if self._cam_ctrl.camera_scan_success and self._cam_ctrl.open_camera_flag:
            if self._cam_ctrl.start_flag == 1:
                self._set_status_label(self.lbl_cam_status, "预览中", True)
            else:
                self._set_status_label(self.lbl_cam_status, "已连接", True)
        elif self._cam_ctrl.camera_scan_success:
            self._set_status_label(self.lbl_cam_status, "已扫描", False)
        else:
            self._set_status_label(self.lbl_cam_status, "未连接", False)

        self.btn_open_cam.setText("关闭相机" if self._cam_ctrl.open_camera_flag else "打开相机")
        self.btn_preview.setText("停止预览" if self._cam_ctrl.start_flag == 1 else "开启预览")
        self.btn_open_cam.setToolTip(self.btn_open_cam.text())
        self.btn_preview.setToolTip(self.btn_preview.text())
        self._display_current_camera_image()

    def _set_status_label(self, label, text, ok):
        label.setText(text)
        if ok:
            label.setStyleSheet(
                "border-radius:10px;padding:3px 8px;background-color:#D4EDDA;"
                "color:#155724;font-size:10pt;"
            )
        else:
            label.setStyleSheet(
                "border-radius:10px;padding:3px 8px;background-color:#FFF3CD;"
                "color:#856404;font-size:10pt;"
            )

    def _on_scan_ports(self):
        if self._motor_ctrl is None:
            self._message("串口未连接或被占用")
            return
        try:
            self._motor_ctrl.serialScan()
            self._sync_ports_from_motor()
        except Exception as exc:
            print(f"扫描串口失败: {exc}")
            self._message("串口未连接或被占用")

    def _on_serial_toggle(self):
        if self._motor_ctrl is None:
            self._message("串口未连接或被占用")
            return
        try:
            self._sync_port_to_motor(self.combo_port.currentText())
            self._motor_ctrl.serialControl()
            self._sync_ports_from_motor()
            if not self._motor_ctrl.isSerialOpen:
                self._message("串口未连接或被占用")
        except Exception as exc:
            print(f"串口开关失败: {exc}")
            self._message("串口未连接或被占用")

    def _on_motor_enable(self):
        if self._motor_ctrl is None:
            self._message("串口未连接或被占用")
            return
        try:
            self._sync_motor_sel(self.combo_motor.currentText())
            self._motor_ctrl.dianjiInit()
            self._sync_motor_positions_from_ctrl()
        except Exception as exc:
            print(f"电机使能失败: {exc}")
            self._message("串口未连接或被占用")

    def _on_motor_disable(self):
        if self._motor_ctrl is None or not hasattr(self._motor_ctrl, "autoFocus"):
            self._message("关闭电机逻辑未检测到或硬件未连接")
            return
        try:
            self._sync_motor_sel(self.combo_motor.currentText())
            self._motor_ctrl.autoFocus()
        except Exception as exc:
            print(f"关闭电机失败: {exc}")
            self._message("关闭电机逻辑未检测到或硬件未连接")

    def _on_move_x(self):
        if self._motor_ctrl:
            self._motor_ctrl.lineEdit_motor_x.setText(self.edit_motor_X.text())
            self._motor_ctrl.dianjiX()

    def _on_move_y(self):
        if self._motor_ctrl:
            self._motor_ctrl.lineEdit_motor_y.setText(self.edit_motor_Y.text())
            self._motor_ctrl.dianjiY()

    def _on_move_z(self):
        if self._motor_ctrl:
            self._motor_ctrl.lineEdit_motor_z.setText(self.edit_motor_Z.text())
            self._motor_ctrl.dianjiZ()

    def _sync_port_to_motor(self, text):
        if self._motor_ctrl and hasattr(self._motor_ctrl, "comboBox_serial"):
            idx = self._motor_ctrl.comboBox_serial.findText(text)
            if idx >= 0:
                self._motor_ctrl.comboBox_serial.setCurrentIndex(idx)

    def _sync_motor_sel(self, text):
        if self._motor_ctrl and hasattr(self._motor_ctrl, "comboBox_motorInit"):
            idx = self._motor_ctrl.comboBox_motorInit.findText(text)
            if idx >= 0:
                self._motor_ctrl.comboBox_motorInit.setCurrentIndex(idx)

    def _sync_ports_from_motor(self):
        if self._motor_ctrl and hasattr(self._motor_ctrl, "comboBox_serial"):
            current = self.combo_port.currentText()
            self.combo_port.blockSignals(True)
            self.combo_port.clear()
            for i in range(self._motor_ctrl.comboBox_serial.count()):
                self.combo_port.addItem(self._motor_ctrl.comboBox_serial.itemText(i))
            if current:
                idx = self.combo_port.findText(current)
                if idx >= 0:
                    self.combo_port.setCurrentIndex(idx)
            self.combo_port.blockSignals(False)

        if self._motor_ctrl and self._motor_ctrl.isSerialOpen:
            self._set_status_label(self.lbl_serial_status, "已打开", True)
            self.btn_serial_toggle.setText("关闭串口")
        else:
            self._set_status_label(self.lbl_serial_status, "未打开", False)
            self.btn_serial_toggle.setText("打开串口")
        self.btn_serial_toggle.setToolTip(self.btn_serial_toggle.text())

    def _sync_motor_positions_from_ctrl(self):
        if self._motor_ctrl is None:
            return
        try:
            self.edit_motor_X.setText(self._motor_ctrl.lineEdit_motor_x.text())
            self.edit_motor_Y.setText(self._motor_ctrl.lineEdit_motor_y.text())
            self.edit_motor_Z.setText(self._motor_ctrl.lineEdit_motor_z.text())
        except Exception:
            pass

    def _on_update_registration(self):
        if self._img_proc is None:
            self._message("未检测到图像处理逻辑或硬件未连接")
            return
        try:
            self._img_proc.updateRegistrationMatrix()
            if self.main_window and hasattr(self.main_window, "statusbar"):
                self.main_window.statusbar.showMessage(
                    "更新配准完成或已尝试读取当前原始图像作为配准参考", 5000
                )
        except Exception as exc:
            print(f"更新配准失败: {exc}")
            self._message("未获取到图像，请先打开相机预览或采集图像")

    def _on_image_registration(self):
        if self._img_proc is None:
            self._message("未检测到图像处理逻辑或硬件未连接")
            return
        try:
            self._img_proc.imageRegistration()
            if self.main_window and hasattr(self.main_window, "statusbar"):
                self.main_window.statusbar.showMessage("当前显示为图像配准结果", 5000)
            self._mirror_registration_to_result()
        except Exception as exc:
            print(f"图像配准失败: {exc}")
            self._message("图像配准失败，请先更新配准并确认当前图像可用")

    def _on_phase_retrieval(self):
        if self._img_proc is None:
            self._message("未检测到图像处理逻辑或硬件未连接")
            return
        try:
            self._img_proc.lineEdit_defocus.setText(self.edit_defocus.text() or "1")
            self._img_proc.setDefocus()
            self._img_proc.phaseretrieval()
            if self.main_window and hasattr(self.main_window, "statusbar"):
                self.main_window.statusbar.showMessage("当前显示为相位恢复结果", 5000)
            self._mirror_phase_to_result()
        except Exception as exc:
            print(f"相位恢复失败: {exc}")
            self._message("相位恢复失败，请先执行图像配准并检查离焦距离")

    def _mirror_registration_to_result(self):
        if not self.main_window or not hasattr(self.main_window, "img_result"):
            return
        img = getattr(self._img_proc, "img_plus", None)
        if img is not None:
            self.main_window.img_result.set_image(img)

    def _mirror_phase_to_result(self):
        if not self.main_window or not hasattr(self.main_window, "img_result"):
            return
        focus = getattr(self._img_proc, "img_plus", None)
        if focus is not None:
            self.main_window.img_result.set_image(focus)

    def _clarity_update(self):
        if self._img_proc and hasattr(self._img_proc, "label_imgclarity"):
            txt = self._img_proc.label_imgclarity.text()
            if txt:
                self.lbl_clarity_val.setText(txt)
