# 导入所需的模块和库
try:
    import gxipy as gx
    GXIPY_AVAILABLE = True
except ImportError:
    gx = None
    GXIPY_AVAILABLE = False
except KeyError:
    gx = None
    GXIPY_AVAILABLE = False

from PyQt6.QtWidgets import *
from PyQt6.QtCore import QTimer, QThread, pyqtSignal, Qt
from PyQt6.QtGui import QPixmap, QImage
import cv2
import datetime
import numpy as np
import os
from datetime import datetime
from PIL import Image


class WorkThread(QThread):
    trigger = pyqtSignal(str)

    def __init__(self):
        super(WorkThread, self).__init__()

    def run(self):
        self.trigger.emit('')


class CameraController:
    def __init__(self, parent):
        self.parent = parent
        self.cam = None
        self.camera_scan_success = False
        self.open_camera_flag = False
        self.image = None
        self.start_flag = 0
        self.timer = QTimer()
        self.fps = 100

        self.work0 = WorkThread()
        self.work0.trigger.connect(self.show_camera)
        self.timer.timeout.connect(self.show_camera1)

        # 相机控制模块的节点
        parent_item = self.parent.treeWidget.topLevelItem(0)

        child_item_scan = parent_item.child(0)
        self.btn_cameraScan = QPushButton("扫描相机")
        self.parent.treeWidget.setItemWidget(child_item_scan, 1, self.btn_cameraScan)

        child_item_On_Off = parent_item.child(1)
        self.btn_cameraOn_Off = QPushButton("打开相机")
        self.parent.treeWidget.setItemWidget(child_item_On_Off, 1, self.btn_cameraOn_Off)

        child_item_Preview = parent_item.child(2)
        self.btn_Preview = QPushButton("开启预览")
        self.parent.treeWidget.setItemWidget(child_item_Preview, 1, self.btn_Preview)

        child_item_imgGet = parent_item.child(3)
        self.btn_imgGet = QPushButton("图像采集")
        self.parent.treeWidget.setItemWidget(child_item_imgGet, 1, self.btn_imgGet)

        child_item_expTime = parent_item.child(4)
        self.lineEdit_expTime = QLineEdit()
        self.lineEdit_expTime.setText("5")
        self.parent.treeWidget.setItemWidget(child_item_expTime, 1, self.lineEdit_expTime)

        child_item_cmosGain = parent_item.child(5)
        self.lineEdit_cmosGain = QLineEdit()
        self.lineEdit_cmosGain.setText("0")
        self.parent.treeWidget.setItemWidget(child_item_cmosGain, 1, self.lineEdit_cmosGain)

        child_item_timeAcquire = parent_item.child(6)
        self.lineEdit_timeAcquisition = QLineEdit()
        self.lineEdit_timeAcquisition.setText("1")
        self.parent.treeWidget.setItemWidget(child_item_timeAcquire, 1, self.lineEdit_timeAcquisition)

        child_item_timeAcquisition = parent_item.child(7)
        self.checkBox_timeAcquisition = QCheckBox()
        self.parent.treeWidget.setItemWidget(child_item_timeAcquisition, 1, self.checkBox_timeAcquisition)

        self.btn_cameraScan.clicked.connect(self.btn_camScan)
        self.btn_cameraOn_Off.clicked.connect(self.btn_camOnorOff)
        self.btn_Preview.clicked.connect(self.btn_camPreview)
        self.btn_imgGet.clicked.connect(self.btn_saveImage)
        self.lineEdit_expTime.returnPressed.connect(self.btn_setExposure)
        self.lineEdit_cmosGain.returnPressed.connect(self.btn_setGain)
        self.timer_acquire = QTimer()
        self.checkBox_timeAcquisition.stateChanged.connect(self.toggleTimeAcquisition)
        self.timer_acquire.timeout.connect(self.btn_saveImage)

    def show_camera1(self):
        self.work0.start()

    def show_camera(self):
        self.refresh()

    def show_warning(self, title, message):
        QMessageBox.warning(self.parent, title, message)

    def refresh(self):
        try:
            if self.start_flag == 1:
                raw_image = self.cam.data_stream[0].get_image()
                if raw_image is None:
                    print("获取图像失败.")
                    return
                numpy_image = raw_image.get_numpy_array()
                if numpy_image is None:
                    return
                self.image = numpy_image.copy()
                img = Image.fromarray(numpy_image, 'L')
                frame = np.asarray(img)
                frame1 = cv2.resize(frame, (1280, 512))
                frame1 = frame1.copy()
                img = QImage(frame1.data.tobytes(), frame1.shape[1], frame1.shape[0],
                             frame1.shape[1] * 1, QImage.Format.Format_Grayscale8)
                self.parent.livePreview.setPixmap(QPixmap.fromImage(img))
        except Exception as e:
            print(e)

    def btn_camScan(self):
        if not GXIPY_AVAILABLE:
            self.show_warning("Warning", "相机SDK未安装或环境未配置(GALAXY_GENICAM_ROOT)")
            return
        try:
            self.device_manager = gx.DeviceManager()
            self.dev_num, self.dev_info_list = self.device_manager.update_device_list()
            if self.dev_num == 0:
                self.show_warning("Warning", "未检测到相机")
            else:
                self.camera_scan_success = True
                print("相机扫描成功")
        except Exception as e:
            print("出错了" + str(e))
            self.show_warning("Warning", "相机初始化失败")

    def btn_camOnorOff(self):
        print("点击相机开关按钮")
        if self.camera_scan_success:
            if not self.open_camera_flag:
                try:
                    if self.dev_num != 0:
                        self.cam = self.device_manager.open_device_by_sn(self.dev_info_list[0].get("sn"))
                        print("相机打开成功")
                        self.cam.stream_on()
                        self.camera_init_success_flag = 1
                        self.open_camera_flag = True
                    self.btn_cameraOn_Off.setText("关闭相机")
                except Exception as e:
                    self.show_warning("Warning", "相机打开失败")
            else:
                try:
                    if self.start_flag == 1:
                        self.show_warning("Warning", "请停止预览")
                    else:
                        self.btn_cameraOn_Off.setText("打开相机")
                        self.cam.stream_off()
                        self.cam.close_device()
                        self.open_camera_flag = False
                except Exception as e:
                    print(e)
        else:
            self.show_warning("Warning", "请先扫描相机")

    def btn_camPreview(self):
        print("点击预览按钮")
        if self.open_camera_flag:
            if not self.timer.isActive():
                self.btn_Preview.setText("停止预览")
                self.start_flag = 1
                self.timer.start(int(1000 / self.fps))
                print("正在预览")
            else:
                self.btn_Preview.setText("开启预览")
                self.start_flag = 0
                self.timer.stop()
                self.parent.livePreview.clear()
        else:
            self.show_warning("Warning", "请先打开相机")

    def btn_setExposure(self):
        print("点击设置曝光按钮")
        try:
            if self.open_camera_flag:
                self.cam.ExposureTime.set(int(self.lineEdit_expTime.text()))
            else:
                self.show_warning("Warning", "请先打开相机")
        except Exception:
            pass

    def btn_setGain(self):
        print("点击设置增益按钮")
        try:
            if self.open_camera_flag:
                self.cam.Gain.set(int(self.lineEdit_cmosGain.text()))
            else:
                self.show_warning("Warning", "请先打开相机")
        except Exception:
            pass

    def btn_saveImage(self):
        print("点击保存图像按钮")
        if self.open_camera_flag:
            try:
                now = datetime.now()
                dir_name = os.path.join("image", now.strftime("%Y%m%d"))
                os.makedirs(dir_name, exist_ok=True)
                image_name = now.strftime("%H-%M-%S") + ".bmp"
                raw_image = self.cam.data_stream[0].get_image()
                if raw_image is None:
                    print("Getting image failed.")
                    return
                numpy_image = raw_image.get_numpy_array()
                if numpy_image is None:
                    return
                img = Image.fromarray(numpy_image, 'L')
                image_path = os.path.join(dir_name, image_name)
                img.save(image_path)
            except Exception as e:
                print(e)
        else:
            self.show_warning("Warning", "请先打开相机")

    def toggleTimeAcquisition(self, state):
        print("勾选发生变化")
        if self.start_flag == 1:
            print("定时采集")
            if state == Qt.CheckState.Checked.value:
                interval = int(self.lineEdit_timeAcquisition.text()) * 1000
                self.timer_acquire.start(interval)
            else:
                self.timer_acquire.stop()
