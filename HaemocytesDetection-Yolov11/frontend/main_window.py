"""
主窗口 - 智能血细胞检测系统设计
布局：左侧图像工作区 | 右侧功能分页
"""
import sys
import os
import cv2
import numpy as np

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QGroupBox, QLabel, QPushButton, QTabWidget, QStatusBar,
    QMessageBox, QFileDialog, QMenuBar, QMenu, QToolBar, QApplication
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QAction, QPixmap, QImage, QIcon

from frontend.widgets.image_viewer import ImageViewer
from frontend.widgets.video_player import VideoPlayer
from frontend.widgets.detection_panel import DetectionPanel
from frontend.widgets.batch_panel import BatchPanel
from frontend.widgets.statistics_panel import StatisticsPanel
from frontend.widgets.export_panel import ExportPanel
from frontend.widgets.device_panel import DevicePanel

from backend.detector import Detector
from backend.detection_service import DetectionService
from backend.statistics_service import StatisticsService
from backend.export_service import ExportService

# 硬件服务（可选）
try:
    from backend.camera_service import CameraService
except Exception:
    CameraService = None
try:
    from backend.motor_service import MotorService
except Exception:
    MotorService = None
try:
    from backend.image_process_service import ImageProcessService
except Exception:
    ImageProcessService = None


