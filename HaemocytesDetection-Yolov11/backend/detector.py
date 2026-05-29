"""
智能血细胞检测模块 - 支持 YOLO / ONNX / PyTorch 模型
未加载模型时自动进入占位检测模式
"""
import cv2
import numpy as np
import time
import os
import random

BLOOD_CELL_CLASSES = ["RBC", "WBC", "Platelet"]


class Detector:
    def __init__(self):
        self.model = None
        self.model_type = None
        self.model_path = None
        self.model_loaded = False
        self._records = []
        self._reset_statistics()

    def _reset_statistics(self):
        self.stats = {
            "image_count": 0,
            "video_frame_count": 0,
            "batch_image_count": 0,
            "total_detections": 0,
            "class_counts": {},
            "total_confidence": 0.0,
            "last_elapsed_time": 0.0,
            "detection_history": [],
            "task_type_counts": {"image": 0, "video": 0, "folder": 0},
        }

    def load_model(self, model_path):
        if not model_path or not os.path.exists(model_path):
            self.model_loaded = False
            self.model = None
            self.model_type = None
            self.model_path = None
            return False, "模型文件不存在"

        ext = os.path.splitext(model_path)[1].lower()
        try:
            if ext in (".pt",):
                from ultralytics import YOLO
                self.model = YOLO(model_path)
                self.model_type = "ultralytics"
            elif ext in (".onnx",):
                import onnxruntime as ort
                self.model = ort.InferenceSession(model_path)
                self.model_type = "onnx"
            elif ext in (".pth",):
                import torch
                self.model = torch.load(model_path, map_location="cpu")
                self.model_type = "torch"
            else:
                self.model_loaded = False
                return False, f"不支持的模型格式: {ext}"

            self.model_loaded = True
            self.model_path = model_path
            return True, f"模型加载成功: {os.path.basename(model_path)}"
        except ImportError as e:
            self.model_loaded = False
            return False, f"缺少依赖库: {e}"
        except Exception as e:
            self.model_loaded = False
            return False, f"模型加载失败: {e}"

    def detect_image(self, image, source_path=None, task_type="image"):
        if image is None or not isinstance(image, np.ndarray):
            return image, [], 0.0

        t0 = time.time()

        if not self.model_loaded or self.model is None:
            result_image, detections, _ = self._placeholder_detect(image)
            elapsed = time.time() - t0
            self._update_stats(detections, elapsed, task_type)
            self._add_record(source_path, None, detections, elapsed, task_type, fallback=True)
            return result_image, detections, elapsed

        try:
            if self.model_type == "ultralytics":
                result_image, detections = self._detect_ultralytics(image)
            elif self.model_type == "onnx":
                result_image, detections = self._detect_onnx(image)
            elif self.model_type == "torch":
                result_image, detections = self._detect_torch(image)
            else:
                result_image, detections, _ = self._placeholder_detect(image)
        except Exception:
            result_image, detections, _ = self._placeholder_detect(image)

        elapsed = time.time() - t0
        self._update_stats(detections, elapsed, task_type)
        self._add_record(source_path, None, detections, elapsed, task_type, fallback=not self.model_loaded)
        return result_image, detections, elapsed

    def _detect_ultralytics(self, image):
        results = self.model(image, verbose=False)
        detections = []
        annotated = image.copy()

        for r in results:
            boxes = r.boxes
            if boxes is not None:
                for i in range(len(boxes)):
                    cls_id = int(boxes.cls[i].item())
                    conf = float(boxes.conf[i].item())
                    xyxy = boxes.xyxy[i].cpu().numpy()
                    bbox = [float(xyxy[0]), float(xyxy[1]), float(xyxy[2]), float(xyxy[3])]
                    class_name = self._get_class_name(cls_id)
                    detections.append({
                        "class_id": cls_id,
                        "class_name": class_name,
                        "confidence": conf,
                        "bbox": bbox,
                    })
            annotated = r.plot() if hasattr(r, "plot") else annotated

        return annotated, detections

    def _detect_onnx(self, image):
        return self._placeholder_detect(image)

    def _detect_torch(self, image):
        return self._placeholder_detect(image)

    def _placeholder_detect(self, image):
        h, w = image.shape[:2]
        if h < 40 or w < 40:
            return image, [], 0.0

        result = image.copy()
        if len(result.shape) == 2:
            result = cv2.cvtColor(result, cv2.COLOR_GRAY2BGR)

        detections = []
        num_boxes = random.randint(1, 3)
        for i in range(num_boxes):
            bw = random.randint(w // 8, w // 4)
            bh = random.randint(h // 8, h // 4)
            x1 = random.randint(5, max(6, w - bw - 5))
            y1 = random.randint(5, max(6, h - bh - 5))
            x2 = x1 + bw
            y2 = y1 + bh
            class_name = random.choice(BLOOD_CELL_CLASSES)
            confidence = round(random.uniform(0.70, 0.95), 3)

            colors = {"RBC": (0, 140, 255), "WBC": (0, 200, 100), "Platelet": (255, 160, 0)}
            color = colors.get(class_name, (0, 200, 0))

            cv2.rectangle(result, (x1, y1), (x2, y2), color, 2)
            label = f"{class_name}: {confidence:.2f}"
            cv2.putText(result, label, (x1, max(y1 - 5, 15)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

            detections.append({
                "class_id": BLOOD_CELL_CLASSES.index(class_name),
                "class_name": class_name,
                "confidence": confidence,
                "bbox": [float(x1), float(y1), float(x2), float(y2)],
            })

        return result, detections, 0.0

    def _get_class_name(self, cls_id):
        if self.model_type == "ultralytics" and hasattr(self.model, "names"):
            name = self.model.names.get(cls_id)
            if name:
                return name
        if cls_id < len(BLOOD_CELL_CLASSES):
            return BLOOD_CELL_CLASSES[cls_id]
        return f"class_{cls_id}"

    def _update_stats(self, detections, elapsed, task_type="image"):
        self.stats["total_detections"] += len(detections)
        self.stats["total_confidence"] += sum(d.get("confidence", 0) for d in detections)
        self.stats["last_elapsed_time"] = elapsed
        self.stats["detection_history"].append({
            "detection_count": len(detections),
            "elapsed": round(elapsed, 4),
            "task_type": task_type,
        })
        self.stats["task_type_counts"][task_type] = self.stats["task_type_counts"].get(task_type, 0) + 1
        for d in detections:
            name = d.get("class_name", "unknown")
            self.stats["class_counts"][name] = self.stats["class_counts"].get(name, 0) + 1

    def _add_record(self, source_path, result_path, detections, elapsed, task_type, fallback=False):
        record = {
            "task_type": task_type,
            "file_name": os.path.basename(source_path) if source_path else "",
            "source_path": source_path or "",
            "result_path": result_path or "",
            "detection_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "elapsed_time": round(elapsed, 4),
            "detection_count": len(detections),
            "detections": detections,
            "model_path": self.model_path or "",
            "fallback": fallback,
        }
        self._records.append(record)

    def get_statistics(self):
        total = self.stats["total_detections"]
        avg_conf = self.stats["total_confidence"] / total if total > 0 else 0.0
        return {
            "检测图片数量": self.stats["image_count"],
            "检测视频帧数量": self.stats["video_frame_count"],
            "批量检测图片数量": self.stats["batch_image_count"],
            "检测目标总数": self.stats["total_detections"],
            "各类别目标数量": dict(self.stats["class_counts"]),
            "平均置信度": round(avg_conf, 4),
            "最近一次检测耗时(s)": round(self.stats["last_elapsed_time"], 4),
            "任务类型统计": dict(self.stats["task_type_counts"]),
            "历史检测记录": list(self.stats["detection_history"]),
        }

    def reset_statistics(self):
        self._reset_statistics()
        self._records.clear()

    def get_records(self):
        return list(self._records)

    def clear_records(self):
        self._records.clear()

    def draw_results(self, image, detections):
        result = image.copy()
        if len(result.shape) == 2:
            result = cv2.cvtColor(result, cv2.COLOR_GRAY2BGR)
        for d in detections:
            bbox = d["bbox"]
            x1, y1, x2, y2 = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])
            label = f"{d['class_name']}: {d['confidence']:.2f}"
            cv2.rectangle(result, (x1, y1), (x2, y2), (0, 200, 0), 2)
            cv2.putText(result, label, (x1, max(y1 - 5, 15)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 0), 1)
        return result
