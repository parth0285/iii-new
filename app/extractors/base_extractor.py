import re
import spacy
import phonenumbers
import logging

logger = logging.getLogger("parser")

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except Exception as e:
    logger.warning(f"Could not load spaCy en_core_web_sm. Fallback to basic regex. Error: {e}")
    nlp = None

# Regex patterns
EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
LINKEDIN_REGEX = re.compile(r"linkedin\.com/in/[a-zA-Z0-9\-_/]+")
GITHUB_REGEX = re.compile(r"github\.com/[a-zA-Z0-9\-_]+")
PHONE_REGEX = re.compile(r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}")

# Section headers for structural extraction
SKILLS_HEADERS = ["skills", "technical skills", "key skills", "expertise", "core competencies", "skills & expertise", "professional skills"]

def extract_name(text: str, personal_info_lines: list = None) -> str:
    """
    Extract candidate name using a scoring system.
    Prioritize text near email/phone block, large/centered title, and explicit labels.
    Reject noise (ADDRESS, CURRICULUM VITAE, RESUME, B.Tech, Professor, cities, country).
    If confidence score < 0.8, return None (or empty string/null).
    """
    if personal_info_lines is None:
        # Default fallback to first 15 lines of text
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        personal_info_lines = lines[:15]
        
    if not personal_info_lines:
        return ""

    # Filter out empty lines
    candidate_lines = [l.strip() for l in personal_info_lines if l.strip()]
    if not candidate_lines:
        return ""
        
    # Validation / Reject list (case-insensitive)
    reject_keywords = [
        "address", "curriculum vitae", "resume", "b.tech", "professor", "assistant professor",
        "associate professor", "department", "iit", "nit", "university", "institute", "school",
        "india", "tiruchirappalli", "dhanbad", "allahabad", "bangalore", "delhi", "mumbai",
        "phone", "email", "mobile", "e-mail", "page", "curriculum", "vitae", "resume", "biodata",
        "post", "subject", "date", "dr.", "prof.", "mr.", "ms.", "researcher", "lecturer",
        "college", "father", "mother", "spouse", "husband", "referee", "reference", "gender", 
        "nationality", "religion", "status", "languages", "qualification", "qualifications", 
        "course", "board", "marks", "percentage", "designation"
    ]
    
    # We will score each line as a potential name candidate
    scored_candidates = []
    
    # Find indices of email/phone lines to check proximity
    email_phone_indices = []
    email_address = ""
    for idx, line in enumerate(candidate_lines):
        line_lower = line.lower()
        if "@" in line:
            email_phone_indices.append(idx)
            # Try to grab email prefix
            email_match = EMAIL_REGEX.search(line)
            if email_match:
                email_address = email_match.group(0)
        elif any(c.isdigit() for c in line if c != ' '):
            email_phone_indices.append(idx)
            
    for idx, line in enumerate(candidate_lines):
        # Add space after period if followed by a letter (e.g. N.Suresh -> N. Suresh)
        line_clean = re.sub(r'([A-Za-z])\.(?=[A-Za-z])', r'\1. ', line.strip())
        line_clean = re.sub(r'\s+', ' ', line_clean)
        line_lower = line_clean.lower()
        
        # Candidate name should be short (typically 2-4 words, 3 to 40 chars)
        words = line_clean.split()
        if len(words) < 2 or len(words) > 5 or len(line_clean) < 3 or len(line_clean) > 40:
            continue
            
        # Reject if it contains symbols like @, /, \, http, or digits
        if "@" in line_clean or "http" in line_lower or "/" in line_clean or any(c.isdigit() for c in line_clean):
            continue
            
        # Reject if the entire line or any word matches reject keywords exactly
        words_clean = [re.sub(r"[^\w]", "", w.lower()) for w in words]
        is_rejected = False
        for kw in reject_keywords:
            # Exact word match
            if kw in words_clean or line_lower == kw:
                is_rejected = True
                break
            # Substring matches for key CV headers/locations
            if kw in ["curriculum vitae", "resume", "address", "tiruchirappalli", "india", "dhanbad", "allahabad", "bangalore", "college", "father", "mother", "reference", "referee"] and kw in line_lower:
                is_rejected = True
                break
                
        if is_rejected:
            continue
            
        # Reject if previous line contains family relation/referee keywords (prevent father's name, etc.)
        if idx > 0:
            prev_line_lower = candidate_lines[idx - 1].lower()
            if any(term in prev_line_lower for term in ["father", "mother", "spouse", "husband", "referee", "reference", "declaration"]):
                continue
            
        # Base score
        score = 0.0
        candidate_name = line_clean
        
        # Rule 3: Explicit labels (allow digits/bullets prefix and colon fallback to next line)
        label_match = re.match(r'^(?:\d+\.|\-|\*|\u2022)?\s*(?:name|candidate\s+name|curriculum\s+vitae\s+of)\s*[:\-]?\s*(.*)', line_clean, re.IGNORECASE)
        if label_match:
            val = label_match.group(1).strip()
            if not val and idx + 1 < len(candidate_lines):
                val = candidate_lines[idx + 1].strip()
            if val:
                candidate_name = val
                score += 0.8
                # Clean up academic titles
                candidate_name = re.sub(r'^(?:prof\.?|dr\.?|mr\.?|ms\.?|mrs\.?)\s*', '', candidate_name, flags=re.IGNORECASE)
        else:
            # Academic title indicator
            title_match = re.match(r'^(?:prof\.?|dr\.?|mr\.?|ms\.?|mrs\.?)\s*(.*)', line_clean, re.IGNORECASE)
            if title_match:
                candidate_name = title_match.group(1).strip()
                score += 0.5
                
        # Clean academic degrees/memberships/credentials from name
        candidate_name = re.sub(r'\b(?:B\.?\s*E\.?|M\.?\s*E\.?|M\.?\s*Tech\.?|B\.?\s*Tech\.?|Ph\.?\s*D\.?|MISTE|FIE|IEEE|C\.?\s*Eng)\b.*', '', candidate_name, flags=re.IGNORECASE).strip()
        candidate_name = re.sub(r'[\(\),\.\-\s:]+$', '', candidate_name).strip()
                
        # Skip if name became empty or too short
        if len(candidate_name.split()) < 2:
            continue
            
        # Proximity to email/phone block
        if email_phone_indices:
            min_dist = min(abs(idx - ep_idx) for ep_idx in email_phone_indices)
            if min_dist <= 3:
                score += 0.3
                
        # Large centered title / Header position
        if idx == 0:
            score += 0.3
        elif line_clean.isupper():
            score += 0.3
            
        # Matches email prefix
        if email_address:
            email_prefix = email_address.split("@")[0].lower()
            name_parts = [p.lower() for p in candidate_name.split()]
            if any(p in email_prefix for p in name_parts if len(p) > 2):
                score += 0.4
                
        # spaCy NER Person entity match
        if nlp:
            doc = nlp(candidate_name)
            for ent in doc.ents:
                if ent.label_ == "PERSON":
                    score += 0.4
                    break
                    
        if score > 0.0:
            scored_candidates.append((candidate_name, score))
            
    if not scored_candidates:
        return ""
        
    scored_candidates.sort(key=lambda x: x[1], reverse=True)
    best_candidate, best_score = scored_candidates[0]
    
    if best_score < 0.8:
        logger.info(f"Best name candidate '{best_candidate}' score {best_score} below 0.8. Returning empty.")
        return ""
        
    # Final cleanup
    best_candidate = re.sub(r"^[,\.\s\-:\"]+", "", best_candidate)
    best_candidate = re.sub(r"[,\.\s\-:\"]+$", "", best_candidate).strip()
    
    final_lower = best_candidate.lower()
    for reject_term in ["address", "curriculum vitae", "resume", "b.tech", "tiruchirappalli", "india"]:
        if final_lower == reject_term:
            logger.info(f"Name candidate '{best_candidate}' rejected in post-processing.")
            return ""
            
    return best_candidate

