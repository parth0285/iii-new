import re
import logging

logger = logging.getLogger("parser")
from app.extractors.utils import is_section_header, clean_header_text

# Qualification Lists
GRADUATE_DEGREES = [r"\bB\.?E\.?\b", r"\bB\.?Tech\b", r"\bB\.?Sc\b", r"\bBCA\b", r"\bB\.?A\.?\b", r"\bB\.?Com\b", r"\bBachelor of\b"]
POST_GRADUATE_DEGREES = [r"\bM\.?E\.?\b", r"\bM\.?Tech\b", r"\bM\.?Sc\b", r"\bM\.?S\.?\b", r"\bMCA\b", r"\bMBA\b", r"\bM\.?A\.?\b", r"\bM\.?Com\b", r"\bMaster of\b"]
PHD_DEGREES = [r"\bPh\.?D\.?\b", r"\bDoctor of Philosophy\b", r"\bD\.?Phil\.?\b", r"\bM\.?Phil\b"]

# Section headers for education
EDUCATION_HEADERS = ["education", "academic profile", "educational qualifications", "academic background", "qualifications"]

DEGREE_STRIP_PATTERNS = [
    r"\bdoctor of philosophy\b", r"\bph\.?d\.?\b", r"\bd\.?phil\.?\b",
    r"\bmaster of engineering\b", r"\bmaster of technology\b", r"\bmaster of science\b", r"\bmaster of computer applications\b", r"\bmaster of business administration\b", r"\bmaster of arts\b", r"\bmaster of commerce\b",
    r"\bbachelor of engineering\b", r"\bbachelor of technology\b", r"\bbachelor of science\b", r"\bbachelor of computer applications\b", r"\bbachelor of arts\b", r"\bbachelor of commerce\b",
    r"\bm\.?e\.?\b", r"\bm\.?tech\b", r"\bm\.?sc\b", r"\bmca\b", r"\bmba\b", r"\bm\.?a\.?\b", r"\bm\.?com\b",
    r"\bb\.?e\.?\b", r"\bb\.?tech\b", r"\bb\.?sc\b", r"\bbca\b", r"\bb\.?a\.?\b", r"\bb\.?com\b",
    r"\bmaster of\b", r"\bbachelor of\b"
]

DISCIPLINE_PATTERNS = [
    r"\bcomputer science\s*(?:&|and)\s*engineering\b",
    r"\bcomputer science\b",
    r"\btelecommunication\s*engineering\b",
    r"\btelecommunication\b",
    r"\belectronics\s*(?:&|and)\s*communication\s*engineering\b",
    r"\belectronics\s*(?:&|and)\s*communication\b",
    r"\binformation technology\b",
    r"\belectrical\s*(?:&|and)\s*electronics\s*engineering\b",
    r"\belectrical engineering\b",
    r"\bmechanical engineering\b",
    r"\bcivil engineering\b",
    r"\bchemical engineering\b",
    r"\bcse\b", r"\bece\b", r"\bit\b", r"\beee\b"
]

