import cv2
import numpy as np
import pytesseract
import base64
from PIL import Image
import io
import matplotlib.pyplot as plt

def process_image_with_progress(image_path: str) -> dict:
    """Process image with progress visualization"""
    result = {
        'processing_stages': [],
        'final_text': None,
        'error': None
    }
    
    try:
        # STAGE 1: Original Image
        with Image.open(image_path) as pil_img:
            original_img = pil_img.copy()
            img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
            img = resize_image(img)
        
        result['processing_stages'].append({
            'name': '1. Original Image',
            'image': image_to_base64(original_img)
        })

        # STAGE 2: Grayscale Conversion
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray_pil = Image.fromarray(gray)
        result['processing_stages'].append({
            'name': '2. Grayscale Conversion',
            'image': image_to_base64(gray_pil)
        })

        # STAGE 3: Contrast Enhancement
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        enhanced_pil = Image.fromarray(enhanced)
        result['processing_stages'].append({
            'name': '3. Contrast Enhanced',
            'image': image_to_base64(enhanced_pil)
        })

        # STAGE 4: Binarization
        _, thresh_otsu = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        if np.mean(thresh_otsu) < 25 or np.mean(thresh_otsu) > 230:
            thresh = cv2.adaptiveThreshold(
                enhanced, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY_INV, 31, 11
            )
            method = "Adaptive Threshold"
        else:
            thresh = thresh_otsu
            method = "Otsu's Threshold"
        
        thresh_pil = Image.fromarray(thresh)
        result['processing_stages'].append({
            'name': f'4. Binarization ({method})',
            'image': image_to_base64(thresh_pil)
        })

        # STAGE 5: Noise Removal
        kernel = np.ones((2,2), np.uint8)
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
        cleaned_pil = Image.fromarray(cleaned)
        result['processing_stages'].append({
            'name': '5. Noise Removed',
            'image': image_to_base64(cleaned_pil)
        })

        # FINAL OCR
        result['final_text'] = pytesseract.image_to_string(cleaned)
        
        result['processing_stages'].append({
            'name': '6. Final Processed Image',
            'image': image_to_base64(cleaned_pil)
        })

    except Exception as e:
        result['error'] = str(e)
    
    return result

def resize_image(image, max_dimension=1600):
    """Resize image while maintaining aspect ratio"""
    h, w = image.shape[:2]
    if max(h, w) > max_dimension:
        ratio = max_dimension / max(h, w)
        new_size = (int(w*ratio), int(h*ratio))
        return cv2.resize(image, new_size, interpolation=cv2.INTER_AREA)
    return image

def image_to_base64(pil_image: Image) -> str:
    """Convert PIL image to base64 string"""
    buffered = io.BytesIO()
    pil_image.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode('utf-8')

def save_processing_stages(result: dict):
    """Save all processing stages as images"""
    for i, stage in enumerate(result['processing_stages']):
        img_data = base64.b64decode(stage['image'])
        with open(f"stage_{i+1}_{stage['name'].lower().replace(' ', '_')}.png", "wb") as f:
            f.write(img_data)