import os
import subprocess
import tempfile
import shutil
import logging
import fitz  # PyMuPDF
from docx import Document

from app.parsers.ocr import ocr_image, ocr_pdf_pages

logger = logging.getLogger("parser")

def find_soffice_binary() -> str:
    """Find the LibreOffice soffice binary on the system."""
    # Common locations on macOS
    macos_paths = [
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        "/usr/local/bin/soffice",
        "/opt/homebrew/bin/soffice"
    ]
    for path in macos_paths:
        if os.path.exists(path):
            return path
            
    # Try using system PATH
    soffice_path = shutil.which("soffice")
    if soffice_path:
        return soffice_path
        
    soffice_path = shutil.which("libreoffice")
    if soffice_path:
        return soffice_path
        
    return ""

def convert_doc_to_docx(doc_path: str, output_dir: str) -> str:
    """Convert a .doc file to .docx using headless LibreOffice."""
    soffice_bin = find_soffice_binary()
    if not soffice_bin:
        logger.error("LibreOffice/soffice binary not found. Cannot convert .doc files.")
        raise FileNotFoundError("LibreOffice soffice binary is required to parse .doc files.")
        
    logger.info(f"Converting {doc_path} to .docx using {soffice_bin}")
    try:
        cmd = [
            soffice_bin,
            "--headless",
            "--convert-to", "docx",
            "--outdir", output_dir,
            doc_path
        ]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        
        # Determine the name of the converted file
        base_name = os.path.splitext(os.path.basename(doc_path))[0]
        docx_path = os.path.join(output_dir, f"{base_name}.docx")
        
        if os.path.exists(docx_path):
            logger.info(f"Successfully converted to {docx_path}")
            return docx_path
        else:
            raise FileNotFoundError(f"Expected converted file {docx_path} was not created.")
    except Exception as e:
        logger.error(f"Error during .doc conversion: {e}")
        raise e

def parse_docx(docx_path: str) -> str:
    """Parse text content from a DOCX file."""
    try:
        doc = Document(docx_path)
        full_text = []
        for para in doc.paragraphs:
            full_text.append(para.text)
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text for cell in row.cells]
                full_text.append(" | ".join(row_text))
        return "\n".join(full_text)
    except Exception as e:
        logger.error(f"Error parsing DOCX {docx_path}: {e}")
        return ""

def parse_pdf(pdf_path: str) -> str:
    """Parse text content from a PDF file, falling back to OCR if scanned."""
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text()
            
        # Clean up whitespace
        stripped_text = text.strip()
        
        # Check if the PDF has sparse/no text (i.e. is scanned)
        if len(stripped_text) < 100:
            logger.info(f"PDF {pdf_path} appears to be scanned (extracted length: {len(stripped_text)}). Falling back to OCR.")
            return ocr_pdf_pages(pdf_path)
            
        return text
    except Exception as e:
        logger.error(f"Error parsing PDF {pdf_path}: {e}")
        return ""

def parse_image(image_path: str) -> str:
    """Parse text from a JPG or PNG image using OCR."""
    return ocr_image(image_path)

def parse_document(file_path: str) -> str:
    """Main document parsing entrypoint. Dispatches by file extension."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
        
    ext = os.path.splitext(file_path)[1].lower()
    logger.info(f"Parsing document: {file_path} with extension {ext}")
    
    if ext == ".pdf":
        return parse_pdf(file_path)
    elif ext == ".docx":
        return parse_docx(file_path)
    elif ext == ".doc":
        # Convert to DOCX in a temp directory, parse, then clean up
        with tempfile.TemporaryDirectory() as temp_dir:
            try:
                docx_path = convert_doc_to_docx(file_path, temp_dir)
                return parse_docx(docx_path)
            except Exception as e:
                logger.error(f"Failed to parse .doc file: {e}")
                return ""
    elif ext in [".png", ".jpg", ".jpeg"]:
        return parse_image(file_path)
    else:
        logger.warning(f"Unsupported file type: {ext}")
        return ""
