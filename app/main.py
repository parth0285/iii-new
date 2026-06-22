import os
import time
import json
import logging
import shutil
from typing import List
from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.database import init_db, get_db_connection, save_candidate, get_candidate_by_id, get_candidates_list
from app.parsers import parse_document
from app.extractors import extract_resume_info
from app.excel_generator import generate_candidate_excel, generate_consolidated_excel

# Initialize logger
logger = logging.getLogger("parser")

app = FastAPI(title="Offline Resume Information Extraction & Faculty Evaluation System")

# Configure CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directories
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
TEST_RESUMES_DIR = os.path.join(BASE_DIR, "test_resumes")
PARSED_OUTPUT_DIR = os.path.join(BASE_DIR, "parsed_output")
GENERATED_EXCELS_DIR = os.path.join(BASE_DIR, "generated_excels")

os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(TEST_RESUMES_DIR, exist_ok=True)
os.makedirs(PARSED_OUTPUT_DIR, exist_ok=True)
os.makedirs(GENERATED_EXCELS_DIR, exist_ok=True)

# Initialize DB on startup
@app.on_event("startup")
def startup_event():
    init_db()
    logger.info("FastAPI Server Started. SQLite Database Initialized.")

class ParseRequest(BaseModel):
    file_path: str

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.post("/upload")
async def upload_resume(file: UploadFile = File(...)):
    """Upload a single file, parse, extract data, save to DB, generate Excel."""
    start_time = time.time()
    
    # Save uploaded file
    file_path = os.path.join(UPLOADS_DIR, file.filename)
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        logger.error(f"Failed to save uploaded file: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")
        
    # Process file
    try:
        raw_text = parse_document(file_path)
        if not raw_text:
            raise HTTPException(status_code=400, detail="Could not extract text from document.")
            
        extracted_data = extract_resume_info(raw_text)
        
        # Save to DB
        with get_db_connection() as conn:
            candidate_id = save_candidate(conn, extracted_data)
            
        # Generate Excel
        excel_filename = f"{candidate_id:03d}.xlsx"
        generate_candidate_excel(extracted_data, GENERATED_EXCELS_DIR, excel_filename)
        
        processing_time = time.time() - start_time
        logger.info(f"Processed upload '{file.filename}' in {processing_time:.2f}s")
        
        # Merge ID and return
        extracted_data["id"] = candidate_id
        return extracted_data
    except Exception as e:
        logger.error(f"Error processing uploaded resume {file.filename}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/parse")
def parse_local_file(request: ParseRequest):
    """Parse a local file on the server machine."""
    start_time = time.time()
    file_path = request.file_path
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")
        
    try:
        raw_text = parse_document(file_path)
        if not raw_text:
            raise HTTPException(status_code=400, detail="Could not extract text from document.")
            
        extracted_data = extract_resume_info(raw_text)
        
        # Save to DB
        with get_db_connection() as conn:
            candidate_id = save_candidate(conn, extracted_data)
            
        # Generate Excel
        excel_filename = f"{candidate_id:03d}.xlsx"
        generate_candidate_excel(extracted_data, GENERATED_EXCELS_DIR, excel_filename)
        
        processing_time = time.time() - start_time
        logger.info(f"Processed file '{file_path}' in {processing_time:.2f}s")
        
        extracted_data["id"] = candidate_id
        return extracted_data
    except Exception as e:
        logger.error(f"Error processing local file {file_path}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/parse-all")
