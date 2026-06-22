import os
import sys
import logging
from PIL import Image

logger = logging.getLogger("parser")

# Initialize PaddleOCR lazily to avoid startup delay
_ocr_instance = None

def get_ocr_instance():
    global _ocr_instance
    if _ocr_instance is None:
        try:
            from paddleocr import PaddleOCR
            # Set up PaddleOCR with English language and angle classification
            _ocr_instance = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
            logger.info("PaddleOCR initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize PaddleOCR: {e}")
            _ocr_instance = False
    return _ocr_instance

def ocr_image(image_path: str) -> str:
    """Run PaddleOCR on a single image and return extracted text."""
    ocr = get_ocr_instance()
    if not ocr:
        logger.warning("OCR engine not available. Skipping OCR.")
        return ""
    
    try:
        # Perform OCR
        result = ocr.ocr(image_path, cls=True)
        if not result or not result[0]:
            return ""
        
        lines = []
        for line in result[0]:
            text = line[1][0]
            lines.append(text)
        return "\n".join(lines)
    except Exception as e:
        logger.error(f"Error running OCR on {image_path}: {e}")
        return ""

def ocr_pdf_pages(pdf_path: str) -> str:
    """Convert PDF pages to images using PyMuPDF and perform OCR on each page."""
    import fitz # PyMuPDF
    doc_text = []
    try:
        doc = fitz.open(pdf_path)
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            pix = page.get_pixmap(dpi=150) # render page to an image
            temp_img_path = f"/tmp/page_{page_num}.png"
            pix.save(temp_img_path)
            
            # OCR the image
            page_text = ocr_image(temp_img_path)
            doc_text.append(page_text)
            
            # Cleanup
            if os.path.exists(temp_img_path):
                os.remove(temp_img_path)
        return "\n".join(doc_text)
    except Exception as e:
        logger.error(f"Error running OCR on PDF {pdf_path}: {e}")
        return ""
