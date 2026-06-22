import re
import logging

logger = logging.getLogger("parser")
from app.extractors.utils import is_section_header, clean_header_text

# Extracurricular Keywords
EXTRACURRICULAR_KEYWORDS = [
    r"\bnss\b", r"\bncc\b", r"\bevent\s+coordinator\b", r"\bcultural\s+activit(?:y|ies)\b",
    r"\bsports\b", r"\bclubs?\b", r"\bcommittees?\b", r"\bvolunteering\b", r"\bsocial\s+service\b",
    r"\byouth\s+festival\b", r"\bcoordinator\b"
]

# Subject Expertise Keywords
SUBJECT_EXPERTISE_KEYWORDS = [
    r"\bcomputer\s+engineering\b", r"\bartificial\s+intelligence\b", r"\bai\b", 
    r"\bmachine\s+learning\b", r"\bml\b", r"\bdata\s+science\b", r"\bcomputer\s+networks?\b", 
    r"\boperating\s+systems?\b", r"\bdatabase\s+systems?\b", r"\bcyber\s+security\b", 
    r"\bsoftware\s+engineering\b", r"\bcloud\s+computing\b", r"\bcompiler\s+design\b", 
    r"\btheory\s+of\s+computation\b", r"\bdata\s+structures\b", r"\balgorithms\b",
    r"\bweb\s+technologies\b", r"\bdata\s+mining\b", r"\bdeep\s+learning\b"
]

LANGUAGES_CHECKLIST = [
    "english", "hindi", "spanish", "french", "german", "mandarin", "japanese", 
    "tamil", "telugu", "kannada", "marathi", "bengali", "gujarati", "punjabi"
]

PROJECTS_HEADERS = ["projects", "academic projects", "key projects", "personal projects", "selected projects"]
CERTIFICATIONS_HEADERS = ["certifications", "licenses & certifications", "courses", "professional certifications"]

def extract_projects(text: str) -> list:
    """Extract project entries from the Projects section."""
    lines = text.split("\n")
    proj_section = []
    in_proj = False
    
    for line in lines:
        clean_line = line.strip().lower()
        cleaned_header = clean_header_text(clean_line)
        if any(cleaned_header == header for header in PROJECTS_HEADERS):
            in_proj = True
            continue
            
        if in_proj:
            if is_section_header(line) and cleaned_header and (
                "experience" in cleaned_header or 
                "education" in cleaned_header or 
                "publication" in cleaned_header or 
                "skill" in cleaned_header or
                "certif" in cleaned_header or
                "activity" in cleaned_header or
                "declaration" in cleaned_header
            ):
                break
            if line.strip():
                proj_section.append(line.strip())
                
    projects_list = []
    current_project = None
    
    for entry in proj_section:
        # If it looks like a project title (bulleted or short line preceding description)
        is_title = entry.startswith("•") or entry.startswith("-") or entry.startswith("*") or len(entry) < 60
        
        # Clean bullets
        clean_entry = re.sub(r"^[^a-zA-Z0-9]+", "", entry).strip()
        if not clean_entry:
            continue
            
        if is_title or not current_project:
            # Save previous project
            if current_project:
                projects_list.append(current_project)
            current_project = {
                "title": clean_entry[:100],
                "description": clean_entry
            }
        else:
            # Append to description
            current_project["description"] += " " + clean_entry
            
    if current_project:
        projects_list.append(current_project)
        
    return projects_list

def extract_certifications(text: str) -> list:
    """Extract certification details."""
    lines = text.split("\n")
    cert_section = []
    in_cert = False
    
    for line in lines:
        clean_line = line.strip().lower()
        cleaned_header = clean_header_text(clean_line)
        if any(cleaned_header == header for header in CERTIFICATIONS_HEADERS):
            in_cert = True
            continue
            
        if in_cert:
            if is_section_header(line) and cleaned_header and (
                "experience" in cleaned_header or 
                "education" in cleaned_header or 
                "publication" in cleaned_header or 
                "skill" in cleaned_header or
                "project" in cleaned_header or
                "activity" in cleaned_header
            ):
                break
            if line.strip():
                cert_section.append(line.strip())
                
    certifications_list = []
    for entry in cert_section:
        if len(entry.strip()) < 5:
            continue
        cleaned = re.sub(r"^[^a-zA-Z0-9]+", "", entry).strip()
        
        # Look for issuing org like "by Google", "from Coursera", "Udemy"
        issuing_org = "N/A"
        org_match = re.search(r"\b(?:by|from|at|via)\s+([A-Za-z\s]+)\b", cleaned, re.IGNORECASE)
        if org_match:
            issuing_org = org_match.group(1).strip()
            
        certifications_list.append({
            "title": cleaned[:100],
            "issuing_org": issuing_org
        })
        
    return certifications_list

def extract_languages(text: str) -> list:
    """Detect spoken/written languages from predefined list or languages section."""
    found = set()
    lower_text = text.lower()
    
    # 1. Simple search
    for lang in LANGUAGES_CHECKLIST:
        if re.search(r"\b" + re.escape(lang) + r"\b", lower_text):
            found.add(lang.title())
            
    # 2. Languages section search
    lines = text.split("\n")
    in_lang_section = False
    for line in lines:
        clean_line = line.strip().lower()
        if "languages" in clean_line and len(clean_line) < 25:
            in_lang_section = True
            continue
        if in_lang_section:
            if clean_line and len(clean_line) < 30 and any(h in clean_line for h in ["experience", "education", "skills"]):
                break
            # Split and extract
            tokens = re.split(r"[,;•|]|\s-\s", line)
            for token in tokens:
                t = token.strip().title()
                if t and len(t) > 2 and len(t.split()) <= 2:
                    found.add(t)
                    
    # Default to English if none found, as most resumes are written in English
    if not found:
        found.add("English")
        
    return sorted(list(found))

def extract_extracurriculars(text: str) -> list:
    """Identify extracurricular activities based on keywords."""
    found = set()
    lines = text.split("\n")
    
    # Direct match on keywords
    for line in lines:
        for pattern in EXTRACURRICULAR_KEYWORDS:
            match = re.search(pattern, line, re.IGNORECASE)
            if match:
                # Capture the matching word/phrase or the context around it
                phrase = match.group(0).title()
                # Clean up specific abbreviations
                if phrase.lower() == "nss":
                    phrase = "NSS (National Service Scheme)"
                elif phrase.lower() == "ncc":
                    phrase = "NCC (National Cadet Corps)"
                found.add(phrase)
                
    return sorted(list(found))

def extract_subject_expertise(text: str) -> list:
    """Detect academic subject expertise from text."""
    found = set()
    # Check text for matches
    for pattern in SUBJECT_EXPERTISE_KEYWORDS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            matched_phrase = match.group(0).strip().title()
            if matched_phrase == "Ai":
                matched_phrase = "Artificial Intelligence (AI)"
            elif matched_phrase == "Ml":
                matched_phrase = "Machine Learning (ML)"
            found.add(matched_phrase)
            
    return sorted(list(found))
