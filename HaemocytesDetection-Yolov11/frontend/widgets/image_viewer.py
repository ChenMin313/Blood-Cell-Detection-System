"""
图像显示控件 - 等比例缩放、拖拽支持、占位文字
"""
from PyQt6.QtWidgets import QLabel, QFrame
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QImage, QDragEnterEvent, QDropEvent
import cv2


class ImageViewer(QLabel):
    def __init__(self, placeholder_text="", parent=None):
        super().__init__(parent)
        self._placeholder = placeholder_text
        self._pixmap = None
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(240, 180)
        self.setAcceptDrops(False)
        self._update_placeholder()

    def _update_placeholder(self):
        if self._pixmap is None:
            self.setText(self._placeholder)
            self.setStyleSheet("""
                color: #8899AA;
                font-size: 13pt;
                background-color: #EAF2FA;
                border: 1px dashed #B8D6F5;
                border-radius: 8px;
            """)
        else:
            self.setText("")
            self.setStyleSheet("""
                background-color: #F0F5FA;
                border: 1px solid #C9DDF5;
                border-radius: 8px;
            """)

    def set_image(self, pixmap_or_cv):
        if pixmap_or_cv is None:
            self.clear_image()
            return
        if isinstance(pixmap_or_cv, QPixmap):
            pixmap = pixmap_or_cv
        elif isinstance(pixmap_or_cv, QImage):
            pixmap = QPixmap.fromImage(pixmap_or_cv)
        elif isinstance(pixmap_or_cv, (bytes,)):
            pixmap = QPixmap()
            pixmap.loadFromData(pixmap_or_cv)
        else:
            pixmap = self._cv_to_qpixmap(pixmap_or_cv)

        if pixmap is None or pixmap.isNull():
            self.clear_image()
            return

        self._pixmap = pixmap
        self._update_placeholder()
        self._display()

    def _cv_to_qpixmap(self, frame):
        if frame is None:
            return None
        try:
            h, w = frame.shape[:2]
            if len(frame.shape) == 2:
                qimg = QImage(frame.data, w, h, w, QImage.Format.Format_Grayscale8)
            else:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                qimg = QImage(rgb.data, w, h, w * 3, QImage.Format.Format_RGB888)
            return QPixmap.fromImage(qimg)
        except Exception:
            return None

    def _display(self):
        if self._pixmap is None:
            return
        lw = self.width()
        lh = self.height()
        if lw < 10 or lh < 10:
            return
        scaled = self._pixmap.scaled(
            lw - 8, lh - 8,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.setPixmap(scaled)

    def clear_image(self):
        self._pixmap = None
        self.setPixmap(QPixmap())
        self._update_placeholder()

    def has_image(self):
        return self._pixmap is not None

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._display()
