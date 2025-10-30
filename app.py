from flask import Flask, render_template, request, redirect, url_for, send_file, flash, jsonify
import cv2
import pytesseract
import os
from werkzeug.utils import secure_filename
from fpdf import FPDF
import numpy as np
from datetime import datetime
from PIL import Image
import io
import base64

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['PROCESSED_FOLDER'] = 'static/processed'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB limit
app.secret_key = 'your-secret-key-here'

# Ensure folders exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)

# Allowed file extensions
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'tiff'}

def allowed_file(filename):
    return ('.' in filename and 
            filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS and
            not any(char in filename for char in ['/', '\\', ':', '*', '?', '"', '<', '>', '|']))

def preprocess_image(image_path):
    """Enhanced image preprocessing for better OCR results"""
    try:
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError("Could not read image")

        # Resize if too large
        img = resize_image(img, max_dimension=1600)
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        
        # Binarization
        _, thresh_otsu = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        if np.mean(thresh_otsu) < 25 or np.mean(thresh_otsu) > 230:
            thresh = cv2.adaptiveThreshold(
                enhanced, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY_INV, 31, 11
            )
        else:
            thresh = thresh_otsu

        # Noise removal
        kernel = np.ones((2, 2), np.uint8)
        processed = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)

        return processed
    except Exception as e:
        raise Exception(f"Image processing failed: {str(e)}")

def resize_image(image, max_dimension=1600):
    """Resize image while maintaining aspect ratio"""
    h, w = image.shape[:2]
    if max(h, w) > max_dimension:
        ratio = max_dimension / max(h, w)
        new_size = (int(w*ratio), int(h*ratio))
        return cv2.resize(image, new_size, interpolation=cv2.INTER_AREA)
    return image

def clean_pdf_text(text):
    """Replace problematic characters for PDF generation"""
    replacements = {
        '“': '"', '”': '"',
        '‘': "'", '’': "'",
        '–': '-', '—': '-',
        '…': '...'
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process():
    if 'file' not in request.files:
        flash('No file selected')
        return redirect(url_for('index'))

    file = request.files['file']
    if file.filename == '':
        flash('No file selected')
        return redirect(url_for('index'))

    if not allowed_file(file.filename):
        flash('Invalid file type. Allowed types: png, jpg, jpeg, bmp, tiff')
        return redirect(url_for('index'))

    try:
        # Save original file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{secure_filename(file.filename)}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # Process image
        processed_img = preprocess_image(filepath)

        # Save processed image
        processed_filename = f"processed_{filename}"
        processed_filepath = os.path.join(app.config['PROCESSED_FOLDER'], processed_filename)
        cv2.imwrite(processed_filepath, processed_img)

        # OCR with config for better accuracy
        extracted_text = pytesseract.image_to_string(
            processed_img,
            config='--oem 3 --psm 6'
        )

        return render_template(
            'index.html',
            original_image="uploads/" + filename,
            processed_image="processed/" + processed_filename,
            extracted_text=extracted_text
        )

    except Exception as e:
        flash(f'Error processing file: {str(e)}')
        return redirect(url_for('index'))

@app.route('/download_pdf', methods=['POST'])
def download_pdf():
    try:
        text = clean_pdf_text(request.form.get('text', ''))
        if not text.strip():
            flash('No text to save')
            return redirect(url_for('index'))

        # Create PDF with Unicode support
        pdf = FPDF()
        pdf.add_page()
        
        # Try to use Arial (built-in) or fallback to Helvetica
        try:
            pdf.add_font('Arial', '', 'arial.ttf', uni=True)
            pdf.set_font('Arial', size=12)
        except:
            pdf.set_font('Helvetica', size=12)
        
        # Add title
        pdf.set_font('Arial' if 'Arial' in pdf.fonts else 'Helvetica', 'B', 16)
        pdf.cell(0, 10, "Extracted Text", 0, 1, 'C')
        pdf.ln(10)
        
        # Add content
        pdf.multi_cell(0, 10, text)
        
        # Save PDF with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        pdf_path = f"static/extracted_text_{timestamp}.pdf"
        pdf.output(pdf_path)

        return send_file(pdf_path, as_attachment=True)

    except Exception as e:
        flash(f'Error generating PDF: {str(e)}')
        return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)