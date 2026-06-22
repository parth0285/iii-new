import re

def is_section_header(line_str: str) -> bool:
    """Determine if a line is likely a section header based on layout and punctuation."""
    l_strip = line_str.strip()
    if not l_strip:
        return False
    # Headers do not end with a period, colon, or comma
    if l_strip.endswith(('.', ',', ';')):
        return False
    # Headers do not start with list bullets
    if l_strip.startswith(('▪', '•', '-', '*', 'o ', '+', '1.', '2.', '3.', '', 'o', '▪', '•')):
        if not re.match(r'^\d+\.\s+[A-Za-z]', l_strip):
            return False
    # Reject if too few alphanumeric characters
    cleaned = re.sub(r'[^a-zA-Z0-9]', '', l_strip)
    if len(cleaned) < 3:
        return False
    # Headers are short
    if len(l_strip) > 40:
        return False
    return True

def clean_header_text(line_str: str) -> str:
    """Clean numbering prefixes like II. or 3. and punctuation from headers."""
    t = line_str.lower().strip()
    # Remove Roman numeral prefixes: e.g. "ii.", "iii.", "ix."
    t = re.sub(r"^[ivx]+\.\s*", "", t)
    # Remove digit prefixes: e.g. "1.", "2.3."
    t = re.sub(r"^[\d\.]+\s*", "", t)
    # Remove any non-alphanumeric prefix
    t = re.sub(r"^[^a-z0-9]+", "", t)
    # Remove trailing colons/spaces
    t = re.sub(r"[:\s]+$", "", t)
    return t.strip()

def preprocess_text_dates(text: str) -> str:
    """Preprocess text to merge date ranges split by newlines (e.g. wrapped table cells)."""
    # Merge dashes/ranges split across newlines
    text_clean = re.sub(r"([-—–])\s*\n\s*", r"\1 ", text)
    
    # Merge months split from years across newlines
    text_clean = re.sub(
        r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d{1,2})(?:\s+\d{1,2}(?:st|nd|rd|th)?)?\s*,\s*\n\s*(\d{4})\b", 
        r"\1, \2", 
        text_clean, 
        flags=re.IGNORECASE
    )
    return text_clean
