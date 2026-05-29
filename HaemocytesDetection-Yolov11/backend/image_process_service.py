"""
图像处理服务 - 封装 imageProcess.py 中的配准、相位恢复等算法
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
import numpy as np
from numpy import fliplr
from skimage.registration import phase_cross_correlation
import skimage.transform as ski_transform
from numpy.fft import fft2, fftshift, ifft2, ifftshift
import tifffile as tiff
from PIL import Image
import pickle
import threading

from image import LowFrequencyFilter


class ImageProcessService:
    def __init__(self):
        self.defocus = 1
        self.img_minus = None
        self.img_plus = None
        self.transform_mat = None
        self.camera_service = None
        self.clarity_callback = None

        self.left_black_border_width = 100
        self.top_black_border_width = 20
        self.right_black_border_width = 30
        self.bottom_black_border_width = 60

    def set_camera_service(self, camera_service):
        self.camera_service = camera_service

    def set_clarity_callback(self, callback):
        self.clarity_callback = callback

    def Laplacian_variance(self, img):
        img = img.astype(float)
        kernel = np.array([[0, -1, 0], [-1, 4, -1], [0, -1, 0]], dtype=np.float32)
        mu = np.mean(img)
        Y = cv2.filter2D(img, -1, kernel)
        Y = Y ** 2
        C = np.var(img)
        Q = (img - mu) ** 2
        F = np.sum(Y * (Q / C))
        return F

    def update_clarity(self):
        try:
            if self.camera_service and self.camera_service.start_flag == 1:
                image_clarity = self.camera_service.image
                if image_clarity is not None:
                    left_half_img = image_clarity[:, :image_clarity.shape[1] // 2]
                    clarity_value = int(self.Laplacian_variance(left_half_img))
                    if self.clarity_callback:
                        self.clarity_callback(str(clarity_value))
        except Exception:
            pass

    def _acquire_img(self):
        if self.camera_service and self.camera_service.start_flag == 1:
            image = self.camera_service.image.copy()
            img = image.astype(float) / 256
            img1 = img[:, 0:1280]
            img2 = img[:, 1280:2560]
            img2 = fliplr(img2)
            return img1, img2
        return None, None

    def _energy_match(self, i_minus, i_plus):
        v_minus, v_plus = np.mean(i_minus), np.mean(i_plus)
        return i_minus, i_plus * v_minus / v_plus

    def update_registration_matrix(self):
        try:
            img_plus, img_minus = self._acquire_img()
            if img_plus is None or img_minus is None:
                return False, "未获取到图像，请先开启相机预览"
            i_minus, i_plus = self._energy_match(img_minus, img_plus)
            shift, _, _ = phase_cross_correlation(i_plus, i_minus, upsample_factor=10)
            self.transform_mat = shift
            np.save('transform_matrix.npy', self.transform_mat)
            return True, "配准矩阵更新完成"
        except Exception as e:
            return False, f"更新配准出错: {e}"

    def image_registration(self):
        try:
            img_plus, img_minus = self._acquire_img()
            if img_plus is None or img_minus is None:
                return False, "未获取到图像，请先开启相机预览", None, None

            i_minus, i_plus = self._energy_match(img_minus, img_plus)
            try:
                loaded_transform_mat = np.load('transform_matrix.npy')
                shift_y, shift_x = loaded_transform_mat
                tform_xy = ski_transform.AffineTransform(translation=(shift_y, shift_x))
                i_minus = ski_transform.warp(i_minus, tform_xy.inverse)
            except Exception:
                pass

            i_minus = self._cropping_Image(i_minus, i_plus)
            shift_x, shift_y = phase_cross_correlation(i_plus, i_minus, return_error=False, upsample_factor=10)
            tform_xy = ski_transform.AffineTransform(translation=(shift_y, shift_x))
            i_minus = ski_transform.warp(i_minus, tform_xy.inverse)

            i_minus = i_minus[self.top_black_border_width:(img_minus.shape[0] - self.bottom_black_border_width),
                      self.left_black_border_width:(img_minus.shape[1] - self.right_black_border_width)]
            i_plus = i_plus[self.top_black_border_width:(img_plus.shape[0] - self.bottom_black_border_width),
                     self.left_black_border_width:(img_plus.shape[1] - self.right_black_border_width)]

            self.img_minus = i_minus
            self.img_plus = i_plus

            plus_uint8 = (i_plus * 255).astype(np.uint8)
            minus_uint8 = (i_minus * 255).astype(np.uint8)
            return True, "图像配准完成", plus_uint8, minus_uint8
        except Exception as e:
            return False, f"图像配准出错: {e}", None, None

    def _cropping_Image(self, img_minus, img_plus):
        height_plus, width_plus = img_plus.shape[:2]
        height_minus, width_minus = img_minus.shape[:2]
        crop_height = min(height_plus, height_minus)
        crop_width = min(width_plus, width_minus)
        center_y, center_x = height_minus // 2, width_minus // 2
        start_y = max(0, center_y - crop_height // 2)
        end_y = start_y + crop_height
        start_x = max(0, center_x - crop_width // 2)
        end_x = start_x + crop_width
        return img_minus[start_y:end_y, start_x:end_x]

    def set_defocus(self, value):
        try:
            self.defocus = int(value)
            return True, f"离焦距离设置为 {self.defocus}"
        except ValueError:
            return False, "离焦距离必须为整数"

    def phase_retrieval(self):
        try:
            if self.img_minus is None or self.img_plus is None:
                return False, "请先执行图像配准", None, None

            focus = self.img_plus / 2 + self.img_minus / 2
            diff = (self.img_plus - self.img_minus) / (2 * self.defocus * 1e-3)
            diff = LowFrequencyFilter.interest_filtering(diff, 10)
            phase = self._tie_solve_differential(focus, diff, wavelength=632.8e-9, pixel_size=48e-7, epsilon=3e7)

            focus_uint8 = (focus * 255).astype(np.uint8)
            phase_uint8 = (phase * 255).astype(np.uint8)
            return True, "相位恢复完成", focus_uint8, phase_uint8
        except Exception as e:
            return False, f"相位恢复出错: {e}", None, None

    def _ft2(self, img, axes=(-2, -1)):
        return fftshift(fft2(ifftshift(img, axes=axes), axes=axes), axes=axes)

    def _ift2(self, img, axes=(-2, -1)):
        return fftshift(ifft2(ifftshift(img, axes=axes), axes=axes), axes=axes)

    def _tie_solve_differential(self, intensity, differential, wavelength, pixel_size, epsilon):
        k = 2 * np.pi / wavelength
        p_n = intensity.shape
        fx = 2 * np.pi * np.linspace(-1 / pixel_size / 2, 1 / pixel_size / 2, p_n[-1])
        fy = 2 * np.pi * np.linspace(-1 / pixel_size / 2, 1 / pixel_size / 2, p_n[0])
        [fx_mat, fy_mat] = np.meshgrid(fx, fy)
        derivative = k * differential
        fmat_square = 1 / (fx_mat ** 2 + fy_mat ** 2 + epsilon)
        temp1 = self._ft2(derivative) * fmat_square
        temp_x = self._ift2(temp1 * fx_mat) / intensity
        temp_x = self._ft2(temp_x) * fx_mat
        temp_y = self._ift2(temp1 * fy_mat) / intensity
        temp_y = self._ft2(temp_y) * fy_mat
        return self._ift2((temp_x + temp_y) * fmat_square).real

    def image_display(self, img, target_label):
        if img is None or target_label is None:
            return
        try:
            frame = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
            from PyQt6.QtGui import QPixmap, QImage
            h, w = frame.shape[:2]
            qimg = QImage(frame.data, w, h, w, QImage.Format.Format_Grayscale8)
            target_label.setPixmap(QPixmap.fromImage(qimg).scaled(
                target_label.width(), target_label.height(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
        except Exception:
            pass

    @staticmethod
    def image_to_pixmap(img_array, target_width, target_height):
        from PyQt6.QtGui import QPixmap, QImage
        from PyQt6.QtCore import Qt
        if img_array is None:
            return None
        try:
            frame = cv2.normalize(img_array, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
            h, w = frame.shape[:2]
            qimg = QImage(frame.data, w, h, w, QImage.Format.Format_Grayscale8)
            pixmap = QPixmap.fromImage(qimg)
            return pixmap.scaled(target_width, target_height,
                                 Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
        except Exception:
            return None
