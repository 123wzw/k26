import cv2
import numpy as np
from PIL import Image
from typing import List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class TextLine:
    image: np.ndarray
    bbox: Tuple[int, int, int, int]
    is_vertical: bool = False


class ImagePreprocessor:
    def __init__(self):
        self.min_line_height = 20
        self.min_line_width = 50
        self.gaussian_kernel = (5, 5)
        self.threshold_block_size = 15
        self.threshold_c = 5

    def preprocess(self, image: Image.Image) -> Tuple[Image.Image, List[TextLine], str]:
        img_array = np.array(image)
        
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array
        
        denoised = self._denoise(gray)
        
        is_vertical = self._detect_text_orientation(denoised)
        
        if is_vertical:
            denoised = self._rotate_image(denoised, -90)
            img_array = self._rotate_image(img_array, -90)
        
        binary = self._binarize(denoised)
        
        lines = self._detect_text_lines(binary, img_array)
        
        processed_image = Image.fromarray(img_array if len(img_array.shape) == 3 else cv2.cvtColor(img_array, cv2.COLOR_GRAY2RGB))
        
        orientation = "vertical" if is_vertical else "horizontal"
        
        return processed_image, lines, orientation

    def _denoise(self, gray: np.ndarray) -> np.ndarray:
        denoised = cv2.GaussianBlur(gray, self.gaussian_kernel, 0)
        return denoised

    def _binarize(self, gray: np.ndarray) -> np.ndarray:
        binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, self.threshold_block_size, self.threshold_c
        )
        
        kernel = np.ones((3, 3), np.uint8)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        
        return binary

    def _detect_text_orientation(self, gray: np.ndarray) -> bool:
        edges = cv2.Sobel(gray, cv2.CV_8U, 1, 0, ksize=3)
        horizontal_edges = np.sum(edges)
        
        edges_v = cv2.Sobel(gray, cv2.CV_8U, 0, 1, ksize=3)
        vertical_edges = np.sum(edges_v)
        
        height, width = gray.shape
        horizontal_proj = np.sum(gray, axis=1)
        vertical_proj = np.sum(gray, axis=0)
        
        h_peaks = self._count_peaks(horizontal_proj)
        v_peaks = self._count_peaks(vertical_proj)
        
        h_density = h_peaks / height if height > 0 else 0
        v_density = v_peaks / width if width > 0 else 0
        
        return v_density > h_density * 0.8

    def _count_peaks(self, projection: np.ndarray, threshold: float = 0.1) -> int:
        mean_val = np.mean(projection)
        std_val = np.std(projection)
        
        if std_val == 0:
            return 0
        
        peaks = 0
        in_peak = False
        
        for val in projection:
            normalized = (val - mean_val) / std_val if std_val > 0 else 0
            if normalized > threshold and not in_peak:
                peaks += 1
                in_peak = True
            elif normalized < -threshold and in_peak:
                in_peak = False
        
        return peaks

    def _rotate_image(self, image: np.ndarray, angle: float) -> np.ndarray:
        height, width = image.shape[:2]
        center = (width // 2, height // 2)
        
        rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        
        abs_cos = abs(rotation_matrix[0, 0])
        abs_sin = abs(rotation_matrix[0, 1])
        
        new_width = int(height * abs_sin + width * abs_cos)
        new_height = int(height * abs_cos + width * abs_sin)
        
        rotation_matrix[0, 2] += new_width // 2 - center[0]
        rotation_matrix[1, 2] += new_height // 2 - center[1]
        
        if len(image.shape) == 3:
            rotated = cv2.warpAffine(image, rotation_matrix, (new_width, new_height), 
                                     flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        else:
            rotated = cv2.warpAffine(image, rotation_matrix, (new_width, new_height),
                                     flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        
        return rotated

    def _detect_text_lines(self, binary: np.ndarray, original: np.ndarray) -> List[TextLine]:
        height, width = binary.shape
        
        horizontal_proj = np.sum(binary, axis=1)
        
        threshold = np.max(horizontal_proj) * 0.05
        
        lines = []
        in_line = False
        line_start = 0
        
        for i in range(height):
            if horizontal_proj[i] > threshold and not in_line:
                in_line = True
                line_start = i
            elif horizontal_proj[i] < threshold and in_line:
                in_line = False
                line_end = i
                
                line_height = line_end - line_start
                if line_height >= self.min_line_height:
                    padding = 5
                    y1 = max(0, line_start - padding)
                    y2 = min(height, line_end + padding)
                    
                    col_proj = np.sum(binary[y1:y2, :], axis=0)
                    cols = np.where(col_proj > 0)[0]
                    
                    if len(cols) > 0:
                        x1 = max(0, cols[0] - 5)
                        x2 = min(width, cols[-1] + 5)
                        
                        if (x2 - x1) >= self.min_line_width:
                            if len(original.shape) == 3:
                                line_img = original[y1:y2, x1:x2, :]
                            else:
                                line_img = original[y1:y2, x1:x2]
                            
                            lines.append(TextLine(
                                image=line_img,
                                bbox=(x1, y1, x2, y2),
                                is_vertical=False
                            ))
        
        if len(lines) < 2:
            lines = self._alternative_line_detection(binary, original)
        
        return lines

    def _alternative_line_detection(self, binary: np.ndarray, original: np.ndarray) -> List[TextLine]:
        num_chunks = 6
        height, width = binary.shape
        chunk_height = height // num_chunks
        
        lines = []
        
        for i in range(num_chunks):
            y1 = i * chunk_height
            y2 = (i + 1) * chunk_height if i < num_chunks - 1 else height
            
            if len(original.shape) == 3:
                line_img = original[y1:y2, :, :]
            else:
                line_img = original[y1:y2, :]
            
            lines.append(TextLine(
                image=line_img,
                bbox=(0, y1, width, y2),
                is_vertical=False
            ))
        
        return lines

    def enhance_image(self, image: Image.Image) -> Image.Image:
        img_array = np.array(image)
        
        if len(img_array.shape) == 3:
            lab = cv2.cvtColor(img_array, cv2.COLOR_RGB2LAB)
            l, a, b = cv2.split(lab)
            
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            l = clahe.apply(l)
            
            enhanced = cv2.merge((l, a, b))
            enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2RGB)
        else:
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(img_array)
        
        return Image.fromarray(enhanced)

    def deskew(self, image: Image.Image) -> Image.Image:
        img_array = np.array(image)
        
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array
        
        gray = cv2.bitwise_not(gray)
        
        coords = np.column_stack(np.where(gray > 0))
        angle = cv2.minAreaRect(coords)[-1]
        
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        
        if abs(angle) > 0.5:
            (h, w) = img_array.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            if len(img_array.shape) == 3:
                rotated = cv2.warpAffine(img_array, M, (w, h),
                                         flags=cv2.INTER_CUBIC,
                                         borderMode=cv2.BORDER_REPLICATE)
            else:
                rotated = cv2.warpAffine(img_array, M, (w, h),
                                         flags=cv2.INTER_CUBIC,
                                         borderMode=cv2.BORDER_REPLICATE)
            return Image.fromarray(rotated)
        
        return image

    def auto_crop(self, image: Image.Image) -> Image.Image:
        img_array = np.array(image)
        
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array
        
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        coords = cv2.findNonZero(binary)
        if coords is not None:
            x, y, w, h = cv2.boundingRect(coords)
            padding = 20
            x = max(0, x - padding)
            y = max(0, y - padding)
            w = min(img_array.shape[1] - x, w + 2 * padding)
            h = min(img_array.shape[0] - y, h + 2 * padding)
            
            if len(img_array.shape) == 3:
                cropped = img_array[y:y+h, x:x+w, :]
            else:
                cropped = img_array[y:y+h, x:x+w]
            
            return Image.fromarray(cropped)
        
        return image


preprocessor = ImagePreprocessor()


def get_preprocessor():
    return preprocessor
