import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io
from fpdf import FPDF

def extract_text_from_pdf(pdf_path):
    doc = fitz.open(pdf_path)
    full_text = ""

    for page in doc:
        # 1. Try direct text extraction (Digital PDF)
        text = page.get_text().strip()
        
        # 2. If no text (Scanned PDF), use OCR
        if len(text) < 50: 
            pix = page.get_pixmap()
            img = Image.open(io.BytesIO(pix.tobytes()))
            text = pytesseract.image_to_string(img)
        
        full_text += text + "\n"
    
    # 3. Basic Noise Cleaning (Regex or Simple Logic)
    # Remove common hospital header keywords or page numbers
    cleaned_lines = [line for line in full_text.split('\n') 
                     if not any(word in line.upper() for word in ["PAGE", "HOSPITAL", "DATE:", "LOGO"])]
    
    return "\n".join(cleaned_lines)

def save_as_pdf(simplified_text, output_filename):
    # Use FPDF2 which handles UTF-8 much better
    pdf = FPDF()
    pdf.add_page()
    
    # Use a standard font that usually handles basic Unicode symbols
    # or just use 'helvetica' which is standard in fpdf2
    pdf.set_font("helvetica", size=12)
    
    # Clean the text: Replace the fancy bullet \u2022 with a standard hyphen
    # if the font still struggles, but fpdf2 + helvetica is usually safe.
    safe_text = simplified_text.replace('\u2022', '-') 
    
    # multi_cell with wrap
    pdf.multi_cell(0, 10, txt=safe_text)
    
    pdf.output(output_filename)