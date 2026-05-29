"""
统计服务 - 统计数据累积 / 图表数据整理
"""
import numpy as np


class StatisticsService:
    def __init__(self, detector):
        self.detector = detector

    def get_summary(self):
        return self.detector.get_statistics()

    def get_chart_data_bar(self):
        stats = self.detector.get_statistics()
        class_counts = stats.get("各类别目标数量", {})
        if not class_counts:
            return [], [], "类别数量分布"
        names = list(class_counts.keys())
        values = [class_counts[n] for n in names]
        return names, values, "各类别目标数量分布"

    def get_chart_data_pie(self):
        stats = self.detector.get_statistics()
        task_counts = stats.get("任务类型统计", {})
        if not task_counts:
            return [], [], "任务类型占比"
        labels = list(task_counts.keys())
        label_map = {"image": "图片检测", "video": "视频检测", "folder": "批量检测"}
        display_labels = [label_map.get(l, l) for l in labels]
        values = [task_counts[l] for l in labels]
        return display_labels, values, "任务类型占比"

    def get_chart_data_line(self):
        stats = self.detector.get_statistics()
        history = stats.get("历史检测记录", [])
        if not history:
            return [], [], "检测耗时趋势"
        x = list(range(1, len(history) + 1))
        y = [h["elapsed"] for h in history]
        return x, y, "最近检测耗时趋势 (s)"

    def get_chart_data_confidence(self):
        records = self.detector.get_records()
        confidences = []
        for r in records:
            for d in r.get("detections", []):
                confidences.append(d.get("confidence", 0))
        if not confidences:
            return [], [], "置信度分布"
        return confidences, None, "置信度分布"

    def is_empty(self):
        stats = self.detector.get_statistics()
        return (stats["检测目标总数"] == 0 and
                stats["检测图片数量"] == 0 and
                stats["检测视频帧数量"] == 0 and
                stats["批量检测图片数量"] == 0)

    def clear(self):
        self.detector.reset_statistics()
