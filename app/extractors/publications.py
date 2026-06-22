import re
import logging

logger = logging.getLogger("parser")
from app.extractors.utils import is_section_header, clean_header_text

PUBLICATION_HEADERS = [
    "publications", "research papers", "journal papers", "conference papers",
    "selected publications", "list of publications", "journals", "conferences", 
    "patents", "research publications"
]

# Patterns to recognize publisher/index
PUBLISHER_PATTERNS = [
    re.compile(r"\bIEEE\b", re.IGNORECASE),
    re.compile(r"\bSpringer\b", re.IGNORECASE),
    re.compile(r"\bElsevier\b", re.IGNORECASE),
    re.compile(r"\bScopus\b", re.IGNORECASE),
    re.compile(r"\bSCI\b", re.IGNORECASE),
    re.compile(r"\bWeb\s+of\s+Science\b", re.IGNORECASE),
    re.compile(r"\bDOI\b", re.IGNORECASE),
    re.compile(r"\bJournal\b", re.IGNORECASE),
    re.compile(r"\bConference\b", re.IGNORECASE),
    re.compile(r"\bTransactions\b", re.IGNORECASE),
    re.compile(r"\bLetters\b", re.IGNORECASE),
    re.compile(r"\bProceedings\b", re.IGNORECASE)
]

def extract_publications(text: str, publication_lines: list = None) -> tuple:
    """
    Extract publication entries and calculate publication_count.
    Accepts publication_lines (pre-classified section content).
    Returns: (list of publication dicts, publication_count, invalid_removed_count, invalid_reasons)
    """
    invalid_count = 0
    invalid_reasons = []
    
    if publication_lines is not None:
        pub_section = [line.strip() for line in publication_lines if line.strip()]
    else:
        lines = text.split("\n")
        pub_section = []
        in_pub = False
        
        for line in lines:
            clean_line = line.strip().lower()
            cleaned_header = clean_header_text(clean_line)
            if any(cleaned_header == header for header in PUBLICATION_HEADERS):
                in_pub = True
                continue
                
            if in_pub:
                if is_section_header(line) and cleaned_header and (
                    "experience" in cleaned_header or 
                    "education" in cleaned_header or 
                    "project" in cleaned_header or 
                    "skill" in cleaned_header or
                    "certif" in cleaned_header or
                    "activity" in cleaned_header or
                    "guidance" in cleaned_header or
                    "declaration" in cleaned_header
                ):
                    break
                if line.strip():
                    pub_section.append(line.strip())
                    
        # Fallback to lines containing publisher terms
        if not pub_section:
            for line in lines:
                if any(pat.search(line) for pat in PUBLISHER_PATTERNS):
                    pub_section.append(line.strip())
                    
    publications_list = []
    
    for entry in pub_section:
        if len(entry.strip()) < 15:
            continue
            
        # Check for obvious non-publication noise (e.g. editorial board, committee, memberships, review roles)
        non_pub_keywords = [
            "reviewer", "editorial board", "committee", "board of studies", "session chair",
            "workshop coordinator", "member acm", "orcid id", "google scholar", "member ieee"
        ]
        if any(kw in entry.lower() for kw in non_pub_keywords):
            invalid_count += 1
            invalid_reasons.append(f"Rejected non-publication line: '{entry[:40]}...'")
            continue
            
        cleaned_entry = re.sub(r"^\[\d+\]\s*", "", entry)
        cleaned_entry = re.sub(r"^\d+\.\s*", "", cleaned_entry)
        cleaned_entry = re.sub(r"^[^a-zA-Z0-9\"']+", "", cleaned_entry).strip()
        
        # Title Extraction Logic
        title = ""
        quote_match = re.search(r"[\"']([^\"']{10,})[\"']", cleaned_entry)
        if quote_match:
            title = quote_match.group(1).strip()
        else:
            parts = re.split(r"\.\s+|\b,\s+|\b;\s+", cleaned_entry)
            candidates = []
            for p in parts:
                p_clean = p.strip()
                if len(p_clean) > 20 and not any(pat.search(p_clean) for pat in PUBLISHER_PATTERNS) and not re.search(r"\b(19\d{2}|20\d{2})\b", p_clean):
                    candidates.append(p_clean)
            if candidates:
                title = max(candidates, key=len)
            else:
                first_parts = [p.strip() for p in parts if len(p.strip()) > 15]
                title = first_parts[0] if first_parts else cleaned_entry
                
        # Clean title of any surrounding punctuation
        title = re.sub(r"^[,\.\s\-:\"]+", "", title)
        title = re.sub(r"[,\.\s\-:\"]+$", "", title).strip()
        
        if len(title) > 200:
            title = title[:200] + "..."
            
        # Reject experience record if title length < 5 characters
        if len(title) < 5:
            invalid_count += 1
            invalid_reasons.append(f"Title '{title}' length < 5 characters")
            continue
            
        # Extract year
        year_match = re.search(r"\b(19\d{2}|20\d{2})\b", cleaned_entry)
        year = year_match.group(1) if year_match else ""
        
        # Determine publisher/indexing
        journal_conference = ""
        for pat in PUBLISHER_PATTERNS:
            if pat.search(cleaned_entry):
                journal_conference = pat.pattern.replace(r"\b", "").replace(r"\s+", " ").strip().title()
                break
                
        # Accept only if we have a title AND at least one of: Year, Journal, Conference
        if not year and not journal_conference:
            if any(w in cleaned_entry.lower() for w in ["journal", "conference", "transactions", "symposium", "workshop", "proceedings"]):
                journal_conference = "Academic Publication"
            else:
                invalid_count += 1
                invalid_reasons.append(f"Rejected publication missing both Year and Journal/Conference: '{entry[:40]}...'")
                continue
                
        publications_list.append({
            "title": title,
            "journal_conference": journal_conference or "Academic Publication",
            "year": year or "N/A"
        })
        
    return publications_list, len(publications_list), invalid_count, invalid_reasons
