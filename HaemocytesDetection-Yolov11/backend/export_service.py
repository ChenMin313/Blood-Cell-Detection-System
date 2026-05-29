"""
导出服务 - CSV / JSON / Excel 导出
"""
import os
import csv
import json
import time


def _has_openpyxl():
    try:
        import openpyxl
        return True
    except ImportError:
        return False


class ExportService:
    def __init__(self, detector):
        self.detector = detector
        self.export_dir = os.path.join("results", "exports")

    def set_export_dir(self, path):
        """设置导出目录"""
        if path and os.path.isdir(path):
            self.export_dir = path
            return True, path
        return False, "目录不存在"

    def get_export_data(self):
        records = self.detector.get_records()
        rows = []
        for r in records:
            for d in r.get("detections", []):
                bbox = d.get("bbox", [])
                rows.append({
                    "任务类型": r.get("task_type", ""),
                    "文件名": r.get("file_name", ""),
                    "原始文件路径": r.get("source_path", ""),
                    "结果文件路径": r.get("result_path", ""),
                    "检测时间": r.get("detection_time", ""),
                    "检测耗时(s)": r.get("elapsed_time", 0),
                    "目标数量": r.get("detection_count", 0),
                    "类别名": d.get("class_name", ""),
                    "置信度": d.get("confidence", 0),
                    "bbox_x1": bbox[0] if len(bbox) > 0 else "",
                    "bbox_y1": bbox[1] if len(bbox) > 1 else "",
                    "bbox_x2": bbox[2] if len(bbox) > 2 else "",
                    "bbox_y2": bbox[3] if len(bbox) > 3 else "",
                    "模型路径": r.get("model_path", ""),
                    "占位检测": "是" if r.get("fallback", False) else "否",
                })
        return rows

    def export_csv(self, filename=None):
        rows = self.get_export_data()
        if not rows:
            return False, "暂无检测数据可导出"

        os.makedirs(self.export_dir, exist_ok=True)
        if filename is None:
            filename = f"detection_results_{time.strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = os.path.join(self.export_dir, filename)

        if rows:
            with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)

        return True, filepath

    def export_json(self, filename=None):
        rows = self.get_export_data()
        if not rows:
            return False, "暂无检测数据可导出"

        os.makedirs(self.export_dir, exist_ok=True)
        if filename is None:
            filename = f"detection_results_{time.strftime('%Y%m%d_%H%M%S')}.json"
        filepath = os.path.join(self.export_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=2)

        return True, filepath

    def export_excel(self, filename=None):
        if not _has_openpyxl():
            return False, "当前环境未安装 openpyxl，请先导出 CSV/JSON"

        rows = self.get_export_data()
        if not rows:
            return False, "暂无检测数据可导出"

        os.makedirs(self.export_dir, exist_ok=True)
        if filename is None:
            filename = f"detection_results_{time.strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = os.path.join(self.export_dir, filename)

        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "检测结果"

        if rows:
            headers = list(rows[0].keys())
            ws.append(headers)
            for row in rows:
                ws.append([row.get(h, "") for h in headers])

        wb.save(filepath)
        return True, filepath

    def open_export_dir(self):
        os.makedirs(self.export_dir, exist_ok=True)
        os.startfile(os.path.abspath(self.export_dir))
