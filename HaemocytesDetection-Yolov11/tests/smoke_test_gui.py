"""GUI smoke test"""
import sys, os
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)
from PyQt6.QtWidgets import QApplication
app = QApplication(sys.argv)
app.setStyle("Fusion")

# Load QSS
qss_path = os.path.join(PROJECT_ROOT, "frontend", "styles", "app_style.qss")
if os.path.exists(qss_path):
    with open(qss_path, "r", encoding="utf-8") as f:
        qss = f.read()
    app.setStyleSheet(qss)
    print("[PASS] QSS loaded")

from frontend.main_window import MainWindow
window = MainWindow()

# Checks
print(f"Window title: {window.windowTitle()}")
print(f"Min size: {window.minimumWidth()} x {window.minimumHeight()}")
print(f"Right tabs count: {window.right_tabs.count()}")
for i in range(window.right_tabs.count()):
    print(f"  Tab[{i}]: {window.right_tabs.tabText(i)}")

checks = [
    ("img_original", window.img_original is not None),
    ("img_result", window.img_result is not None),
    ("video_player", window.video_player is not None),
    ("correct_plus", window.correct_plus is not None),
    ("label_focus", window.label_focus is not None),
    ("device_panel", window.device_panel is not None),
    ("detection_panel", window.detection_panel is not None),
    ("batch_panel", window.batch_panel is not None),
    ("statistics_panel", window.statistics_panel is not None),
    ("export_panel", window.export_panel is not None),
    ("statusbar", window.statusbar is not None),
    ("detector", window.detector is not None),
]

# Check video player controls
vp = window.video_player
if vp:
    checks.append(("vp_play", vp.btn_play is not None))
    checks.append(("vp_pause", vp.btn_pause is not None))
    checks.append(("vp_stop", vp.btn_stop is not None))
    checks.append(("vp_prev_frame", vp.btn_prev_frame is not None))
    checks.append(("vp_next_frame", vp.btn_next_frame is not None))
    checks.append(("vp_slider", vp.slider is not None))

# Check right tabs min width
checks.append(("right_tabs_minwidth_ge_390", window.right_tabs.minimumWidth() >= 390))

# Check device panel cards
dp = window.device_panel
if dp:
    checks.append(("dev_cam_card", hasattr(dp, 'cam_card')))
    checks.append(("dev_motor_card", hasattr(dp, 'motor_card')))
    checks.append(("dev_img_proc_card", hasattr(dp, 'img_proc_card')))

passed = sum(1 for _, ok in checks if ok)
failed = sum(1 for _, ok in checks if not ok)
for name, ok in checks:
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
print(f"\nResults: {passed} passed, {failed} failed")
print("ALL GUI CHECKS PASSED" if failed == 0 else "SOME CHECKS FAILED")
app.quit()
