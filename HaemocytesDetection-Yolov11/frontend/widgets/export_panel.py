"""
数据导出页 - CSV / JSON / Excel 导出（支持自定义导出目录）
"""
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QPushButton, QFileDialog, QMessageBox
)


class ExportPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._export_service = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        # ── 导出格式 ──
        grp_export = QGroupBox("导出检测数据")
        grp_export.setObjectName("ControlCard")
        gel = QVBoxLayout(grp_export)
        gel.setSpacing(10)

        info = QLabel(
            "支持导出格式：CSV / JSON / Excel (xlsx)\n"
            "导出内容包括任务类型、文件名、路径、检测时间、\n"
            "耗时、目标数量、类别、置信度、bbox坐标等。\n"
            "占位检测数据将标记 fallback 字段。"
        )
        info.setWordWrap(True)
        info.setStyleSheet("color: #666; font-size: 10pt; padding: 4px;")
        gel.addWidget(info)

        # 导出按钮
        self.btn_export_csv = QPushButton("导出 CSV")
        self.btn_export_csv.setObjectName("PrimaryButton")
        gel.addWidget(self.btn_export_csv)

        self.btn_export_json = QPushButton("导出 JSON")
        self.btn_export_json.setObjectName("PrimaryButton")
        gel.addWidget(self.btn_export_json)

        self.btn_export_excel = QPushButton("导出 Excel")
        self.btn_export_excel.setObjectName("SuccessButton")
        gel.addWidget(self.btn_export_excel)

        layout.addWidget(grp_export)

        # ── 导出目录 ──
        grp_dir = QGroupBox("导出目录")
        grp_dir.setObjectName("ControlCard")
        gdl = QVBoxLayout(grp_dir)
        gdl.setSpacing(8)

        self.btn_choose_dir = QPushButton("选择导出目录")
        self.btn_choose_dir.setObjectName("PrimaryButton")
        gdl.addWidget(self.btn_choose_dir)

        self.lbl_export_dir = QLabel("当前目录: results/exports")
        self.lbl_export_dir.setWordWrap(True)
        self.lbl_export_dir.setStyleSheet("color: #237B4B; font-size: 10pt;")
        gdl.addWidget(self.lbl_export_dir)

        layout.addWidget(grp_dir)

        # ── 操作 ──
        grp_ops = QGroupBox("操作")
        grp_ops.setObjectName("ControlCard")
        gol = QVBoxLayout(grp_ops)
        gol.setSpacing(10)

        self.btn_open_dir = QPushButton("打开导出目录")
        self.btn_open_dir.setObjectName("PrimaryButton")
        gol.addWidget(self.btn_open_dir)

        self.btn_clear_data = QPushButton("清空检测记录")
        self.btn_clear_data.setObjectName("DangerButton")
        gol.addWidget(self.btn_clear_data)

        layout.addWidget(grp_ops)

        # 导出历史
        self.lbl_export_history = QLabel("")
        self.lbl_export_history.setWordWrap(True)
        self.lbl_export_history.setStyleSheet("color: #889; font-size: 10pt; padding: 6px;")
        layout.addWidget(self.lbl_export_history)

        layout.addStretch()

    def set_export_service(self, service):
        self._export_service = service
        if service:
            self.lbl_export_dir.setText(f"当前目录: {service.export_dir}")

    def choose_export_dir(self):
        path = QFileDialog.getExistingDirectory(self, "选择导出目录")
        if path and self._export_service:
            self._export_service.set_export_dir(path)
            self.lbl_export_dir.setText(f"当前目录: {path}")

    def export_csv(self):
        if self._export_service is None:
            return
        try:
            ok, result = self._export_service.export_csv()
            if ok:
                self.lbl_export_history.setText(f"CSV 导出成功: {result}")
                QMessageBox.information(self, "导出成功", f"CSV 已导出到:\n{result}")
            else:
                QMessageBox.warning(self, "提示", result)
        except Exception as e:
            QMessageBox.warning(self, "导出失败", f"CSV 导出出错: {e}")

    def export_json(self):
        if self._export_service is None:
            return
        try:
            ok, result = self._export_service.export_json()
            if ok:
                self.lbl_export_history.setText(f"JSON 导出成功: {result}")
                QMessageBox.information(self, "导出成功", f"JSON 已导出到:\n{result}")
            else:
                QMessageBox.warning(self, "提示", result)
        except Exception as e:
            QMessageBox.warning(self, "导出失败", f"JSON 导出出错: {e}")

    def export_excel(self):
        if self._export_service is None:
            return
        try:
            ok, result = self._export_service.export_excel()
            if ok:
                self.lbl_export_history.setText(f"Excel 导出成功: {result}")
                QMessageBox.information(self, "导出成功", f"Excel 已导出到:\n{result}")
            else:
                QMessageBox.warning(self, "提示", result)
        except Exception as e:
            QMessageBox.warning(self, "导出失败", f"Excel 导出出错: {e}")

    def open_export_dir(self):
        if self._export_service:
            try:
                self._export_service.open_export_dir()
            except Exception as e:
                QMessageBox.warning(self, "错误", f"无法打开目录: {e}")

    def clear_data(self):
        reply = QMessageBox.question(
            self, "确认清空", "确定要清空所有检测记录和统计数据吗？\n此操作不可恢复。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            if self._export_service:
                self._export_service.detector.reset_statistics()
            self.lbl_export_history.setText("检测记录已清空")
            QMessageBox.information(self, "完成", "检测记录和统计数据已清空")
