import cv2
import numpy as np
import threading
from PyQt6.QtWidgets import QLabel, QPushButton, QLineEdit
from PyQt6.QtGui import QPixmap, QImage
from cameraControl import CameraController
from numpy import fliplr
from skimage.registration import phase_cross_correlation
import skimage as ski
import skimage.transform as ski_transform
from image import LowFrequencyFilter
from numpy.fft import fft2, fftshift, ifft2, ifftshift
import tifffile as tiff
from PIL import Image
import pickle


class ImageProcessing:
    def __init__(self, parent):
        self.parent = parent
        self.cameraController = CameraController(self.parent)
        self.defocus = 1
        self.img_minus = None
        self.img_plus = None
        self.transform_mat = None

        self.left_black_border_width = 100
        self.top_black_border_width = 20
        self.right_black_border_width = 30
        self.bottom_black_border_width = 60

        parent_item = self.parent.treeWidget.topLevelItem(2)

        child_item_imgclarity = parent_item.child(0)
        self.label_imgclarity = QLabel("未识别到图像")
        self.parent.treeWidget.setItemWidget(child_item_imgclarity, 1, self.label_imgclarity)

        child_item_updateRegistrationMatrix = parent_item.child(1)
        self.btn_updateRegistrationMatrix = QPushButton("更新配准")
        self.parent.treeWidget.setItemWidget(child_item_updateRegistrationMatrix, 1,
                                             self.btn_updateRegistrationMatrix)

        child_item_imageregistration = parent_item.child(2)
        self.btn_imageRegistration = QPushButton("图像配准")
        self.parent.treeWidget.setItemWidget(child_item_imageregistration, 1, self.btn_imageRegistration)

        child_item_defocus = parent_item.child(3)
        self.lineEdit_defocus = QLineEdit()
        self.lineEdit_defocus.setText("1")
        self.parent.treeWidget.setItemWidget(child_item_defocus, 1, self.lineEdit_defocus)

        child_item_phaseretrieval = parent_item.child(4)
        self.btn_phaseretrieval = QPushButton("相位恢复")
        self.parent.treeWidget.setItemWidget(child_item_phaseretrieval, 1, self.btn_phaseretrieval)

        self.btn_imageRegistration.clicked.connect(self.imageRegistration)
        self.btn_updateRegistrationMatrix.clicked.connect(self.updateRegistrationMatrix)
        self.lineEdit_defocus.returnPressed.connect(self.setDefocus)
        self.btn_phaseretrieval.clicked.connect(self.phaseretrieval)

        self.thread = threading.Thread(target=self.calculate_imgclarity)
        self.thread.daemon = True
        self.thread.start()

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

    def calculate_imgclarity(self):
        try:
            threading.Timer(1, self.calculate_imgclarity).start()
            if self.cameraController.start_flag == 1:
                image_clarity = self.cameraController.image
                left_half_img = image_clarity[:, :image_clarity.shape[1] // 2]
                self.label_imgclarity.setText(str(int(self.Laplacian_variance(left_half_img))))
        except Exception as e:
            print("出现错误:", e)

    def acquire_img(self):
        if self.cameraController.start_flag == 1:
            image = self.cameraController.image.copy()
            img = image.astype(float)
            img = img / 256
            img1 = img[:, 0:1280]
            img2 = img[:, 1280:2560]
            img2 = fliplr(img2)
            return img1, img2

    def energy_match(self, i_minus, i_plus):
        v_minus, v_plus = np.mean(i_minus), np.mean(i_plus)
        return i_minus, i_plus * v_minus / v_plus

    def updateRegistrationMatrix(self):
        try:
            print("已切换为纯Python配准模式（无需MATLAB）")
            img_plus, img_minus = self.acquire_img()
            i_minus, i_plus = self.energy_match(img_minus, img_plus)
            shift, _, _ = phase_cross_correlation(i_plus, i_minus, upsample_factor=10)
            self.transform_mat = shift
            np.save('transform_matrix.npy', self.transform_mat)
            print("更新配准矩阵完成")
        except Exception as e:
            print("错误:", e)

    def imageRegistration(self):
        try:
            img_plus, img_minus = self.acquire_img()
            i_minus, i_plus = self.energy_match(img_minus, img_plus)
            print("亮度匹配完成")

            try:
                loaded_transform_mat = np.load('transform_matrix.npy')
                shift_y, shift_x = loaded_transform_mat
                tform_xy = ski_transform.AffineTransform(translation=(shift_y, shift_x))
                i_minus = ski_transform.warp(i_minus, tform_xy.inverse)
                print("配准完成")
            except Exception:
                print("未找到配准矩阵，跳过粗配准")

            i_minus = self.cropping_Image(i_minus, i_plus)
            shift_x, shift_y = phase_cross_correlation(i_plus, i_minus, return_error=False, upsample_factor=10)
            tform_xy = ski_transform.AffineTransform(translation=(shift_y, shift_x))
            i_minus = ski_transform.warp(i_minus, tform_xy.inverse)

            i_minus = i_minus[self.top_black_border_width:(img_minus.shape[0] - self.bottom_black_border_width),
                      self.left_black_border_width:(img_minus.shape[1] - self.right_black_border_width)]
            i_plus = i_plus[self.top_black_border_width:(img_plus.shape[0] - self.bottom_black_border_width),
                     self.left_black_border_width:(img_plus.shape[1] - self.right_black_border_width)]

            self.img_minus = i_minus
            self.img_plus = i_plus

            cv2.imwrite('img_plus.bmp', (i_plus * 255).astype(np.uint8))
            cv2.imwrite('img_minus.bmp', (i_minus * 255).astype(np.uint8))
            self.image_display(i_plus, self.parent.correct_plus)
            self.image_display(i_minus, self.parent.correct_minus)
        except Exception as e:
            print("错误:", e)

    def cropping_Image(self, img_minus, img_plus):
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

    def setDefocus(self):
        self.defocus = int(self.lineEdit_defocus.text())
        print(self.defocus)

    def ft2(self, img, axes=(-2, -1)):
        return fftshift(fft2(ifftshift(img, axes=axes), axes=axes), axes=axes)

    def ift2(self, img, axes=(-2, -1)):
        return fftshift(ifft2(ifftshift(img, axes=axes), axes=axes), axes=axes)

    def tie_solve_differential(self, intensity, differential, wavelength, pixel_size, epsilon):
        k = 2 * np.pi / wavelength
        p_n = intensity.shape
        fx = 2 * np.pi * np.linspace(-1 / pixel_size / 2, 1 / pixel_size / 2, p_n[-1])
        fy = 2 * np.pi * np.linspace(-1 / pixel_size / 2, 1 / pixel_size / 2, p_n[0])
        [fx_mat, fy_mat] = np.meshgrid(fx, fy)
        derivative = k * differential
        fmat_square = 1 / (fx_mat ** 2 + fy_mat ** 2 + epsilon)
        temp1 = self.ft2(derivative) * fmat_square
        temp_x = self.ift2(temp1 * fx_mat) / intensity
        temp_x = self.ft2(temp_x) * fx_mat
        temp_y = self.ift2(temp1 * fy_mat) / intensity
        temp_y = self.ft2(temp_y) * fy_mat
        return self.ift2((temp_x + temp_y) * fmat_square).real

    def phaseretrieval(self):
        try:
            focus = self.img_plus / 2 + self.img_minus / 2
            diff = (self.img_plus - self.img_minus) / (2 * self.defocus * 1e-3)
            diff = LowFrequencyFilter.interest_filtering(diff, 10)
            phase = self.tie_solve_differential(focus, diff, wavelength=632.8e-9, pixel_size=48e-7, epsilon=3e7)
            cv2.imwrite('focus.bmp', (focus * 255).astype(np.uint8))
            cv2.imwrite('phase.bmp', (phase * 255).astype(np.uint8))
            tiff.imwrite('phase.tiff', phase)
            self.image_display(focus, self.parent.label_focus)
            self.image_display(phase, self.parent.label_phase)
            print("相位恢复完成")
        except Exception as e:
            print("错误:", e)

    def image_display(self, img, label):
        frame = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        pil_image = Image.fromarray(frame)
        pil_image.thumbnail((640, 512), Image.Resampling.LANCZOS)
        frame = np.array(pil_image)
        qimg = QImage(frame.data, frame.shape[1], frame.shape[0],
                       frame.strides[0], QImage.Format.Format_Grayscale8)
        label.setPixmap(QPixmap.fromImage(qimg))

    def save_transforms(self, transform, filename):
        with open(filename, 'wb') as f:
            pickle.dump(transform, f)

    def load_transforms(self, filename):
        with open(filename, 'rb') as f:
            return pickle.load(f)
