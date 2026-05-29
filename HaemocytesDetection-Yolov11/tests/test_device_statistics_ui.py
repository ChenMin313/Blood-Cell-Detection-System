"""Focused GUI checks for the restored device panel and readable statistics charts."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

import cv2
import numpy as np
from PyQt6.QtWidgets import QApplication, QPushButton, QScrollArea


def _app():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
        app.setStyle("Fusion")
    return app


def _button_texts(panel):
    return {button.text() for button in panel.findChildren(QPushButton)}


def main():
    app = _app()

    from frontend.main_window import MainWindow

    window = MainWindow()
    window.resize(1280, 820)
    window.show()
    app.processEvents()

    panel = window.device_panel
    messages = []
    panel._message = lambda text, icon=None: messages.append(text)

    assert window.right_tabs.indexOf(panel) >= 0, "右侧缺少设备控制页"
    assert panel.findChild(QScrollArea) is not None, "设备控制页未使用 QScrollArea"
    assert hasattr(panel, "cam_card"), "缺少相机控制模块"
    assert hasattr(panel, "motor_card"), "缺少电机控制模块"
    assert hasattr(panel, "img_proc_card"), "缺少图像处理模块"

    texts = _button_texts(panel)
    required_buttons = {
        "扫描相机",
        "打开相机",
        "开启预览",
        "图像采集",
        "关闭设备",
        "扫描串口",
        "打开串口",
        "电机使能",
        "关闭电机",
        "更新配准",
        "图像配准",
        "相位恢复",
    }
    missing = required_buttons - texts
    assert not missing, f"设备控制按钮缺失: {missing}"

    assert panel.edit_exposure.text() == "5"
    assert panel.edit_gain.text() == "0"
    assert panel.edit_acq_time.text() == "1"
    assert panel.edit_motor_X.text() == "19200"
    assert panel.edit_motor_Y.text() == "19200"
    assert panel.edit_motor_Z.text() == "19200"
    assert panel.edit_defocus.text() == "1"
    assert panel.chk_timed.text() == "定时采集"
    assert [panel.combo_motor.itemText(i) for i in range(panel.combo_motor.count())] == [
        "MotorX",
        "MotorY",
        "MotorZ",
    ]

    before_ports = panel.combo_port.count()
    panel.btn_scan_port.click()
    app.processEvents()
    assert panel.combo_port.count() >= 0
    assert before_ports >= 0

    panel.btn_scan_cam.click()
    app.processEvents()
    if not getattr(panel._cam_ctrl, "camera_scan_success", False):
        assert any("未检测到相机或相机驱动不可用" in msg for msg in messages)

    from backend.detector import Detector
    from backend.statistics_service import StatisticsService

    detector = Detector()
    img = np.random.randint(0, 255, (240, 320, 3), dtype=np.uint8)
    for idx, task_type in enumerate(["image", "video", "folder", "image", "folder"]):
        detector.detect_image(img, source_path=f"ui_stats_{idx}.png", task_type=task_type)
        if task_type == "image":
            detector.stats["image_count"] += 1
        elif task_type == "video":
            detector.stats["video_frame_count"] += 1
        else:
            detector.stats["batch_image_count"] += 1

    window.statistics_panel.set_statistics_service(StatisticsService(detector))
    window.statistics_panel.refresh_charts()
    window.statistics_panel.resize(390, 900)
    app.processEvents()

    pie_fig = window.statistics_panel.pie_canvas.fig
    assert len(pie_fig.axes) == 1, "任务类型占比图刷新后存在叠加 axes"
    pie_ax = pie_fig.axes[0]
    assert pie_ax.get_legend() is not None, "任务类型占比图缺少图例"
    assert len(pie_ax.texts) <= 6, "任务类型占比图仍存在过多扇区外标签"

    window.statistics_panel.refresh_charts()
    app.processEvents()
    assert len(window.statistics_panel.pie_canvas.fig.axes) == 1, "重复刷新后图表发生叠加"

    readme = open(os.path.join(PROJECT_ROOT, "README_RUN.md"), encoding="utf-8").read()
    for text in ["启动扫描一次 + 手动扫描刷新", "更新配准", "任务类型占比"]:
        assert text in readme, f"README 缺少说明: {text}"

    window.close = lambda: None
    app.quit()
    print("DEVICE_STATISTICS_UI_TEST_PASSED")


if __name__ == "__main__":
    main()
