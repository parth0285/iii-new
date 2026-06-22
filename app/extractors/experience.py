import re
import datetime
import dateparser
import logging

logger = logging.getLogger("parser")

# Academic/Teaching Designation keywords
TEACHING_ROLES = [
    r"\bassistant\s+professor\b",
    r"\bassociate\s+professor\b",
    r"\bprofessor\b",
    r"\blecturer\b",
    r"\bvisiting\s+faculty\b",
    r"\bvisiting\s+professor\b",
    r"\bhead\s+of\s+department\b",
    r"\bhod\b",
    r"\bdean\b",
    r"\bacacademic\s+coordinator\b",
    r"\bteaching\s+assistant\b",
    r"\badjunct\s+faculty\b",
    r"\badjunct\s+professor\b"
]

ALL_ROLES = TEACHING_ROLES + [
    r"\bresearch\s+scientist\b",
    r"\bpostdoctoral\s+fellow\b",
    r"\bscientist\b",
    r"\bconsultant\b",
    r"\bproject\s+manager\b",
    r"\bengineer\b",
    r"\bdeveloper\b",
    r"\bmanager\b",
    r"\banalyst\b",
    r"\bresearcher\b",
    r"\blead\b"
]

EXPERIENCE_HEADERS = [
    "experience", "work experience", "professional experience", 
    "employment history", "teaching experience", "work history", "employment",
    "present employment", "past experiences", "employment profile", "current designation"
]

# Robust Date Pattern matching days, months, suffixes, and years
DATE_PATTERN = r"(?:(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d{1,2})(?:\s+\d{1,2}(?:st|nd|rd|th)?)?(?:\s*,\s*|\s+)?\d{4}|\b\d{4}\b)"

DATE_RANGE_REGEX = re.compile(
    r"\b(" + DATE_PATTERN + r")\s*(?:to|till|[-—–])\s*(" + DATE_PATTERN + r"|present|current|till\s*date|now|ongoing)\b",
    re.IGNORECASE
)

from app.extractors.utils import is_section_header, clean_header_text, preprocess_text_dates

def validate_date(date_str: str) -> bool:
    """Validate standard date formats and reject phone numbers, ISSN, DOI, page numbers."""
    s = date_str.strip()
    # Reject ISSN / ORCID patterns (e.g. 0000-0002-7418 or 1006-8341)
    if re.match(r'^\d{4}-\d{4}$', s) or re.match(r'^\d{4}-\d{4}-\d{4}-[\dX]{4}$', s):
        return False
    # Reject phone numbers (10+ digits or spaced numbers like 91 1332 285743)
    digits_only = re.sub(r'\D', '', s)
    if len(digits_only) >= 9:
        return False
        
    # Accept:
    # 1. YYYY
    if re.match(r'^\b(19\d{2}|20\d{2})\b$', s):
        return True
    # 2. MMM YYYY / Month YYYY
    months = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    if re.match(r'^' + months + r'\s+(19\d{2}|20\d{2})$', s, re.IGNORECASE):
        return True
    # 3. DD/MM/YYYY or DD-MM-YYYY or MM/YYYY or MM-YYYY
    if re.match(r'^\d{1,2}[/\-]\d{1,2}[/\-](19\d{2}|20\d{2})$', s):
        return True
    if re.match(r'^\d{1,2}[/\-](19\d{2}|20\d{2})$', s):
        return True
    # 4. Month YYYY with commas (e.g. July, 2001)
    if re.match(r'^' + months + r'\s*,\s*(19\d{2}|20\d{2})$', s, re.IGNORECASE):
        return True
    # 5. Month DD, YYYY or DD Month YYYY (e.g. December 26, 2023 or 26 December 2023)
    if re.match(r'^' + months + r'\s+\d{1,2}\s*,\s*(19\d{2}|20\d{2})$', s, re.IGNORECASE):
        return True
    if re.match(r'^' + months + r'\s+\d{1,2}\s+(19\d{2}|20\d{2})$', s, re.IGNORECASE):
        return True
    if re.match(r'^\d{1,2}\s+' + months + r'\s+(19\d{2}|20\d{2})$', s, re.IGNORECASE):
        return True
        
    return False

