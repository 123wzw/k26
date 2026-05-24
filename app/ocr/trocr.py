import io
from PIL import Image
import torch
from transformers import TrOCRProcessor, VisionEncoderDecoderModel
from app.config import settings
from app.ocr.preprocess import preprocessor, TextLine
from typing import List, Dict, Any


class TrOCRRecognizer:
    def __init__(self):
        self.processor = None
        self.model = None
        self.device = None
        self.use_line_detection = True
        self._load_model()

    def _load_model(self):
        try:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.processor = TrOCRProcessor.from_pretrained(settings.TROCR_MODEL)
            self.model = VisionEncoderDecoderModel.from_pretrained(settings.TROCR_MODEL)
            self.model.to(self.device)
            self.model.eval()
        except Exception as e:
            raise RuntimeError(f"Failed to load TrOCR model: {str(e)}")

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        if image.mode != "RGB":
            image = image.convert("RGB")
        
        max_size = settings.MAX_IMAGE_SIZE
        if max(image.size) > max_size:
            ratio = max_size / max(image.size)
            new_size = (int(image.size[0] * ratio), int(image.size[1] * ratio))
            image = image.resize(new_size, Image.Resampling.LANCZOS)
        
        return image

    def _recognize_single_image(self, image: Image.Image) -> str:
        try:
            pixel_values = self.processor(
                images=image, return_tensors="pt"
            ).pixel_values
            pixel_values = pixel_values.to(self.device)
            
            with torch.no_grad():
                generated_ids = self.model.generate(
                    pixel_values,
                    max_length=64,
                    num_beams=4,
                    early_stopping=True,
                    no_repeat_ngram_size=2
                )
            
            generated_text = self.processor.batch_decode(
                generated_ids, skip_special_tokens=True
            )[0]
            
            return generated_text.strip()
        except Exception as e:
            return ""

    def _recognize_lines(self, lines: List[TextLine]) -> List[str]:
        results = []
        
        for line in lines:
            try:
                line_image = Image.fromarray(line.image)
                text = self._recognize_single_image(line_image)
                if text:
                    results.append(text)
            except Exception:
                continue
        
        return results

    def recognize(self, image_data: bytes, enable_preprocessing: bool = True) -> Dict[str, Any]:
        try:
            image = Image.open(io.BytesIO(image_data))
            image = self._preprocess_image(image)
            
            if not enable_preprocessing:
                text = self._recognize_single_image(image)
                return {
                    "text": text,
                    "orientation": "unknown",
                    "lines_count": 0,
                    "lines": []
                }
            
            try:
                processed_image, lines, orientation = preprocessor.preprocess(image)
                
                if lines and len(lines) > 0:
                    line_texts = self._recognize_lines(lines)
                    full_text = "\n".join(line_texts)
                else:
                    full_text = self._recognize_single_image(processed_image)
                    line_texts = [full_text] if full_text else []
                
                return {
                    "text": full_text,
                    "orientation": orientation,
                    "lines_count": len(line_texts),
                    "lines": line_texts
                }
                
            except Exception as e:
                text = self._recognize_single_image(image)
                return {
                    "text": text,
                    "orientation": "unknown",
                    "lines_count": 1 if text else 0,
                    "lines": [text] if text else [],
                    "warning": f"Preprocessing failed: {str(e)}"
                }
                
        except Exception as e:
            raise RuntimeError(f"OCR recognition failed: {str(e)}")

    def recognize_simple(self, image_data: bytes) -> str:
        result = self.recognize(image_data, enable_preprocessing=True)
        return result["text"]

    def recognize_with_details(self, image_data: bytes) -> Dict[str, Any]:
        return self.recognize(image_data, enable_preprocessing=True)

    def recognize_file(self, file_path: str) -> str:
        try:
            with open(file_path, "rb") as f:
                image_data = f.read()
            return self.recognize_simple(image_data)
        except Exception as e:
            raise RuntimeError(f"Failed to read image file: {str(e)}")

    def recognize_file_with_details(self, file_path: str) -> Dict[str, Any]:
        try:
            with open(file_path, "rb") as f:
                image_data = f.read()
            return self.recognize_with_details(image_data)
        except Exception as e:
            raise RuntimeError(f"Failed to read image file: {str(e)}")


ocr_recognizer = TrOCRRecognizer()


def get_ocr_recognizer():
    return ocr_recognizer