def extract_email(text: str) -> str:
    """Find email address in the text."""
    match = EMAIL_REGEX.search(text)
    return match.group(0) if match else ""

def extract_phone(text: str) -> str:
    """Find and validate phone number in the text using phonenumbers."""
    # Find candidate phone numbers using regex
    matches = PHONE_REGEX.findall(text)
    for match in matches:
        # Clean spacing/formatting
        cleaned = re.sub(r"[^\d+]", "", match)
        if len(cleaned) < 8:
            continue
        try:
            # Let's try parsing as standard or with local fallback (IN / US)
            # Default to India if not specified, since user-prompt mentions Indian universities (NSS, NCC, B.Tech)
            parsed = phonenumbers.parse(match, "IN")
            if phonenumbers.is_valid_number(parsed):
                return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
        except Exception:
            pass
            
    # If phonenumbers validation fails, return first matched string stripped
    return matches[0].strip() if matches else ""

def extract_location(text: str) -> str:
    """Extract location (City, State/Country) using spaCy GPE/LOC tag or regex."""
    if nlp:
        doc = nlp("\n".join(text.split("\n")[:15]))  # Check first 15 lines
        gpe_entities = []
        for ent in doc.ents:
            if ent.label_ in ["GPE", "LOC"]:
                # Filter out obvious names/noise
                clean_loc = ent.text.strip().replace("\n", " ")
                if len(clean_loc) > 2:
                    gpe_entities.append(clean_loc)
        if gpe_entities:
            # Return unique combined locations
            return ", ".join(list(dict.fromkeys(gpe_entities))[:2])
            
    # Fallback to regex pattern for "City, State" or "City, Country"
    lines = text.split("\n")[:15]
    for line in lines:
        match = re.search(r"([A-Z][a-zA-Z\s]+),\s*([A-Z][a-zA-Z\s]+)", line)
        if match:
            # Avoid matching emails, headers, etc.
            if "@" not in line and "http" not in line.lower() and "curriculum" not in line.lower():
                return match.group(0).strip()
                
    return ""