class DropAreaImageViewer(ImageViewer):
    """支持拖放图片/视频文件的ImageViewer"""
    file_dropped = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls and hasattr(self, 'file_dropped') and self.file_dropped:
            self.file_dropped(urls[0].toLocalFile())


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("智能血细胞检测系统设计")
        self.setMinimumSize(1280, 820)

        # 后端服务
        self.detector = Detector()
        self.detection_service = DetectionService(self.detector)
        self.statistics_service = StatisticsService(self.detector)
        self.export_service = ExportService(self.detector)
        self.camera_service = None
        self.motor_service = None
        self.img_proc_service = None

        # 图像路径状态
        self._current_image_path = None
        self._current_video_path = None
        self._current_folder_path = None
        self._batch_results = []
        self._batch_current_idx = -1

        # 校正/相位预览标签
        self.correct_plus = None
        self.correct_minus = None
        self.label_focus = None
        self.label_phase = None

        self._init_hardware_services()
        self._build_ui()
        self._connect_signals()
        self._load_stylesheet()
        self.statusbar.showMessage("系统就绪 | 占位检测模式，请选择有效模型", 5000)

    def _init_hardware_services(self):
        try:
            self.camera_service = CameraService()
        except Exception as e:
            print(f"相机服务不可用: {e}")
        try:
            self.motor_service = MotorService()
        except Exception as e:
            print(f"电机服务不可用: {e}")
        try:
            self.img_proc_service = ImageProcessService()
            if self.camera_service:
                self.img_proc_service.set_camera_service(self.camera_service)
        except Exception as e:
            print(f"图像处理服务不可用: {e}")

    # ─────────────────── 构建 UI ───────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(4)

        # ── 标题栏 ──
        title_bar = QHBoxLayout()
        title_label = QLabel("智能血细胞检测系统设计")
        title_label.setObjectName("AppTitle")
        title_bar.addWidget(title_label)
        title_bar.addStretch()
        root.addLayout(title_bar)

        # ── 工具栏 ──
        toolbar = QToolBar()
        toolbar.setMovable(False)
        toolbar.addAction(QAction("📁 打开图片", self, triggered=self._toolbar_open_image))
        toolbar.addAction(QAction("🎬 打开视频", self, triggered=self._toolbar_open_video))
        toolbar.addAction(QAction("📂 打开文件夹", self, triggered=self._toolbar_open_folder))
        toolbar.addSeparator()
        toolbar.addAction(QAction("🧪 检测", self, triggered=lambda: self._on_image_detect()))
        self.addToolBar(toolbar)

        # ── 水平分割器 ──
        self.h_splitter = QSplitter(Qt.Orientation.Horizontal)

        # ═══ 左侧：图像工作区 ═══
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(4)

        self.v_splitter = QSplitter(Qt.Orientation.Vertical)

        # 原始图像组
        grp_orig = QGroupBox("原始图像")
        grp_orig.setObjectName("PreviewBox")
        gol = QVBoxLayout(grp_orig)
        self.img_original = DropAreaImageViewer("原始图像预览区\n\n支持拖放图片文件")
        self.img_original.file_dropped = self._on_file_dropped
        gol.addWidget(self.img_original)

        # 检测结果图像组
        grp_result = QGroupBox("检测结果图像")
        grp_result.setObjectName("PreviewBox")
        grl = QVBoxLayout(grp_result)
        self.img_result = ImageViewer("检测结果显示区")
        grl.addWidget(self.img_result)

        self.v_splitter.addWidget(grp_orig)
        self.v_splitter.addWidget(grp_result)
        self.v_splitter.setStretchFactor(0, 1)
        self.v_splitter.setStretchFactor(1, 1)
        left_layout.addWidget(self.v_splitter)
        self.h_splitter.addWidget(left_widget)

        # ═══ 右侧：QTabWidget ═══
        self.right_tabs = QTabWidget()
        self.right_tabs.setMinimumWidth(390)
        self.right_tabs.setObjectName("RightControlTabs")

        # 设备控制页
        self.device_panel = DevicePanel(main_window=self)
        self.right_tabs.addTab(self.device_panel, "设备控制")

        # 智能检测页
        self.detection_panel = DetectionPanel()
        self.right_tabs.addTab(self.detection_panel, "智能检测")

        # 视频检测页
        self.video_tab = QWidget()
        self._build_video_tab()
        self.right_tabs.addTab(self.video_tab, "视频检测")

        # 批量检测页
        self.batch_panel = BatchPanel()
        self.right_tabs.addTab(self.batch_panel, "批量检测")

        # 统计分析页
        self.statistics_panel = StatisticsPanel()
        self.statistics_panel.set_statistics_service(self.statistics_service)
        self.right_tabs.addTab(self.statistics_panel, "统计分析")

        # 数据导出页
        self.export_panel = ExportPanel()
        self.export_panel.set_export_service(self.export_service)
        self.right_tabs.addTab(self.export_panel, "数据导出")

        # 图像处理/历史算法页
        self.imgproc_tab = QWidget()
        self._build_imgproc_tab()
        self.right_tabs.addTab(self.imgproc_tab, "图像处理")

        self.h_splitter.addWidget(self.right_tabs)
        self.h_splitter.setStretchFactor(0, 7)
        self.h_splitter.setStretchFactor(1, 3)
        self.h_splitter.setSizes([800, 420])

        root.addWidget(self.h_splitter, 1)

        # ── 状态栏 ──
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)

        # ── 菜单栏 ──
        menubar = self.menuBar()
        file_menu = menubar.addMenu("文件(&F)")
        file_menu.addAction(QAction("打开图片(&I)", self, triggered=self._toolbar_open_image))
        file_menu.addAction(QAction("打开视频(&V)", self, triggered=self._toolbar_open_video))
        file_menu.addAction(QAction("打开文件夹(&D)", self, triggered=self._toolbar_open_folder))
        file_menu.addSeparator()
        file_menu.addAction(QAction("退出(&Q)", self, triggered=self.close))

        help_menu = menubar.addMenu("帮助(&H)")
        help_menu.addAction(QAction("关于(&A)", self, triggered=lambda: QMessageBox.about(
            self, "关于", "智能血细胞检测系统设计 v3.0\n\n"
            "功能：相机控制 · 电机控制 · 图像配准 · 相位恢复\n"
            "智能检测 · 视频检测 · 批量检测 · 统计分析 · 数据导出"
        )))

    def _build_video_tab(self):
        layout = QVBoxLayout(self.video_tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # 视频选择
        grp_vid = QGroupBox("视频控制")
        grp_vid.setObjectName("ControlCard")
        gvl = QVBoxLayout(grp_vid)
        gvl.setSpacing(8)

        row1 = QHBoxLayout()
        self.btn_select_video_full = QPushButton("选择视频文件")
        self.btn_select_video_full.setObjectName("PrimaryButton")
        row1.addWidget(self.btn_select_video_full)
        gvl.addLayout(row1)

        self.lbl_video_full_path = QLabel("未选择视频")
        self.lbl_video_full_path.setWordWrap(True)
        self.lbl_video_full_path.setStyleSheet("color: #889; font-size: 10pt;")
        gvl.addWidget(self.lbl_video_full_path)

        layout.addWidget(grp_vid)

        # 视频播放器
        grp_player = QGroupBox("视频播放控制")
        grp_player.setObjectName("ControlCard")
        gpl = QVBoxLayout(grp_player)
        self.video_player = VideoPlayer()
        self.video_player.frame_callback = self._on_video_player_frame
        self.video_player.seek_callback = self._on_video_seek_frame
        gpl.addWidget(self.video_player)
        layout.addWidget(grp_player)

        # 视频检测控制
        grp_vdet = QGroupBox("视频检测")
        grp_vdet.setObjectName("ControlCard")
        gvdl = QVBoxLayout(grp_vdet)
        gvdl.setSpacing(8)

        vdrow = QHBoxLayout()
        self.btn_video_detect_full = QPushButton("开始视频检测")
        self.btn_video_detect_full.setObjectName("SuccessButton")
        self.btn_video_stop_full = QPushButton("停止检测")
        self.btn_video_stop_full.setObjectName("DangerButton")
        self.btn_video_stop_full.setEnabled(False)
        vdrow.addWidget(self.btn_video_detect_full)
        vdrow.addWidget(self.btn_video_stop_full)
        gvdl.addLayout(vdrow)

        self.lbl_video_detect_status = QLabel("")
        self.lbl_video_detect_status.setStyleSheet("color: #666; font-size: 10pt;")
        gvdl.addWidget(self.lbl_video_detect_status)

        layout.addWidget(grp_vdet)
        layout.addStretch()

    def _build_imgproc_tab(self):
        layout = QVBoxLayout(self.imgproc_tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        info_label = QLabel(
            "图像处理/历史算法\n\n"
            "本页包含图像配准与相位恢复的结果预览，\n"
            "以及校正预览和相位预览的历史功能入口。\n\n"
            "· 配准/校正结果：显示图像配准的校正图像对\n"
            "· 相位恢复结果：显示相位恢复的聚焦和相位图像\n\n"
            "图像配准和相位恢复需要先通过相机采集图像，\n"
            "在设备控制页完成配准和相位恢复操作后，\n"
            "结果将显示在下方预览区。"
        )
        info_label.setWordWrap(True)
        info_label.setStyleSheet("color: #334E68; font-size: 10.5pt; padding: 10px;")
        layout.addWidget(info_label)

        # 配准/校正结果
        grp_reg = QGroupBox("配准/校正结果")
        grp_reg.setObjectName("ControlCard")
        reg_layout = QVBoxLayout(grp_reg)
        reg_row = QHBoxLayout()
        self.correct_plus = ImageViewer("校正图像 (plus)")
        self.correct_minus = ImageViewer("校正图像 (minus)")
        reg_row.addWidget(self.correct_plus)
        reg_row.addWidget(self.correct_minus)
        reg_layout.addLayout(reg_row)
        layout.addWidget(grp_reg)

        # 相位恢复结果
        grp_phase = QGroupBox("相位恢复结果")
        grp_phase.setObjectName("ControlCard")
        phase_layout = QVBoxLayout(grp_phase)
        phase_row = QHBoxLayout()
        self.label_focus = ImageViewer("聚焦图像")
        self.label_phase = ImageViewer("相位图像")
        phase_row.addWidget(self.label_focus)
        phase_row.addWidget(self.label_phase)
        phase_layout.addLayout(phase_row)
        layout.addWidget(grp_phase)

        # 手动触发按钮
        btn_row = QHBoxLayout()
        self.btn_show_reg_results = QPushButton("刷新配准结果")
        self.btn_show_reg_results.setObjectName("PrimaryButton")
        self.btn_show_phase_results = QPushButton("刷新相位结果")
        self.btn_show_phase_results.setObjectName("SuccessButton")
        btn_row.addWidget(self.btn_show_reg_results)
        btn_row.addWidget(self.btn_show_phase_results)
        layout.addLayout(btn_row)

        layout.addStretch()

    def _load_stylesheet(self):
        qss_path = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                "frontend", "styles", "app_style.qss")
        # Try relative path first, then absolute
        if not os.path.exists(qss_path):
            qss_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "styles", "app_style.qss")
        if not os.path.exists(qss_path):
            qss_path = os.path.join("frontend", "styles", "app_style.qss")
        if os.path.exists(qss_path):
            with open(qss_path, "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())

    # ─────────────────── 信号连接 ───────────────────
    def _connect_signals(self):
        # 检测面板
        self.detection_panel.btn_select_model.clicked.connect(self._on_select_model)
        self.detection_panel.btn_select_image.clicked.connect(self._on_select_image)
        self.detection_panel.btn_image_detect.clicked.connect(self._on_image_detect)
        self.detection_panel.btn_select_video.clicked.connect(self._on_select_video)
        self.detection_panel.btn_video_detect.clicked.connect(self._on_video_detect_quick)
        self.detection_panel.btn_video_stop.clicked.connect(self._on_video_stop_quick)
        self.detection_panel.btn_prev.clicked.connect(self._on_prev_record)
        self.detection_panel.btn_next.clicked.connect(self._on_next_record)
        self.detection_panel.btn_open_dir.clicked.connect(self._on_open_image_results)

        # 视频检测页
        self.btn_select_video_full.clicked.connect(self._on_select_video)
        self.btn_video_detect_full.clicked.connect(self._on_video_detect_full)
        self.btn_video_stop_full.clicked.connect(self._on_stop_video_full)

        # 批量面板
        self.batch_panel.btn_select_folder.clicked.connect(self._on_select_folder)
        self.batch_panel.btn_batch_detect.clicked.connect(self._on_batch_detect)
        self.batch_panel.btn_batch_stop.clicked.connect(self._on_batch_stop)
        self.batch_panel.btn_prev_result.clicked.connect(self.batch_panel.prev_result)
        self.batch_panel.btn_next_result.clicked.connect(self.batch_panel.next_result)
        self.batch_panel.btn_open_result_dir.clicked.connect(self._on_open_folder_results)
        self.batch_panel.preview_requested.connect(self._on_batch_preview)

        # 统计面板
        self.statistics_panel.btn_refresh.clicked.connect(self._on_refresh_stats)
        self.statistics_panel.btn_clear.clicked.connect(self._on_clear_stats)

        # 导出面板
        self.export_panel.btn_choose_dir.clicked.connect(self.export_panel.choose_export_dir)
        self.export_panel.btn_export_csv.clicked.connect(self.export_panel.export_csv)
        self.export_panel.btn_export_json.clicked.connect(self.export_panel.export_json)
        self.export_panel.btn_export_excel.clicked.connect(self.export_panel.export_excel)
        self.export_panel.btn_open_dir.clicked.connect(self.export_panel.open_export_dir)
        self.export_panel.btn_clear_data.clicked.connect(self.export_panel.clear_data)

        # 图像处理
        self.btn_show_reg_results.clicked.connect(self._on_refresh_reg_results)
        self.btn_show_phase_results.clicked.connect(self._on_refresh_phase_results)

    # ─────────────────── 工具栏 ───────────────────
    def _toolbar_open_image(self):
        self._on_select_image()

    def _toolbar_open_video(self):
        self._on_select_video()

    def _toolbar_open_folder(self):
        self._on_select_folder()

    # ─────────────────── 拖放 ───────────────────
    def _on_file_dropped(self, filepath):
        ext = os.path.splitext(filepath)[1].lower()
        if ext in ('.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff'):
            self._current_image_path = filepath
            self.detection_panel._image_path = filepath
            self.detection_panel.lbl_image_path.setText(filepath)
            self.detection_panel.lbl_image_path.setStyleSheet("color: #237B4B; font-size: 10pt;")
            frame = cv2.imread(filepath)
            if frame is not None:
                self.img_original.set_image(frame)
                self.statusbar.showMessage(f"已加载图片: {os.path.basename(filepath)}")
        elif ext in ('.mp4', '.avi', '.mov', '.mkv'):
            self._current_video_path = filepath
            self._load_video_to_player(filepath)

    # ─────────────────── 模型 ───────────────────
    def _on_select_model(self):
        try:
            path, _ = QFileDialog.getOpenFileName(
                self, "选择模型文件", "",
                "模型文件 (*.pt *.onnx *.pth);;所有文件 (*.*)"
            )
            if path:
                ok, msg = self.detector.load_model(path)
                self.detection_panel.set_model_status(ok, path if ok else msg)
                if ok:
                    self.statusbar.showMessage(f"模型加载成功: {os.path.basename(path)}")
                else:
                    self.statusbar.showMessage(msg)
        except Exception as e:
            self.statusbar.showMessage(f"选择模型出错: {e}")

    # ─────────────────── 图片检测 ───────────────────
    def _on_select_image(self):
        try:
            path, _ = QFileDialog.getOpenFileName(
                self, "选择图片", "",
                "图片文件 (*.jpg *.jpeg *.png *.bmp *.tif *.tiff);;所有文件 (*.*)"
            )
            if path:
                self._current_image_path = path
                self.detection_panel._image_path = path
                self.detection_panel.lbl_image_path.setText(path)
                self.detection_panel.lbl_image_path.setStyleSheet("color: #237B4B; font-size: 10pt;")
                frame = cv2.imread(path)
                if frame is not None:
                    self.img_original.set_image(frame)
                    h, w = frame.shape[:2]
                    self.detection_panel.set_image_info(f"分辨率: {w}x{h}")
                    self.statusbar.showMessage(f"已加载图片: {os.path.basename(path)}")
                else:
                    self.statusbar.showMessage("图片读取失败")
        except Exception as e:
            self.statusbar.showMessage(f"选择图片出错: {e}")

    def _on_image_detect(self):
        try:
            path = getattr(self, "_current_image_path", None)
            if not path:
                QMessageBox.warning(self, "提示", "请先选择图片")
                return
            frame = cv2.imread(path)
            if frame is None:
                QMessageBox.warning(self, "提示", "图片读取失败")
                return

            result_img, detections, elapsed = self.detector.detect_image(
                frame, source_path=path, task_type="image"
            )
            self.detector.stats["image_count"] += 1

            self.img_original.set_image(frame)
            self.img_result.set_image(result_img)

            os.makedirs("results/image_results", exist_ok=True)
            out_name = f"detected_{os.path.basename(path)}"
            out_path = os.path.join("results", "image_results", out_name)
            cv2.imwrite(out_path, result_img)

            self.detection_panel.add_record(
                "图片", os.path.basename(path), elapsed, len(detections)
            )

            msg = f"图片检测完成 | 目标: {len(detections)} | 耗时: {elapsed:.3f}s"
            if not self.detector.model_loaded:
                msg += " | 占位检测模式"
            self.statusbar.showMessage(msg)
        except Exception as e:
            self.statusbar.showMessage(f"图片检测出错: {e}")

    # ─────────────────── 视频检测 ───────────────────
    def _on_select_video(self):
        try:
            path, _ = QFileDialog.getOpenFileName(
                self, "选择视频", "",
                "视频文件 (*.mp4 *.avi *.mov *.mkv);;所有文件 (*.*)"
            )
            if path:
                self._load_video_to_player(path)
        except Exception as e:
            self.statusbar.showMessage(f"选择视频出错: {e}")

    def _load_video_to_player(self, path):
        self._current_video_path = path
        self.detection_panel._video_path = path
        self.detection_panel.lbl_video_path.setText(path)
        self.detection_panel.lbl_video_path.setStyleSheet("color: #237B4B; font-size: 10pt;")
        self.lbl_video_full_path.setText(path)
        self.lbl_video_full_path.setStyleSheet("color: #237B4B; font-size: 10pt;")

        ok, result = self.video_player.load_video(path)
        if ok:
            self.statusbar.showMessage(f"已加载视频: {os.path.basename(path)}")
            if result is not None:
                self.img_original.set_image(result)
        else:
            QMessageBox.warning(self, "提示", result)
            self.statusbar.showMessage(f"视频加载失败: {result}")

    def _on_video_player_frame(self, frame):
        if frame is not None:
            self.img_original.set_image(frame)
            # 边播放边检测
            result_img, detections, elapsed = self.detector.detect_image(
                frame, source_path=self._current_video_path, task_type="video"
            )
            self.detector.stats["video_frame_count"] += 1
            self.img_result.set_image(result_img)
            self.lbl_video_detect_status.setText(
                f"帧: {self.video_player._current_frame}/{self.video_player._total_frames} | "
                f"目标: {len(detections)}"
            )

    def _on_video_seek_frame(self, frame):
        if frame is not None:
            self.img_original.set_image(frame)

    def _on_video_detect_quick(self):
        if not self._current_video_path:
            QMessageBox.warning(self, "提示", "请先选择视频")
            return
        self.right_tabs.setCurrentWidget(self.video_tab)
        self.video_player.play()
        self.btn_video_stop_full.setEnabled(True)
        self.btn_video_detect_full.setEnabled(False)
        self.statusbar.showMessage("视频检测中...")

    def _on_video_detect_full(self):
        if not self._current_video_path:
            QMessageBox.warning(self, "提示", "请先选择视频")
            return
        self.video_player.play()
        self.btn_video_stop_full.setEnabled(True)
        self.btn_video_detect_full.setEnabled(False)
        self.statusbar.showMessage("视频检测中...")

    def _on_video_stop_quick(self):
        self.video_player.stop()
        self.statusbar.showMessage("视频检测已停止")

    def _on_stop_video_full(self):
        self.video_player.stop()
        self.btn_video_stop_full.setEnabled(False)
        self.btn_video_detect_full.setEnabled(True)
        self.statusbar.showMessage("视频检测已停止")

    # ─────────────────── 批量检测 ───────────────────
    def _on_select_folder(self):
        try:
            path = QFileDialog.getExistingDirectory(self, "选择文件夹")
            if path:
                self._current_folder_path = path
                self.batch_panel._folder_path = path
                self.batch_panel.lbl_folder_path.setText(path)
                self.batch_panel.lbl_folder_path.setStyleSheet("color: #237B4B; font-size: 10pt;")
                self.batch_panel.clear_results()

                exts = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff")
                count = 0
                for f in os.listdir(path):
                    if f.lower().endswith(exts):
                        count += 1
                self.batch_panel.set_folder_info(count)
                self.statusbar.showMessage(f"已选择文件夹: {path} ({count}张图片)")
        except Exception as e:
            self.statusbar.showMessage(f"选择文件夹出错: {e}")

    def _on_batch_detect(self):
        try:
            path = getattr(self, "_current_folder_path", None)
            if not path:
                QMessageBox.warning(self, "提示", "请先选择文件夹")
                return
            if not os.path.isdir(path):
                QMessageBox.warning(self, "提示", "文件夹不存在")
                return

            self.batch_panel.clear_results()
            self._batch_results = []
            self._batch_current_idx = -1

            exts = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff")
            files = sorted([f for f in os.listdir(path) if f.lower().endswith(exts)])
            total = len(files)
            if total == 0:
                QMessageBox.warning(self, "提示", "文件夹中没有支持的图片文件")
                return

            output_dir = os.path.join("results", "folder_results")
            os.makedirs(output_dir, exist_ok=True)

            self.batch_panel.btn_batch_detect.setEnabled(False)
            self.batch_panel.btn_batch_stop.setVisible(True)
            self._batch_output_dir = output_dir

            self._batch_worker = self.detection_service.detect_folder_async(
                path,
                progress_callback=self._on_batch_progress,
                finish_callback=self._on_batch_finished,
                error_callback=self._on_batch_error,
                output_dir=output_dir,
            )
            self.statusbar.showMessage(f"批量检测开始 ({total} 张图片)...")
        except Exception as e:
            self.statusbar.showMessage(f"批量检测出错: {e}")

    def _on_batch_progress(self, done, total, filename):
        self.batch_panel.set_progress(done, total, filename)

    def _on_batch_finished(self, total, results_list):
        self.batch_panel.btn_batch_detect.setEnabled(True)
        self.batch_panel.btn_batch_stop.setVisible(False)
        self._batch_results = results_list
        self._batch_current_idx = -1

        for r in results_list:
            self.batch_panel.add_result(
                r["file_name"], r["source_path"], r["result_path"],
                len(r.get("detections", []))
            )

        self.batch_panel.lbl_progress.setText(f"批量检测完成，共处理 {total} 张图片")
        self.statusbar.showMessage(f"批量检测完成 ({total} 张)，结果保存至 {self._batch_output_dir}")
        QMessageBox.information(self, "提示",
            f"批量检测完成！\n共处理 {total} 张图片\n结果保存至 {self._batch_output_dir}")

    def _on_batch_error(self, msg):
        self.batch_panel.btn_batch_detect.setEnabled(True)
        self.batch_panel.btn_batch_stop.setVisible(False)
        QMessageBox.warning(self, "提示", msg)

    def _on_batch_stop(self):
        self.detection_service.stop_batch()
        self.batch_panel.btn_batch_detect.setEnabled(True)
        self.batch_panel.btn_batch_stop.setVisible(False)
        self.batch_panel.lbl_progress.setText("批量检测已停止")
        self.statusbar.showMessage("批量检测已停止")

    def _on_batch_preview(self, source_path, result_path):
        src_img = cv2.imread(source_path)
        res_img = cv2.imread(result_path)
        if src_img is not None:
            self.img_original.set_image(src_img)
        if res_img is not None:
            self.img_result.set_image(res_img)

    def _on_open_folder_results(self):
        os.makedirs("results/folder_results", exist_ok=True)
        os.startfile(os.path.abspath("results/folder_results"))

    def _on_open_image_results(self):
        os.makedirs("results/image_results", exist_ok=True)
        os.startfile(os.path.abspath("results/image_results"))

    # ─────────────────── 记录预览导航 ───────────────────
    def _on_prev_record(self):
        pass

    def _on_next_record(self):
        pass

    # ─────────────────── 统计 ───────────────────
    def _on_refresh_stats(self):
        try:
            self.statistics_panel.refresh_charts()
            self.statusbar.showMessage("统计数据已刷新")
        except Exception as e:
            self.statusbar.showMessage(f"刷新统计出错: {e}")

    def _on_clear_stats(self):
        reply = QMessageBox.question(
            self, "确认清空", "确定要清空所有统计数据吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.statistics_service.clear()
            self.statistics_panel.clear_charts()
            self.statistics_panel.summary_label.setText("暂无统计数据")
            self.statusbar.showMessage("统计数据已清空")

    # ─────────────────── 图像处理页 ───────────────────
    def _on_refresh_reg_results(self):
        if self.img_proc_service and self.img_proc_service.img_plus is not None:
            self.img_proc_service.image_display(self.img_proc_service.img_plus, self.correct_plus)
            self.img_proc_service.image_display(self.img_proc_service.img_minus, self.correct_minus)
        else:
            self.statusbar.showMessage("无配准结果，请先在设备控制页执行图像配准")

    def _on_refresh_phase_results(self):
        if self.img_proc_service:
            self.statusbar.showMessage("请先在设备控制页执行相位恢复")

    # ─────────────────── 显示辅助 ───────────────────
    def _display_image(self, frame, label):
        if frame is None or label is None:
            return
        try:
            label.set_image(frame)
        except Exception:
            pass

    def closeEvent(self, event):
        self.video_player.release()
        reply = QMessageBox.question(
            self, "消息", "你确定要退出吗?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            event.accept()
        else:
            event.ignore()