def parse_all_resumes():
    """Processes all resumes inside test_resumes/ folder and creates parsed_output."""
    start_time = time.time()
    
    # Get all files inside test_resumes/
    files = [
        f for f in os.listdir(TEST_RESUMES_DIR)
        if os.path.isfile(os.path.join(TEST_RESUMES_DIR, f)) and not f.startswith(".")
    ]
    
    # Sort files alphabetically to ensure predictable zero-padded ordering
    files.sort()
    
    total_files = len(files)
    successful = 0
    failed = 0
    total_confidence = 0.0
    parsed_candidates = []
    
    # Empty existing parsed_output directory to prevent stale files
    for existing_file in os.listdir(PARSED_OUTPUT_DIR):
        existing_path = os.path.join(PARSED_OUTPUT_DIR, existing_file)
        if os.path.isfile(existing_path):
            os.remove(existing_path)
            
    # Clear the database for a clean batch parse
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM candidates;")
            conn.commit()
        logger.info("Cleared existing database records for fresh batch parse.")
    except Exception as e:
        logger.error(f"Failed to clear database records: {e}")
            
    logger.info(f"Batch parse-all starting for {total_files} files in {TEST_RESUMES_DIR}")
    
    for idx, filename in enumerate(files):
        # Target 3-digit zero-padded index (e.g. 001.json, 002.json)
        padded_idx = f"{idx + 1:03d}"
        file_path = os.path.join(TEST_RESUMES_DIR, filename)
        
        try:
            raw_text = parse_document(file_path)
            if not raw_text:
                raise ValueError("Extracted text was empty.")
                
            extracted_data = extract_resume_info(raw_text)
            
            # Save to DB
            with get_db_connection() as conn:
                candidate_id = save_candidate(conn, extracted_data)
                
            # Merge ID and details
            extracted_data["id"] = candidate_id
            extracted_data["original_filename"] = filename
            
            # Generate Individual Excel (using the single row marking scheme layout)
            excel_filename = f"{padded_idx}.xlsx"
            generate_candidate_excel(extracted_data, GENERATED_EXCELS_DIR, excel_filename)
            
            # Write JSON output
            json_filename = f"{padded_idx}.json"
            json_path = os.path.join(PARSED_OUTPUT_DIR, json_filename)
            
            with open(json_path, "w", encoding="utf-8") as json_file:
                json.dump(extracted_data, json_file, indent=4)
                
            parsed_candidates.append(extracted_data)
            successful += 1
            total_confidence += extracted_data["confidence_score"]
            logger.info(f"Batch parsed [{padded_idx}] {filename} successfully.")
        except Exception as e:
            failed += 1
            logger.error(f"Batch parse failed for file {filename}: {e}")
            
    # Generate Consolidated Master Excel matching the user's requested layout
    if parsed_candidates:
        try:
            generate_consolidated_excel(parsed_candidates, GENERATED_EXCELS_DIR, "consolidated_report.xlsx")
            logger.info("Consolidated Excel report created successfully.")
        except Exception as e:
            logger.error(f"Failed to generate consolidated Excel report: {e}")
            
    processing_time = time.time() - start_time
    avg_confidence = round(total_confidence / successful, 2) if successful > 0 else 0.0
    
    report = {
        "total_files": total_files,
        "successful": successful,
        "failed": failed,
        "processing_time": f"{processing_time:.2f} seconds",
        "average_confidence": avg_confidence
    }
    
    # Save report.json
    report_path = os.path.join(PARSED_OUTPUT_DIR, "report.json")
    with open(report_path, "w", encoding="utf-8") as report_file:
        json.dump(report, report_file, indent=4)
        
    logger.info(f"Batch parse-all completed. Report: {report}")
    return report

@app.get("/candidates")
def list_candidates():
    """Retrieve list of all candidates."""
    try:
        with get_db_connection() as conn:
            candidates = get_candidates_list(conn)
        return candidates
    except Exception as e:
        logger.error(f"Error fetching candidates list: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/candidate/{id}")
def get_candidate(id: int):
    """Retrieve full details of a specific candidate."""
    try:
        with get_db_connection() as conn:
            candidate = get_candidate_by_id(conn, id)
        if not candidate:
            raise HTTPException(status_code=404, detail="Candidate not found")
        return candidate
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error fetching candidate {id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/download-excel/{filename}")
def download_excel(filename: str):
    """Serve the generated candidate Excel sheet for download."""
    file_path = os.path.join(GENERATED_EXCELS_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Excel file {filename} not found.")
    return FileResponse(
        file_path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
