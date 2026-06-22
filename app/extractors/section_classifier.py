import re
import logging
from app.extractors.utils import clean_header_text, is_section_header

logger = logging.getLogger("parser")

# Define the 15 section types
SECTION_TYPES = [
    "PERSONAL_INFO", "EDUCATION", "WORK_EXPERIENCE", "CURRENT_POSITION",
    "ADMINISTRATIVE_ROLE", "RESEARCH_INTEREST", "PUBLICATION", "PROJECT",
    "AWARD", "MEMBERSHIP", "PATENT", "TEACHING_ACTIVITY", "GUIDANCE",
    "RESPONSIBILITY", "OTHER"
]

# Map keywords to section types
SECTION_KEYWORDS = {
    "EDUCATION": [
        "education", "academics", "academic record", "academic records", "academic performance", 
        "academic profile", "educational qualifications", "academic background", 
        "qualifications", "educational detail", "educational details", "academic credentials",
        "academic qualification", "academic qualifications", "educational profile"
    ],
    "WORK_EXPERIENCE": [
        "experience", "work experience", "professional experience", "past experience", 
        "employment profile", "work history", "teaching experience", "employment history",
        "previous employment", "employment record", "employment records"
    ],
    "CURRENT_POSITION": [
        "current designation", "current position", "present employment", "current employment", 
        "present designation"
    ],
    "ADMINISTRATIVE_ROLE": [
        "administrative role", "administrative roles", "administrative position", 
        "administrative positions", "administrative experience", "administration", 
        "administrative responsibilities", "administrative assignment", "administrative assignments",
        "administrative responsibility"
    ],
    "RESEARCH_INTEREST": [
        "research interest", "research interests", "areas of interest", "fields of specialization", 
        "specialization", "research areas", "teaching interest", "teaching interests"
    ],
    "PUBLICATION": [
        "publication", "publications", "research papers", "journal papers", "conference papers", 
        "selected publications", "list of publications", "journals", "conferences", "papers", 
        "books", "book chapters", "research publications"
    ],
    "PROJECT": [
        "project", "projects", "research projects", "sponsored projects", "consultancy", 
        "funded projects", "sponsored research", "sponsored research projects"
    ],
    "AWARD": [
        "award", "awards", "honors", "achievements", "recognitions", "medals", "fellowships",
        "distinction", "distinctions"
    ],
    "MEMBERSHIP": [
        "membership", "memberships", "professional memberships", "professional affiliations", 
        "societies", "professional bodies", "association", "associations"
    ],
    "PATENT": [
        "patent", "patents", "ipr", "intellectual property", "intellectual property rights"
    ],
    "TEACHING_ACTIVITY": [
        "teaching activity", "teaching activities", "courses taught", "classroom teaching", 
        "teaching load", "subjects taught"
    ],
    "GUIDANCE": [
        "guidance", "research guidance", "thesis supervised", "phd guided", "m.tech guided", 
        "students supervised", "students guided", "thesis supervision", "supervision"
    ],
    "RESPONSIBILITY": [
        "responsibility", "responsibilities", "positions of responsibility", "key responsibilities", 
        "duties"
    ],
    "PERSONAL_INFO": [
        "personal information", "personal details", "contact info", "address", "contact details", 
        "profile", "about me", "biography"
    ],
    "OTHER": [
        "references", "referees", "declaration", "hobbies", "interests", "languages",
        "extracurricular", "extra-curricular", "co-curricular", "activities", "personal profile"
    ]
}

def classify_section_header(line: str) -> str:
    cleaned = clean_header_text(line)
    if not cleaned:
        return None
        
    for section_type, keywords in SECTION_KEYWORDS.items():
        if any(cleaned == kw for kw in keywords) or any(cleaned.startswith(kw) for kw in keywords):
            return section_type
            
    # Substring matches as fallback
    for section_type, keywords in SECTION_KEYWORDS.items():
        if any(kw in cleaned for kw in keywords):
            return section_type
            
    return None

def is_running_header_or_page_number(line_str: str) -> bool:
    s = line_str.strip().lower()
    if not s:
        return True
    # Page numbers
    if re.search(r'\bpage\s+\d+\b', s) or re.search(r'\b\d+\s+of\s+\d+\b', s):
        return True
    # Standalone digits
    if re.match(r'^\d+$', s):
        return True
    # Running CV headers
    if "curriculum vitae" in s or "resume" in s:
        if len(s) > 20: # e.g. "Curriculum Vitae - Harish C. Phuleria"
            return True
    return False

def segment_cv_into_sections(text: str) -> dict:
    """
    Segment the resume/CV text into blocks/sections.
    Returns a dict mapping SECTION_TYPE -> list of lines.
    """
    lines = text.split("\n")
    sections = {st: [] for st in SECTION_TYPES}
    
    current_section = "PERSONAL_INFO"  # Default starting section
    
    for line in lines:
        line_strip = line.strip()
        if not line_strip:
            continue
            
        # Skip running headers, footers, and page numbers
        if is_running_header_or_page_number(line_strip):
            continue
            
        # Check if line is a header
        is_header = False
        cleaned_h = clean_header_text(line_strip)
        
        # Heuristics for header detection
        looks_like_header = False
        
        # 1. Matches is_section_header
        if is_section_header(line_strip):
            looks_like_header = True
            
        # 2. Starts with Roman numerals (e.g. I. Education or II. Present Employment)
        elif re.match(r'^[IVXLC]+\.\s', line_strip, re.IGNORECASE) and len(line_strip) < 50:
            looks_like_header = True
            
        # 3. Starts with digit prefix but ends with period/punctuation (e.g. 1. Education.)
        elif re.match(r'^\d+\.\s', line_strip) and len(line_strip) < 40:
            # Only treat as header if it maps to a known section!
            if classify_section_header(line_strip):
                looks_like_header = True
        
        if looks_like_header:
            # Check if it maps to any known section keywords
            mapped_type = classify_section_header(line_strip)
            if mapped_type:
                current_section = mapped_type
                is_header = True
            elif cleaned_h and len(cleaned_h) < 40 and any(cleaned_h.startswith(w) for w in ["curriculum", "resume", "biodata"]) and current_section == "PERSONAL_INFO":
                current_section = "PERSONAL_INFO"
                is_header = True
            else:
                # Unmapped header
                if current_section == "PERSONAL_INFO":
                    # Do not transition to OTHER. Keep appending to PERSONAL_INFO as regular text
                    is_header = False
                else:
                    current_section = "OTHER"
                    is_header = True
                
        if not is_header:
            sections[current_section].append(line_strip)
            
    return sections
