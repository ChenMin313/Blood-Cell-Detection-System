"""
相机控制服务 - 封装 cameraControl.CameraController
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import gxipy as gx
    GXIPY_AVAILABLE = True
except (ImportError, KeyError):
    gx = None
    GXIPY_AVAILABLE = False

from PyQt6.QtWidgets import QMessageBox
from PyQt6.QtCore import QTimer, QThread, pyqtSignal
import cv2
import numpy as np
from datetime import datetime
from PIL import Image


class CameraService:
    """相机控制服务封装，提供图像采集回调接口"""

    def __init__(self):
        self.cam = None
        self.camera_scan_success = False
        self.open_camera_flag = False
        self.image = None
        self.start_flag = 0
        self.timer = QTimer()
        self.fps = 100
        self.image_callback = None
        self._timer_acquire = QTimer()

        self.work0 = _WorkThread()
        self.work0.trigger.connect(self._show_camera)
        self.timer.timeout.connect(self._show_camera1)

    def set_image_callback(self, callback):
        self.image_callback = callback

    def _show_camera1(self):
        self.work0.start()

    def _show_camera(self):
        self._refresh()

    def _show_warning(self, title, message):
        QMessageBox.warning(None, title, message)

    def _refresh(self):
        try:
            if self.start_flag == 1:
                raw_image = self.cam.data_stream[0].get_image()
                if raw_image is None:
                    return
                numpy_image = raw_image.get_numpy_array()
                if numpy_image is None:
                    return
                self.image = numpy_image.copy()
                img = Image.fromarray(numpy_image, 'L')
                frame = np.asarray(img)
                frame1 = cv2.resize(frame, (1280, 512))
                if self.image_callback:
                    self.image_callback(frame1)
        except Exception as e:
            print(f"相机刷新异常: {e}")

    def scan_camera(self):
        if not GXIPY_AVAILABLE:
            self._show_warning("Warning", "相机SDK未安装或环境未配置(GALAXY_GENICAM_ROOT)")
            return False
        try:
            self.device_manager = gx.DeviceManager()
            self.dev_num, self.dev_info_list = self.device_manager.update_device_list()
            if self.dev_num == 0:
                self._show_warning("Warning", "未检测到相机")
                return False
            else:
                self.camera_scan_success = True
                return True
        except Exception as e:
            self._show_warning("Warning", f"相机初始化失败: {e}")
            return False

    def open_camera(self):
        if not self.camera_scan_success:
            self._show_warning("Warning", "请先扫描相机")
            return False
        if not self.open_camera_flag:
            try:
                if self.dev_num != 0:
                    self.cam = self.device_manager.open_device_by_sn(self.dev_info_list[0].get("sn"))
                    self.cam.stream_on()
                    self.open_camera_flag = True
                return True
            except Exception as e:
                self._show_warning("Warning", f"相机打开失败: {e}")
                return False
        return True

    def close_camera(self):
        try:
            if self.start_flag == 1:
                self._show_warning("Warning", "请先停止预览")
                return False
            self.cam.stream_off()
            self.cam.close_device()
            self.open_camera_flag = False
            return True
        except Exception as e:
            print(f"关闭相机异常: {e}")
            return False

    def start_preview(self):
        if not self.open_camera_flag:
            self._show_warning("Warning", "请先打开相机")
            return False
        if not self.timer.isActive():
            self.start_flag = 1
            self.timer.start(int(1000 / self.fps))
            return True
        return False

    def stop_preview(self):
        self.start_flag = 0
        self.timer.stop()
        self.image = None

    def is_previewing(self):
        return self.timer.isActive()

    def set_exposure(self, value):
        try:
            if self.open_camera_flag:
                self.cam.ExposureTime.set(int(value))
        except Exception as e:
            print(f"设置曝光异常: {e}")

    def set_gain(self, value):
        try:
            if self.open_camera_flag:
                self.cam.Gain.set(int(value))
        except Exception as e:
            print(f"设置增益异常: {e}")

    def capture_image(self):
        if not self.open_camera_flag:
            self._show_warning("Warning", "请先打开相机")
            return None
        try:
            raw_image = self.cam.data_stream[0].get_image()
            if raw_image is None:
                return None
            numpy_image = raw_image.get_numpy_array()
            if numpy_image is not None:
                now = datetime.now()
                dir_name = os.path.join("image", now.strftime("%Y%m%d"))
                os.makedirs(dir_name, exist_ok=True)
                image_name = now.strftime("%H-%M-%S") + ".bmp"
                img_pil = Image.fromarray(numpy_image, 'L')
                image_path = os.path.join(dir_name, image_name)
                img_pil.save(image_path)
                return numpy_image.copy()
        except Exception as e:
            print(f"采集图像异常: {e}")
        return None

    def start_timed_acquisition(self, interval_seconds):
        if self.start_flag == 1:
            self._timer_acquire.timeout.connect(self.capture_image)
            self._timer_acquire.start(int(interval_seconds) * 1000)

    def stop_timed_acquisition(self):
        self._timer_acquire.stop()
        try:
            self._timer_acquire.timeout.disconnect()
        except Exception:
            pass


class _WorkThread(QThread):
    trigger = pyqtSignal(str)

    def run(self):
        self.trigger.emit('')
