import numpy as np
from numpy.fft import fft2, fftshift, ifft2, ifftshift

def ft2(img, axes=(-2, -1)):
    return fftshift(fft2(ifftshift(img, axes=axes), axes=axes), axes=axes)


def ift2(img, axes=(-2, -1)):
    return fftshift(ifft2(ifftshift(img, axes=axes), axes=axes), axes=axes)


class LowFrequencyFilter:
    """ Remove the low frequencies noise of given image. """

    def __init__(self, img: np.ndarray):
        self.image = img
        self.H, self.W = self.image.shape

    @property
    def spectrum(self):
        return ft2(self.image)

    def symmetric_points(self, point_biases, pinhole_size):
        y, x = np.ogrid[:self.H, :self.W]
        x_cen, y_cen = self.W // 2, self.H // 2
        x_bias, y_bias = point_biases
        x_cenp, y_cenp = x_cen + x_bias, y_cen + y_bias  # location of plus hole center
        x_cenm, y_cenm = x_cen - x_bias, y_cen - y_bias  # location of minus hole center
        plus_hole = (x - x_cenp) ** 2 + (y - y_cenp) ** 2 <= pinhole_size ** 2
        minus_hole = (x - x_cenm) ** 2 + (y - y_cenm) ** 2 <= pinhole_size ** 2
        symmetric_holes = np.logical_or(plus_hole, minus_hole)
        return symmetric_holes

    def interest_area_filtering(self, interest_radius, ignore_radius=0.5, replacement="average"):
        """ Usually error frequency data of low freq noised image is appear in the
        center of spectrum, encompassed by the circle specified through the radius 'interest_radius'.
        The param 'ignore_radius' indicates the center low freq area should not be modified.
        'replacement' reveal the strategy of error freq point aligning.
        """
        # All frequencies point bigger then a threshold will be modified
        y, x = np.ogrid[:self.H, :self.W]
        y_center, x_center = self.H // 2, self.W // 2
        distance = (x - x_center) ** 2 + (y - y_center) ** 2
        interest_area = np.logical_and(ignore_radius ** 2 < distance, distance <= interest_radius ** 2)

        log_spectrum = np.log10(np.clip(abs(self.spectrum), 1, None))
        frequency_avg = np.mean(log_spectrum, dtype=np.float32, where=interest_area)
        err_frequencies = interest_area * log_spectrum >= frequency_avg

        spectrum_abs = abs(self.spectrum)
        if replacement == "average":
            spectrum_abs[err_frequencies] = 10 ** frequency_avg

        self.image = ift2(spectrum_abs * np.exp(1j * np.angle(self.spectrum))).real
        return self.image

    def symmetric_holes_filtering(self, symmetric_point: tuple = None, symmetric_pinhole_size=2, interest_radius=10,
                                  ignore_radius=0.5, replacement="average"):
        """ Only the frequencies  inside the symmetric hole will be modified
        'symmetric_point' is used to remove strips on spatial image. """
        # symmetric_hole: (dx, dy)
        symmetric_holes = self.symmetric_points(symmetric_point, symmetric_pinhole_size)

        y, x = np.ogrid[:self.H, self.W]
        y_center, x_center = self.H // 2, self.W // 2
        distance = (x - x_center) ** 2 + (y - y_center) ** 2
        interest_area = np.logical_and(ignore_radius ** 2 < distance, distance <= interest_radius ** 2)
        averaged_mask = interest_area * ~symmetric_holes

        log_spectrum = np.log10(np.clip(abs(self.spectrum), 1, None))
        log_average = np.mean(log_spectrum, dtype=float, where=averaged_mask)
        err_frequencies = log_spectrum * symmetric_holes > log_average

        spectrum_abs = abs(self.spectrum)
        if replacement == "average":
            spectrum_abs[err_frequencies] = 10 ** log_average

        self.image = ift2(spectrum_abs * np.exp(1j * np.angle(self.spectrum))).real
        return self.image

    @classmethod
    def sym_filtering(cls, image, symmetric_point: tuple = None, symmetric_pinhole_size=2,
                      averaged_radius=10, ignore_radius=0.5, replacement="average"):
        lf_filter = cls(image)
        return lf_filter.symmetric_holes_filtering(symmetric_point, symmetric_pinhole_size,
                                                   averaged_radius, ignore_radius, replacement)

    @classmethod
    def interest_filtering(cls, image, interest_radius, ignore_radius=0.5, replacement="average"):
        lf_filter = cls(image)
        return lf_filter.interest_area_filtering(interest_radius, ignore_radius, replacement)