def validate_end_date(date_str: str) -> bool:
    s = date_str.strip().lower()
    if any(p in s for p in ["present", "current", "till date", "now", "ongoing"]):
        return True
    return validate_date(date_str)

def is_teaching_role(designation: str) -> bool:
    """Check if the designation represents a teaching or academic faculty role."""
    des_lower = designation.lower()
    for role in TEACHING_ROLES:
        if re.search(role, des_lower):
            return True
    return False

def parse_date_string(date_str: str) -> datetime.date:
    """Parse a date string using dateparser, defaulting to today if present/current."""
    date_str_clean = date_str.strip().lower()
    if any(p in date_str_clean for p in ["present", "current", "till date", "now", "ongoing"]):
        return datetime.date.today()
        
    try:
        dt = dateparser.parse(date_str_clean)
        if dt:
            return dt.date()
    except Exception as e:
        logger.warning(f"Failed to parse date string '{date_str}': {e}")
        
    year_match = re.search(r"\b(19\d{2}|20\d{2})\b", date_str)
    if year_match:
        return datetime.date(int(year_match.group(1)), 1, 1)
        
    return None

def merge_intervals(intervals: list) -> float:
    """Merge list of date intervals and compute total duration in years without double-counting."""
    if not intervals:
        return 0.0
        
    valid_intervals = []
    for start, end in intervals:
        if start and end:
            if start > end:
                start, end = end, start
            valid_intervals.append((start, end))
            
    if not valid_intervals:
        return 0.0
        
    valid_intervals.sort(key=lambda x: x[0])
    
    merged = [valid_intervals[0]]
    for current in valid_intervals[1:]:
        prev_start, prev_end = merged[-1]
        curr_start, curr_end = current
        
        if curr_start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, curr_end))
        else:
            merged.append(current)
            
    total_days = 0
    for start, end in merged:
        total_days += (end - start).days
        
    years = total_days / 365.25
    return round(years, 1)

