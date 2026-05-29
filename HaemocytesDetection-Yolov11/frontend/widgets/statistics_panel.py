"""Statistics page with readable embedded matplotlib charts."""
import math

import matplotlib

matplotlib.use("QtAgg")
matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial Unicode MS"]
matplotlib.rcParams["axes.unicode_minus"] = False

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=3.2, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi, facecolor="#FFFFFF")
        super().__init__(self.fig)
        self.setParent(parent)
        self.setMinimumHeight(260)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)


class StatisticsPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._statistics_service = None
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        btn_row = QHBoxLayout()
        self.btn_refresh = QPushButton("刷新统计")
        self.btn_refresh.setObjectName("PrimaryButton")
        self.btn_clear = QPushButton("清空统计")
        self.btn_clear.setObjectName("DangerButton")
        btn_row.addWidget(self.btn_refresh)
        btn_row.addWidget(self.btn_clear)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.summary_label = QLabel("暂无统计数据")
        self.summary_label.setWordWrap(True)
        self.summary_label.setStyleSheet(
            "padding: 10px; background-color: #F5F9FD; border: 1px solid #C9DDF5; "
            "border-radius: 8px; color: #334E68; font-size: 10.5pt;"
        )
        layout.addWidget(self.summary_label)

        self.bar_canvas = self._add_chart_card(layout, "类别数量分布", height=3.0)
        self.pie_canvas = self._add_chart_card(layout, "任务类型占比", height=3.2)
        self.line_canvas = self._add_chart_card(layout, "检测耗时趋势", height=3.0)
        self.conf_canvas = self._add_chart_card(layout, "置信度分布", height=2.8)

        layout.addStretch()
        self.scroll_area.setWidget(content)
        main_layout.addWidget(self.scroll_area)

    def _add_chart_card(self, layout, title, height):
        card = QGroupBox(title)
        card.setObjectName("ChartCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(10, 18, 10, 10)
        canvas = MplCanvas(self, width=4.8, height=height)
        card_layout.addWidget(canvas)
        layout.addWidget(card)
        return canvas

    def set_statistics_service(self, service):
        self._statistics_service = service

    def refresh_charts(self):
        if self._statistics_service is None:
            self.clear_charts()
            return

        if self._statistics_service.is_empty():
            self.summary_label.setText("暂无统计数据\n\n请先进行图片检测、视频检测或批量检测后再查看统计。")
            self.clear_charts()
            return

        stats = self._statistics_service.get_summary()
        lines = [
            f"检测图片数量: {stats.get('检测图片数量', 0)}",
            f"检测视频帧数量: {stats.get('检测视频帧数量', 0)}",
            f"批量检测图片数量: {stats.get('批量检测图片数量', 0)}",
            f"检测目标总数: {stats.get('检测目标总数', 0)}",
            f"平均置信度: {stats.get('平均置信度', 0)}",
            f"最近一次检测耗时(s): {stats.get('最近一次检测耗时(s)', 0)}",
        ]
        class_counts = stats.get("各类别目标数量", {})
        if class_counts:
            lines.append("各类别目标数量:")
            for name, count in class_counts.items():
                lines.append(f"  - {name}: {count}")
        self.summary_label.setText("\n".join(lines))

        self._draw_bar()
        self._draw_pie()
        self._draw_line()
        self._draw_confidence()

    def _prepare_axis(self, canvas):
        canvas.fig.clear()
        ax = canvas.fig.add_subplot(111)
        ax.set_facecolor("#FAFCFF")
        return ax

    def _draw_no_data(self, canvas, title):
        ax = self._prepare_axis(canvas)
        ax.text(
            0.5,
            0.5,
            "暂无统计数据",
            transform=ax.transAxes,
            ha="center",
            va="center",
            color="#8A98A8",
            fontsize=11,
        )
        ax.set_title(title, fontsize=12, color="#1F4E79", fontweight="bold", pad=14)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)
        canvas.fig.tight_layout(pad=1.2)
        canvas.draw_idle()

    def _draw_bar(self):
        names, values, title = self._statistics_service.get_chart_data_bar()
        if not names:
            self._draw_no_data(self.bar_canvas, title)
            return

        ax = self._prepare_axis(self.bar_canvas)
        colors = ["#2D8CFF", "#23B26D", "#FF9F43", "#7C5CBF", "#EE5253", "#54A0FF"]
        ax.bar(names, values, color=[colors[i % len(colors)] for i in range(len(names))], edgecolor="white")
        ax.set_title(title, fontsize=12, color="#1F4E79", fontweight="bold", pad=14)
        ax.set_ylabel("数量", color="#334E68", fontsize=9)
        ax.tick_params(colors="#334E68", labelsize=8)
        rotation = 25 if any(len(str(name)) > 6 for name in names) or len(names) > 4 else 0
        for label in ax.get_xticklabels():
            label.set_rotation(rotation)
            label.set_ha("right" if rotation else "center")
        ax.grid(axis="y", color="#E8EEF7", linewidth=0.8)
        ax.set_axisbelow(True)
        self.bar_canvas.fig.subplots_adjust(left=0.14, right=0.96, top=0.86, bottom=0.24 if rotation else 0.16)
        self.bar_canvas.draw_idle()

    def _draw_pie(self):
        labels, values, title = self._statistics_service.get_chart_data_pie()
        if not labels or sum(values) <= 0:
            self._draw_no_data(self.pie_canvas, title)
            return

        ax = self._prepare_axis(self.pie_canvas)
        colors = ["#2D8CFF", "#23B26D", "#FF9F43", "#7C5CBF", "#EE5253", "#54A0FF"]
        wedges, _, autotexts = ax.pie(
            values,
            labels=None,
            autopct="%1.1f%%",
            startangle=90,
            pctdistance=0.74,
            colors=[colors[i % len(colors)] for i in range(len(labels))],
            wedgeprops={"width": 0.38, "edgecolor": "white", "linewidth": 1.2},
            textprops={"fontsize": 8, "color": "white", "fontweight": "bold"},
        )
        for text in autotexts:
            text.set_bbox({"boxstyle": "round,pad=0.2", "facecolor": "#1F4E79", "edgecolor": "none", "alpha": 0.72})
        ax.set_title(title, fontsize=12, color="#1F4E79", fontweight="bold", pad=16)
        ax.set_aspect("equal")

        legend_cols = min(3, max(1, math.ceil(len(labels) / 2)))
        ax.legend(
            wedges,
            labels,
            title="任务类型",
            loc="lower center",
            bbox_to_anchor=(0.5, -0.22),
            ncol=legend_cols,
            fontsize=8.5,
            title_fontsize=9.5,
            frameon=False,
            handlelength=1.2,
            columnspacing=0.9,
        )
        self.pie_canvas.fig.subplots_adjust(left=0.08, right=0.92, top=0.84, bottom=0.28)
        self.pie_canvas.draw_idle()

    def _draw_line(self):
        x, y, title = self._statistics_service.get_chart_data_line()
        if not x:
            self._draw_no_data(self.line_canvas, title)
            return

        ax = self._prepare_axis(self.line_canvas)
        if len(x) > 1:
            ax.plot(x, y, color="#2D8CFF", marker="o", markersize=4, linewidth=1.6)
            ax.fill_between(x, y, alpha=0.10, color="#2D8CFF")
        else:
            ax.scatter(x, y, color="#2D8CFF", s=28)
        ax.set_title(title, fontsize=12, color="#1F4E79", fontweight="bold", pad=14)
        ax.set_xlabel("检测序号", color="#334E68", fontsize=9)
        ax.set_ylabel("耗时(s)", color="#334E68", fontsize=9)
        ax.tick_params(colors="#334E68", labelsize=8)
        if len(x) > 8:
            step = max(1, len(x) // 6)
            ax.set_xticks(x[::step])
        ax.grid(axis="y", color="#E8EEF7", linewidth=0.8)
        ax.set_axisbelow(True)
        self.line_canvas.fig.subplots_adjust(left=0.14, right=0.96, top=0.86, bottom=0.18)
        self.line_canvas.draw_idle()

    def _draw_confidence(self):
        values, _, title = self._statistics_service.get_chart_data_confidence()
        if not values:
            self._draw_no_data(self.conf_canvas, title)
            return

        ax = self._prepare_axis(self.conf_canvas)
        ax.hist(values, bins=10, color="#2D8CFF", edgecolor="white", alpha=0.85)
        ax.set_title(title, fontsize=12, color="#1F4E79", fontweight="bold", pad=14)
        ax.set_xlabel("置信度", color="#334E68", fontsize=9)
        ax.set_ylabel("频次", color="#334E68", fontsize=9)
        ax.tick_params(colors="#334E68", labelsize=8)
        ax.grid(axis="y", color="#E8EEF7", linewidth=0.8)
        ax.set_axisbelow(True)
        self.conf_canvas.fig.subplots_adjust(left=0.14, right=0.96, top=0.84, bottom=0.20)
        self.conf_canvas.draw_idle()

    def clear_charts(self):
        for canvas, title in [
            (self.bar_canvas, "类别数量分布"),
            (self.pie_canvas, "任务类型占比"),
            (self.line_canvas, "检测耗时趋势"),
            (self.conf_canvas, "置信度分布"),
        ]:
            self._draw_no_data(canvas, title)