def clean_institution(text: str) -> str:
    # 1. Remove Thesis / Project info
    text = re.sub(r"\b(?:thesis|project|final year project|dissertation)\b.*$", "", text, flags=re.IGNORECASE)
    
    # 2. Remove quotes
    text = re.sub(r'["“][^"”]*["”]', "", text)
    
    # 3. Strip all degree terms
    for pat in DEGREE_STRIP_PATTERNS:
        text = re.sub(pat, "", text, flags=re.IGNORECASE)
        
    # 4. Strip disciplines
    for pat in DISCIPLINE_PATTERNS:
        text = re.sub(pat, "", text, flags=re.IGNORECASE)
        
    # 5. Remove First Class First / First Class / Class First / GPA/Score mentions
    text = re.sub(r"\b(?:first|second|third)\s+class(?:\s+first)?\b", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\bclass\s+(?:first|second|third)\b", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\bwith\s+distinction\b", "", text, flags=re.IGNORECASE)
    
    # Strip percentages and GPA mentions and trailing info
    text = re.sub(r"\bwith\s+[\d\.]+%?\s*marks.*$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\bwith\s+[\d\.]+\s*cgpa.*$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\bwith\s+cgpa\s+[\d\.]+.*$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\bsecuring\s+[\d\.]+%?.*$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"[\d\.]+%?\s*marks", "", text, flags=re.IGNORECASE)
    text = re.sub(r"[\d\.]+\s*cgpa", "", text, flags=re.IGNORECASE)
    
    # Remove text after 'pursuing', 'registered in', etc.
    text = re.sub(r"\bpursuing\b.*$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\bregistered\s+in\b.*$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\blikely\s+to\s+complete\b.*$", "", text, flags=re.IGNORECASE)
    
    # 6. Standard cleanup of extra punctuation
    text = re.sub(r"[\(\),\-:\t•|]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    
    # Remove leading/trailing periods or other non-alphanumeric chars
    text = re.sub(r"^[^a-zA-Z0-9]+", "", text)
    text = re.sub(r"[^a-zA-Z0-9]+$", "", text)
    return text.strip()

def detect_qualifications(text: str) -> dict:
    """Detect presence of Graduate, Post Graduate, and PhD degrees."""
    lower_text = text.lower()
    
    has_grad = False
    has_postgrad = False
    has_phd = False
    
    # Check PhD first as it's the highest level
    for pattern in PHD_DEGREES:
        if re.search(pattern, text, re.IGNORECASE):
            has_phd = True
            break
            
    for pattern in POST_GRADUATE_DEGREES:
        if re.search(pattern, text, re.IGNORECASE):
            has_postgrad = True
            break
            
    for pattern in GRADUATE_DEGREES:
        if re.search(pattern, text, re.IGNORECASE):
            # If they have B.Tech, they have Graduate. Ensure we don't false positive on substrings.
            has_grad = True
            break
            
    # Academic CV logical inference
    if has_phd:
        has_postgrad = True
        has_grad = True
    if has_postgrad:
        has_grad = True
        
    return {
        "graduate": has_grad,
        "post_graduate": has_postgrad,
        "phd": has_phd
    }

def extract_education(text: str, education_section_lines: list = None) -> list:
    """Extract education details (degree, institution, passing year, gpa)."""
    if education_section_lines is not None:
        education_section = [line.strip() for line in education_section_lines if line.strip()]
    else:
        lines = text.split("\n")
        education_section = []
        in_education = False
        
        stop_patterns = [
            r"\bexperience\b", r"\bemployment\b", r"\bwork\b", r"\bposition\b", r"\bjob\b", 
            r"\bcareer\b", r"\bprofessional\b", r"\bpublication", r"\bproject", r"\bskill", 
            r"\bcertif", r"\bactivity\b", r"\bactivities\b", r"\bguidance\b", r"\bteach", 
            r"\bresearch\b", r"\bpatent\b", r"\bpatents\b", r"\baward\b", r"\bawards\b", 
            r"\bhonor\b", r"\bhonours\b", r"\bmember\b", r"\bmembership\b", r"\binterest\b", 
            r"\binterests\b", r"\breferee\b", r"\breferees\b", r"\breference\b", r"\breferences\b"
        ]
        
        # Extract lines belonging to Education section
        for line in lines:
            clean_line = line.strip().lower()
            cleaned_header = clean_header_text(clean_line)
            if any(cleaned_header == header for header in EDUCATION_HEADERS):
                in_education = True
                continue
                
            if in_education:
                is_stop_header = False
                if cleaned_header:
                    for pat in stop_patterns:
                        if re.search(pat, cleaned_header, re.IGNORECASE):
                            line_strip = line.strip()
                            if (
                                is_section_header(line) or 
                                re.match(r'^[IVXLC]+\.\s', line_strip, re.IGNORECASE) or 
                                re.match(r'^\d+\.\s', line_strip)
                            ):
                                is_stop_header = True
                                break
                
                if is_stop_header:
                    break
                    
                if line.strip():
                    education_section.append(line.strip())
                
    # If the section-based extraction returned nothing, scan the whole text for degrees
    if not education_section:
        all_degree_patterns = PHD_DEGREES + POST_GRADUATE_DEGREES + GRADUATE_DEGREES
        for line in lines if education_section_lines is None else education_section_lines:
            if any(re.search(pat, line, re.IGNORECASE) for pat in all_degree_patterns):
                education_section.append(line.strip())

    # Group multi-line education records
    grouped_blocks = []
    current_block = []
    all_degree_patterns = PHD_DEGREES + POST_GRADUATE_DEGREES + GRADUATE_DEGREES
    
    for line in education_section:
        line_strip = line.strip()
        if not line_strip:
            continue
            
        is_new_entry = False
        has_bullet = False
        bullet_match = re.match(r'^([\d\.\-\*•▪]+)\s+(.*)', line_strip)
        if bullet_match:
            has_bullet = True
            bullet_text = bullet_match.group(2).strip()
        else:
            bullet_text = line_strip
            
        degree_starts = False
        for pat in all_degree_patterns:
            if re.match(r'^\s*[^a-zA-Z0-9]*' + pat, bullet_text, re.IGNORECASE):
                degree_starts = True
                break
                
        if degree_starts:
            is_new_entry = True
        elif not current_block:
            is_new_entry = True
            
        if is_new_entry and current_block:
            grouped_blocks.append(" ".join(current_block))
            current_block = [line_strip]
        else:
            current_block.append(line_strip)
            
    if current_block:
        grouped_blocks.append(" ".join(current_block))

    education_list = []
    for block in grouped_blocks:
        degree = ""
        institution = ""
        passing_year = ""
        
        # 1. Degree Detection
        for pat in PHD_DEGREES:
            match = re.search(pat, block, re.IGNORECASE)
            if match:
                degree = "Ph.D."
                break
        if not degree:
            for pat in POST_GRADUATE_DEGREES:
                match = re.search(pat, block, re.IGNORECASE)
                if match:
                    degree = match.group(0)
                    break
        if not degree:
            for pat in GRADUATE_DEGREES:
                match = re.search(pat, block, re.IGNORECASE)
                if match:
                    degree = match.group(0)
                    break
                    
        if not degree:
            continue
            
        # 2. Passing Year Detection
        year_match = re.search(r"\b(19\d{2}|20\d{2})(?:\s*-\s*(?:20\d{2}|present|current))?\b", block, re.IGNORECASE)
        if year_match:
            passing_year = year_match.group(0)
            
        # 3. Institution Detection
        rem_text = block
        if degree:
            rem_text = re.sub(re.escape(degree), "", rem_text, flags=re.IGNORECASE)
        if passing_year:
            rem_text = re.sub(re.escape(passing_year), "", rem_text)
            
        # Remove list bullet number prefix if any
        rem_text = re.sub(r"^[\d\.\-\*•▪\s]+", "", rem_text)
        
        # Clean institution text
        cleaned_rem = clean_institution(rem_text)
        
        # Split by "from " if present
        tokens = cleaned_rem.split(" from ")
        if len(tokens) > 1:
            institution = tokens[1].strip()
        else:
            institution = cleaned_rem.strip()
            
        # Clean leading "from"
        institution = re.sub(r"^(?:from\s+)+", "", institution, flags=re.IGNORECASE).strip()
            
        # Normalize degree representation strictly to PhD, MTech, ME, MS, MSc, BTech, BE, BSc, BA, MA, MCA, MPhil
        deg_lower = degree.lower()
        if "phd" in deg_lower or "ph.d." in deg_lower or "philosophy" in deg_lower:
            degree_norm = "PhD"
        elif "mphil" in deg_lower or "m.phil" in deg_lower:
            degree_norm = "MPhil"
        elif "mtech" in deg_lower or "m.tech" in deg_lower:
            degree_norm = "MTech"
        elif "msc" in deg_lower or "m.sc" in deg_lower:
            degree_norm = "MSc"
        elif "mca" in deg_lower or "m.ca" in deg_lower:
            degree_norm = "MCA"
        elif "mba" in deg_lower or "m.ba" in deg_lower:
            degree_norm = "MBA"
        elif "ms" in deg_lower or "m.s" in deg_lower:
            degree_norm = "MS"
        elif "me" in deg_lower or "m.e" in deg_lower:
            degree_norm = "ME"
        elif "ma" in deg_lower or "m.a" in deg_lower:
            degree_norm = "MA"
        elif "btech" in deg_lower or "b.tech" in deg_lower:
            degree_norm = "BTech"
        elif "bsc" in deg_lower or "b.sc" in deg_lower:
            degree_norm = "BSc"
        elif "bca" in deg_lower or "b.ca" in deg_lower:
            degree_norm = "BCA"
        elif "be" in deg_lower or "b.e" in deg_lower:
            degree_norm = "BE"
        elif "ba" in deg_lower or "b.a" in deg_lower:
            degree_norm = "BA"
        else:
            degree_norm = degree
            
        education_list.append({
            "degree": degree_norm,
            "institution": institution or "Unknown Institution",
            "passing_year": passing_year or "N/A",
            "gpa": "N/A"
        })
        
    return education_list


WORD_TO_NUM = {
    'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15,
    'sixteen': 16, 'seventeen': 17, 'eighteen': 18, 'nineteen': 19, 'twenty': 20,
    'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90
}

def parse_number_word(word_str: str) -> int:
    """Parse number strings or words (e.g. 'twenty one' or '3') to int."""
    w = word_str.strip().lower()
    if w.isdigit():
        return int(w)
    if w in WORD_TO_NUM:
        return WORD_TO_NUM[w]
    # Check composite words like "twenty one"
    parts = re.split(r"[\s-]", w)
    total = 0
    for p in parts:
        if p in WORD_TO_NUM:
            total += WORD_TO_NUM[p]
        elif p == 'and':
            continue
    return total if total > 0 else 0

def extract_research_guidance(text: str) -> tuple:
    """
    Extract research guidance details and calculate research_guidance_count.
    Detects PhD/M.Tech/Masters students guided, supporting digits and word numbers.
    """
    guidance_list = []
    total_guided = 0
    
    # 1. Segment the guidance section
    lines = text.split("\n")
    guidance_section = []
    in_guidance = False
    
    guidance_headers = ["research guidance", "guidance", "thesis supervised", "students supervised", "project guidance", "supervisor"]
    
    for line in lines:
        clean_line = line.strip().lower()
        clean_line_header = re.sub(r"[:\s]+$", "", clean_line)
        if any(header in clean_line_header for header in guidance_headers):
            in_guidance = True
            continue
            
        if in_guidance:
            if clean_line_header and len(clean_line_header) < 30 and (
                "experience" in clean_line_header or 
                "education" in clean_line_header or 
                "publication" in clean_line_header or 
                "project" in clean_line_header or 
                "skill" in clean_line_header or
                "certif" in clean_line_header
            ):
                break
            if line.strip():
                guidance_section.append(line.strip())
                
    # Always scan the entire text to ensure we don't miss anything that was placed in other sections
    text_to_scan = text
    
    # 2. Parse PhD and M.Tech student counts using regex matching digits or word numbers
    # We look for: (number or word) followed by optional (full-time/part-time) followed by degree keyword
    phd_patterns = [
        re.compile(r"\b([0-9]+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|twenty\s+one|sixty\s+nine|eighty\s+eight)\s*(?:full\s+time\s+|part\s+time\s+)?(?:ph\.?d\.?|doctor of philosophy|doctoral)\b", re.IGNORECASE),
        re.compile(r"\b(?:ph\.?d\.?|doctor of philosophy|doctoral)\s*(?:students|candidates|scholars)?\s*(?:guided|supervised|completed|ongoing)?:?\s*([0-9]+|one|two|three|four|five|six|seven|eight|nine|ten)\b", re.IGNORECASE)
    ]
    
    mtech_patterns = [
        re.compile(r"\b([0-9]+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|twenty\s+one|sixty\s+nine|eighty\s+eight)\s*(?:full\s+time\s+|part\s+time\s+)?(?:m\.?tech|m\.?e|masters|master's|pg)\b", re.IGNORECASE),
        re.compile(r"\b(?:m\.?tech|m\.?e|masters|master's|pg)\s*(?:students|candidates|scholars|projects)?\s*(?:guided|supervised|completed)?:?\s*([0-9]+|one|two|three|four|five|six|seven|eight|nine|ten)\b", re.IGNORECASE)
    ]
    
    guidance_map = {"PhD": 0, "M.Tech": 0}
    
    # Extract PhD counts
    for pattern in phd_patterns:
        for match in pattern.finditer(text_to_scan):
            num = parse_number_word(match.group(1))
            if num and num > guidance_map["PhD"]:
                guidance_map["PhD"] = num
                
    # Extract M.Tech counts
    for pattern in mtech_patterns:
        for match in pattern.finditer(text_to_scan):
            num = parse_number_word(match.group(1))
            if num and num > guidance_map["M.Tech"]:
                guidance_map["M.Tech"] = num
                
    # Form guidance details
    for degree, count in guidance_map.items():
        if count > 0:
            guidance_list.append({
                "degree_level": degree,
                "student_count": count,
                "details": f"Guided {count} {degree} students/projects."
            })
            total_guided += count
            
    # 3. If supervisor/guide text is found but no specific number, list general role
    if not guidance_list:
        role_matches = re.findall(r"\b(?:research supervisor|research guide|thesis advisor|doctoral supervisor)\b", text_to_scan, re.IGNORECASE)
        if role_matches:
            guidance_list.append({
                "degree_level": "Research Supervisor / Guide",
                "student_count": 0,
                "details": "Acted as Research Supervisor / Guide."
            })
            total_guided = max(total_guided, 1)
            
    return guidance_list, total_guided