def extract_experience(text: str, experience_lines: list = None) -> tuple:
    """
    Parse experience entries and calculate experience metrics.
    Accepts experience_lines (pre-classified section content).
    Returns: (experience_list, total_years, teaching_years, invalid_records_removed_count, invalid_reasons)
    """
    invalid_count = 0
    invalid_reasons = []
    
    # 1. Segment/clean the experience lines
    if experience_lines is not None:
        exp_section = [line.strip() for line in experience_lines if line.strip()]
    else:
        preprocessed_text = preprocess_text_dates(text)
        lines = preprocessed_text.split("\n")
        exp_section = []
        in_exp = False
        
        for line in lines:
            clean_line = line.strip().lower()
            cleaned_header = clean_header_text(clean_line)
            
            if any(cleaned_header == header for header in EXPERIENCE_HEADERS):
                in_exp = True
                continue
                
            if in_exp:
                if is_section_header(line) and cleaned_header and (
                    "education" in cleaned_header or 
                    "publication" in cleaned_header or 
                    "project" in cleaned_header or 
                    "skill" in cleaned_header or
                    "certif" in cleaned_header or
                    "activity" in cleaned_header or
                    "guidance" in cleaned_header or
                    "declaration" in cleaned_header
                ):
                    if any(cleaned_header == h for h in EXPERIENCE_HEADERS):
                        continue
                    break
                if line.strip():
                    exp_section.append(line.strip())
                    
        # Fallback
        if not exp_section:
            for line in lines:
                if DATE_RANGE_REGEX.search(line):
                    exp_section.append(line.strip())
                    
    experience_list = []
    total_intervals = []
    teaching_intervals = []
    
    # 2. Parse and validate job experience entries
    for i, line in enumerate(exp_section):
        # Exclude lines containing non-job academic details
        reject_keywords = [
            "orcid", "google scholar", "research interest", "publication", "conference", 
            "workshop", "journal", "isbn", "issn", "doi", "member", "reviewer", 
            "committee", "editorial board"
        ]
        if any(kw in line.lower() for kw in reject_keywords):
            invalid_count += 1
            invalid_reasons.append(f"Line containing academic non-job term rejected: '{line[:40]}...'")
            continue
            
        date_match = DATE_RANGE_REGEX.search(line)
        if date_match:
            start_str, end_str = date_match.group(1), date_match.group(2)
            
            # Strict Date Validation
            if not validate_date(start_str):
                invalid_count += 1
                invalid_reasons.append(f"Invalid start date '{start_str}' in line: '{line[:40]}...'")
                continue
                
            if not validate_end_date(end_str):
                invalid_count += 1
                invalid_reasons.append(f"Invalid end date '{end_str}' in line: '{line[:40]}...'")
                continue
                
            start_date = parse_date_string(start_str)
            end_date = parse_date_string(end_str)
            
            # Determine if we should prepend previous lines for context
            context_lines = []
            if not (line.startswith(('▪', '•', '-', '*')) or re.match(r'^\d+\.\s', line)):
                for k in range(i - 1, max(-1, i - 3), -1):
                    prev_line = exp_section[k].strip()
                    if DATE_RANGE_REGEX.search(prev_line) or prev_line.startswith(('▪', '•', '-', '*')) or re.match(r'^\d+\.\s', prev_line):
                        break
                    context_lines.insert(0, prev_line)
            
            if context_lines:
                full_entry_text = " ".join(context_lines) + " " + line
            else:
                full_entry_text = line
            
            # Remove date range to parse role description
            role_text_raw = DATE_RANGE_REGEX.sub("", full_entry_text).strip()
            
            # Clean for designation search
            role_text_clean = re.sub(r"[\(\),\-:\t•|]", " ", role_text_raw)
            role_text_clean = re.sub(r"\s+", " ", role_text_clean).strip()
            
            designation = ""
            organization = ""
            
            # Designation detection using clean text
            for role_pat in ALL_ROLES:
                role_match = re.search(role_pat, role_text_clean, re.IGNORECASE)
                if role_match:
                    designation = role_match.group(0).title()
                    break
                    
            # Contextual scan upwards for designation
            if not designation or len(role_text_clean) < 5:
                scan_limit = max(0, i - 4)
                for k in range(i - 1, scan_limit - 1, -1):
                    prev_line = exp_section[k].strip()
                    # Skip if previous line has reject keywords
                    if any(kw in prev_line.lower() for kw in reject_keywords):
                        continue
                    for role_pat in ALL_ROLES:
                        role_match = re.search(role_pat, prev_line, re.IGNORECASE)
                        if role_match:
                            designation = role_match.group(0).title()
                            # Try to extract organization from prev_line
                            org_match = re.search(r"\b(at|in|of|for)\s+([A-Za-z\s0-9&,]+)\b", prev_line, re.IGNORECASE)
                            if org_match:
                                organization = org_match.group(2).strip()
                            break
                    if designation:
                        break
                        
            # Accept only records that contain a valid Designation
            if not designation:
                invalid_count += 1
                invalid_reasons.append(f"No valid designation found in line: '{line[:40]}...'")
                continue
                
            # Organization detection using raw text (preserving commas)
            if not organization:
                role_text_for_org = re.sub(r"\s+", " ", role_text_raw).strip()
                org_match = re.search(r"\bat\s+([A-Za-z0-9\s&,]+)", role_text_for_org, re.IGNORECASE)
                if org_match:
                    organization = org_match.group(1).strip()
                else:
                    parts = re.split(r",|\bat\b|\bin\b", role_text_for_org, re.IGNORECASE)
                    parts = [p.strip() for p in parts if p.strip()]
                    best_part = ""
                    # Prioritize parts representing actual academic institutions
                    for p in parts:
                        p_lower = p.lower()
                        if any(term in p_lower for term in ["iit", "nit", "university", "institute", "college", "school"]):
                            best_part = p
                            break
                    if not best_part:
                        for p in parts:
                            p_lower = p.lower()
                            if "dept" in p_lower or "department" in p_lower:
                                best_part = p
                                break
                    if best_part:
                        organization = best_part
                    elif len(parts) > 1:
                        organization = parts[1].strip()
                    else:
                        # Contextual scan upwards for organization
                        scan_limit = max(0, i - 4)
                        for k in range(i - 1, scan_limit - 1, -1):
                            prev_line = exp_section[k].strip()
                            if any(term in prev_line.lower() for term in ["dept", "iit", "college", "university", "institute", "school", "ltd", "corp", "inc"]):
                                organization = prev_line
                                break
                                
            # Clean designation keywords from organization if accidentally captured
            if organization:
                for role_pat in ALL_ROLES:
                    organization = re.sub(role_pat, "", organization, flags=re.IGNORECASE).strip()
                # Clean up leading/trailing punctuation and prepositions
                organization = re.sub(r"^[,\.\s\-:\"]+", "", organization)
                organization = re.sub(r"[,\.\s\-:\"]+$", "", organization).strip()
                organization = re.sub(r"\b(from|to|in|at|on|of|and|for)$", "", organization, flags=re.IGNORECASE).strip()
                organization = re.sub(r"^[,\.\s\-:\"]+", "", organization)
                organization = re.sub(r"[,\.\s\-:\"]+$", "", organization).strip()
                                
            # Post-Processing Validation
            
            # Reject experience record if designation length > 120 characters
            if len(designation) > 120:
                invalid_count += 1
                invalid_reasons.append(f"Designation '{designation[:40]}...' length > 120 characters")
                continue
                
            # Reject experience record if organization == "Unknown Organization"
            if not organization or organization == "Unknown Organization" or len(organization.strip()) < 3:
                invalid_count += 1
                invalid_reasons.append(f"Rejected experience due to Unknown/missing Organization")
                continue
                
            # Reject experience record if organization contains publication keywords
            pub_kws = ["journal", "publisher", "conference", "proceeding", "transaction", "volume", "issue", "doi", "issn", "isbn", "page", "pp.", "editor"]
            if any(kw in organization.lower() for kw in pub_kws):
                invalid_count += 1
                invalid_reasons.append(f"Organization '{organization[:40]}...' contains publication keyword")
                continue
                
            # Reject experience record if start year < 1950 or > current year
            start_year = None
            if start_date:
                start_year = start_date.year
            else:
                year_match = re.search(r"\b(19\d{2}|20\d{2})\b", start_str)
                if year_match:
                    start_year = int(year_match.group(1))
            current_year = datetime.datetime.now().year
            if start_year and (start_year < 1950 or start_year > current_year):
                invalid_count += 1
                invalid_reasons.append(f"Start year {start_year} is out of bounds (1950-{current_year})")
                continue
                
            is_teaching = is_teaching_role(designation)
            
            if start_date and end_date:
                total_intervals.append((start_date, end_date))
                if is_teaching:
                    teaching_intervals.append((start_date, end_date))
                    
            experience_list.append({
                "designation": designation,
                "organization": organization,
                "start_date": start_str,
                "end_date": end_str,
                "is_teaching": is_teaching,
                "description": line
            })
            
    # Calculate merged experiences
    total_years = merge_intervals(total_intervals)
    teaching_years = merge_intervals(teaching_intervals)
    
    if len(experience_list) > 0 and total_years == 0.0:
        total_years = float(len(experience_list))
        teaching_jobs = [j for j in experience_list if j["is_teaching"]]
        teaching_years = float(len(teaching_jobs))
        
    return experience_list, total_years, teaching_years, invalid_count, invalid_reasons