def extract_linkedin(text: str) -> str:
    """Extract LinkedIn profile link."""
    match = LINKEDIN_REGEX.search(text)
    if match:
        val = match.group(0)
        if not val.startswith("http"):
            val = "https://" + val
        return val
    return ""

def extract_github(text: str) -> str:
    """Extract GitHub profile link."""
    match = GITHUB_REGEX.search(text)
    if match:
        val = match.group(0)
        if not val.startswith("http"):
            val = "https://" + val
        return val
    return ""

def extract_skills(text: str) -> list:
    """Extract skills using predefined skills checklist and sections."""
    # List of common tech, software engineering, and academic skills
    skills_checklist = {
        "python", "java", "c++", "c#", "javascript", "typescript", "html", "css", "sql", "nosql",
        "react", "angular", "vue", "node.js", "django", "flask", "fastapi", "spring boot",
        "machine learning", "deep learning", "artificial intelligence", "nlp", "computer vision",
        "data science", "data analysis", "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch",
        "git", "docker", "kubernetes", "aws", "gcp", "azure", "linux", "unix", "devops",
        "cyber security", "computer networks", "operating systems", "database management",
        "teaching", "curriculum design", "research methodology", "academic writing",
        "project management", "latex", "matlab", "r programming", "tableau", "powerbi",
        "c", "rust", "go", "scala", "hadoop", "spark", "hive", "mongodb", "mysql", "postgresql",
        "oracle", "cloud computing", "iot", "internet of things", "blockchain", "software engineering",
        "agile", "scrum", "microservices", "rest api", "graphql", "selenium", "jenkins", "ansible",
        "tableau", "statistical analysis", "data visualization", "mentoring", "classroom management",
        "curriculum development", "pedagogy"
    }
    
    found_skills = set()
    
    # 1. Direct string matching (case-insensitive, whole word boundary)
    lower_text = text.lower()
    for skill in skills_checklist:
        # Match word boundaries to prevent matching sub-words (e.g. 'c' in 'cat')
        pattern = r"\b" + re.escape(skill) + r"\b"
        # Special case for c++ and node.js which contain non-word characters
        if "++" in skill or "." in skill or "#" in skill:
            pattern = re.escape(skill)
        if re.search(pattern, lower_text):
            found_skills.add(skill.title() if skill not in ["c++", "node.js", "rest api", "html", "css", "sql", "nosql", "nlp", "gcp", "aws", "iot", "api"] else skill.upper() if skill in ["html", "css", "sql", "nosql", "nlp", "gcp", "aws", "iot", "api"] else skill)

    # 2. Section-based parsing (extracting words from "Skills" section)
    lines = text.split("\n")
    skills_section_found = False
    skills_section_lines = []
    
    for i, line in enumerate(lines):
        clean_line = line.strip().lower()
        # Remove trailing colons/spaces
        clean_line_header = re.sub(r"[:\s]+$", "", clean_line)
        if any(clean_line_header == header for header in SKILLS_HEADERS):
            skills_section_found = True
            continue
            
        if skills_section_found:
            # Stop if we hit a new section header
            if clean_line_header and len(clean_line_header) < 30 and (
                "experience" in clean_line_header or 
                "education" in clean_line_header or 
                "publication" in clean_line_header or 
                "project" in clean_line_header or 
                "certif" in clean_line_header or
                "interest" in clean_line_header or
                "declaration" in clean_line_header
            ):
                break
            if line.strip():
                skills_section_lines.append(line.strip())
                
    # Parse the text from skills section (comma-separated, bulleted)
    for line in skills_section_lines:
        # Split by commas, semicolons, bullets or pipes
        tokens = re.split(r"[,;•|]|\s-\s", line)
        for token in tokens:
            t = token.strip()
            # If token is short (1-4 words) and contains alphabetic characters
            if t and len(t.split()) <= 4 and re.search(r"[a-zA-Z]", t):
                # Clean bullet characters
                t_clean = re.sub(r"^[^a-zA-Z0-9]+", "", t).strip()
                if t_clean and len(t_clean) > 1:
                    found_skills.add(t_clean)
                    
    return sorted(list(found_skills))
