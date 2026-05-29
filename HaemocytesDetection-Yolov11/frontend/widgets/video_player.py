"""
视频播放控件 - 播放、暂停、继续、停止、上一帧、下一帧、进度条拖拽
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSlider, QGroupBox
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage
import cv2


class VideoPlayer(QWidget):
    position_changed = pyqtSignal(int)
    frame_jump = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.cap = None
        self.timer = QTimer()
        self.timer.timeout.connect(self._on_timer)
        self._fps = 30
        self._total_frames = 0
        self._current_frame = 0
        self._is_playing = False
        self._is_paused = False
        self._frame_slider_dragging = False
        self.frame_callback = None
        self.seek_callback = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        # 播放控制按钮行
        ctrl_layout = QHBoxLayout()
        ctrl_layout.setSpacing(6)

        self.btn_play = QPushButton("播放")
        self.btn_play.setObjectName("SuccessButton")
        self.btn_pause = QPushButton("暂停")
        self.btn_pause.setEnabled(False)
        self.btn_resume = QPushButton("继续")
        self.btn_resume.setEnabled(False)
        self.btn_resume.setObjectName("PrimaryButton")
        self.btn_stop = QPushButton("停止")
        self.btn_stop.setEnabled(False)
        self.btn_stop.setObjectName("DangerButton")
        self.btn_prev_frame = QPushButton("上一帧")
        self.btn_next_frame = QPushButton("下一帧")

        ctrl_layout.addWidget(self.btn_play)
        ctrl_layout.addWidget(self.btn_pause)
        ctrl_layout.addWidget(self.btn_resume)
        ctrl_layout.addWidget(self.btn_stop)
        ctrl_layout.addWidget(self.btn_prev_frame)
        ctrl_layout.addWidget(self.btn_next_frame)
        layout.addLayout(ctrl_layout)

        # 进度条行
        slider_layout = QHBoxLayout()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(0)
        self.slider.setMaximum(100)
        self.slider.sliderPressed.connect(self._on_slider_pressed)
        self.slider.sliderReleased.connect(self._on_slider_released)
        self.slider.sliderMoved.connect(self._on_slider_moved)
        slider_layout.addWidget(self.slider)

        layout.addLayout(slider_layout)

        # 信息行：当前帧 / 当前时间
        info_layout = QHBoxLayout()
        self.lbl_frame_info = QLabel("帧: 0 / 0")
        self.lbl_time_info = QLabel("时间: 00:00 / 00:00")
        self.lbl_frame_info.setObjectName("StatusTag")
        self.lbl_time_info.setObjectName("StatusTag")
        info_layout.addWidget(self.lbl_frame_info)
        info_layout.addStretch()
        info_layout.addWidget(self.lbl_time_info)
        layout.addLayout(info_layout)

        # 视频信息
        self.lbl_video_info = QLabel("未加载视频")
        self.lbl_video_info.setStyleSheet("color: #888; font-size: 10pt; padding: 4px;")
        self.lbl_video_info.setWordWrap(True)
        layout.addWidget(self.lbl_video_info)

        # 信号
        self.btn_play.clicked.connect(self.play)
        self.btn_pause.clicked.connect(self.pause)
        self.btn_resume.clicked.connect(self.resume)
        self.btn_stop.clicked.connect(self.stop)
        self.btn_prev_frame.clicked.connect(self.prev_frame)
        self.btn_next_frame.clicked.connect(self.next_frame)

    def load_video(self, video_path):
        self.stop()
        self.cap = cv2.VideoCapture(video_path)
        if not self.cap.isOpened():
            return False, "无法打开视频文件"

        self._total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self._fps = self.cap.get(cv2.CAP_PROP_FPS)
        if self._fps <= 0:
            self._fps = 30
        width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self._current_frame = 0

        self.slider.setMaximum(max(self._total_frames - 1, 0))
        self.slider.setValue(0)

        self._update_info()

        import os
        info_text = f"文件: {os.path.basename(video_path)} | 分辨率: {width}x{height} | "
        info_text += f"总帧数: {self._total_frames} | 时长: {self._format_time(self._total_frames / self._fps)}"
        self.lbl_video_info.setText(info_text)

        self.btn_play.setEnabled(True)
        self.btn_pause.setEnabled(False)
        self.btn_resume.setEnabled(False)
        self.btn_stop.setEnabled(False)

        # 读取第一帧
        ret, frame = self.cap.read()
        if ret:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            return True, frame
        return True, None

    def play(self):
        if self.cap is None or not self.cap.isOpened():
            return
        self._is_playing = True
        self._is_paused = False
        self.btn_play.setEnabled(False)
        self.btn_pause.setEnabled(True)
        self.btn_resume.setEnabled(False)
        self.btn_stop.setEnabled(True)
        interval = int(1000 / self._fps) if self._fps > 0 else 33
        self.timer.start(max(interval, 30))

    def pause(self):
        self._is_paused = True
        self.timer.stop()
        self.btn_pause.setEnabled(False)
        self.btn_resume.setEnabled(True)

    def resume(self):
        self._is_paused = False
        self.btn_pause.setEnabled(True)
        self.btn_resume.setEnabled(False)
        interval = int(1000 / self._fps) if self._fps > 0 else 33
        self.timer.start(max(interval, 30))

    def stop(self):
        self._is_playing = False
        self._is_paused = False
        self.timer.stop()
        self.btn_play.setEnabled(True)
        self.btn_pause.setEnabled(False)
        self.btn_resume.setEnabled(False)
        self.btn_stop.setEnabled(False)
        if self.cap:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self._current_frame = 0
        self.slider.setValue(0)
        self._update_info()

    def prev_frame(self):
        if self.cap is None or not self.cap.isOpened():
            return
        target = max(0, self._current_frame - 1)
        self._seek(target)

    def next_frame(self):
        if self.cap is None or not self.cap.isOpened():
            return
        target = min(self._total_frames - 1, self._current_frame + 1)
        self._seek(target)

    def _seek(self, frame_idx):
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = self.cap.read()
        if ret:
            self._current_frame = frame_idx
            self.slider.setValue(frame_idx)
            self._update_info()
            if self.seek_callback:
                self.seek_callback(frame)

    def _on_timer(self):
        if self.cap is None or not self.cap.isOpened():
            self.timer.stop()
            return
        ret, frame = self.cap.read()
        if not ret:
            self.stop()
            return
        self._current_frame = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))
        self.slider.setValue(self._current_frame)
        self._update_info()
        if self.frame_callback:
            self.frame_callback(frame)

    def _on_slider_pressed(self):
        self._frame_slider_dragging = True
        self.timer.stop()

    def _on_slider_released(self):
        self._frame_slider_dragging = False
        target = self.slider.value()
        self._seek(target)
        if self._is_playing and not self._is_paused:
            interval = int(1000 / self._fps) if self._fps > 0 else 33
            self.timer.start(max(interval, 30))

    def _on_slider_moved(self, pos):
        if self._frame_slider_dragging:
            self._current_frame = pos
            self._update_info()

    def _update_info(self):
        self.lbl_frame_info.setText(f"帧: {self._current_frame} / {self._total_frames}")
        cur_time = self._current_frame / self._fps if self._fps > 0 else 0
        total_time = self._total_frames / self._fps if self._fps > 0 else 0
        self.lbl_time_info.setText(f"时间: {self._format_time(cur_time)} / {self._format_time(total_time)}")

    def _format_time(self, seconds):
        m, s = divmod(int(seconds), 60)
        return f"{m:02d}:{s:02d}"

    def is_playing(self):
        return self._is_playing and not self._is_paused

    def release(self):
        self.stop()
        if self.cap:
            self.cap.release()
            self.cap = None
