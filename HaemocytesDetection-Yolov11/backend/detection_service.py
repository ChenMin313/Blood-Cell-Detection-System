"""
检测调度服务 - 图片检测 / 视频帧检测 / 文件夹批量检测
"""
import os
import cv2
import time
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal


class DetectWorker(QThread):
    frame_ready = pyqtSignal(object, object, float, list)

    def __init__(self, detector, image=None):
        super().__init__()
        self.detector = detector
        self.image = image

    def set_image(self, image):
        self.image = image

    def run(self):
        if self.image is not None:
            result_img, detections, elapsed = self.detector.detect_image(self.image)
            self.frame_ready.emit(result_img, detections, elapsed, [])


class VideoDetectWorker(QThread):
    frame_ready = pyqtSignal(object, object, int, int)
    finished = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(self, detector, video_path):
        super().__init__()
        self.detector = detector
        self.video_path = video_path
        self.running = False
        self.paused = False
        self.current_frame_idx = 0
        self.total_frames = 0
        self.cap = None

    def run(self):
        self.cap = cv2.VideoCapture(self.video_path)
        if not self.cap.isOpened():
            self.error.emit("无法打开视频文件")
            self.finished.emit()
            return

        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = self.cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            fps = 30

        self.running = True
        while self.running and self.cap.isOpened():
            if self.paused:
                self.msleep(50)
                continue

            ret, frame = self.cap.read()
            if not ret:
                break

            self.current_frame_idx = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))
            result_img, detections, _ = self.detector.detect_image(frame)
            self.detector.stats["video_frame_count"] += 1
            self.frame_ready.emit(frame, result_img, self.current_frame_idx, self.total_frames)
            self.msleep(max(int(1000 / fps), 30))

        if self.cap:
            self.cap.release()
        self.finished.emit()

    def pause(self):
        self.paused = True

    def resume(self):
        self.paused = False

    def stop(self):
        self.running = False

    def seek_frame(self, frame_idx):
        if self.cap and self.cap.isOpened():
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            self.current_frame_idx = frame_idx


class BatchDetectWorker(QThread):
    progress = pyqtSignal(int, int, str)
    result_ready = pyqtSignal(str, object, object, list)
    finished = pyqtSignal(int, list)
    error = pyqtSignal(str)

    def __init__(self, detector, folder_path, output_dir="results/folder_results"):
        super().__init__()
        self.detector = detector
        self.folder_path = folder_path
        self.output_dir = output_dir
        self._running = True

    def stop(self):
        self._running = False

    def run(self):
        exts = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff")
        files = []
        for f in sorted(os.listdir(self.folder_path)):
            if f.lower().endswith(exts):
                files.append(f)

        os.makedirs(self.output_dir, exist_ok=True)
        total = len(files)
        if total == 0:
            self.error.emit("文件夹中没有支持的图片文件")
            self.finished.emit(0, [])
            return

        results_list = []
        for i, fname in enumerate(files):
            if not self._running:
                break

            fpath = os.path.join(self.folder_path, fname)
            img = cv2.imread(fpath)
            if img is None:
                self.progress.emit(i + 1, total, f"跳过损坏文件: {fname}")
                continue

            result_img, detections, elapsed = self.detector.detect_image(img, source_path=fpath, task_type="folder")
            self.detector.stats["batch_image_count"] += 1

            out_name = f"detected_{fname}"
            out_path = os.path.join(self.output_dir, out_name)
            cv2.imwrite(out_path, result_img)

            self.progress.emit(i + 1, total, fname)
            results_list.append({
                "file_name": fname,
                "source_path": fpath,
                "result_path": out_path,
                "detections": detections,
                "elapsed": elapsed,
            })

        self.finished.emit(len(results_list), results_list)


class DetectionService:
    def __init__(self, detector):
        self.detector = detector
        self._detect_worker = None
        self._video_worker = None
        self._batch_worker = None

    def detect_image_async(self, image, callback):
        self._detect_worker = DetectWorker(self.detector, image)
        self._detect_worker.frame_ready.connect(callback)
        self._detect_worker.start()

    def detect_video_async(self, video_path, frame_callback, finish_callback, error_callback=None):
        self._video_worker = VideoDetectWorker(self.detector, video_path)
        self._video_worker.frame_ready.connect(frame_callback)
        self._video_worker.finished.connect(finish_callback)
        if error_callback:
            self._video_worker.error.connect(error_callback)
        self._video_worker.start()
        return self._video_worker

    def pause_video(self):
        if self._video_worker:
            self._video_worker.pause()

    def resume_video(self):
        if self._video_worker:
            self._video_worker.resume()

    def stop_video(self):
        if self._video_worker:
            self._video_worker.stop()

    def seek_video_frame(self, frame_idx):
        if self._video_worker:
            self._video_worker.seek_frame(frame_idx)

    def detect_folder_async(self, folder_path, progress_callback, finish_callback,
                            error_callback=None, output_dir="results/folder_results"):
        self._batch_worker = BatchDetectWorker(self.detector, folder_path, output_dir)
        self._batch_worker.progress.connect(progress_callback)
        self._batch_worker.finished.connect(finish_callback)
        if error_callback:
            self._batch_worker.error.connect(error_callback)
        self._batch_worker.start()
        return self._batch_worker

    def stop_batch(self):
        if self._batch_worker and self._batch_worker.isRunning():
            self._batch_worker.stop()
            self._batch_worker.wait(3000)
