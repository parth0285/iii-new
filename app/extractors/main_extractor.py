import logging
import json
from app.extractors.base_extractor import (
    extract_name, extract_email, extract_phone, extract_location, 
    extract_linkedin, extract_github, extract_skills
)
from app.extractors.academic import (
    detect_qualifications, extract_education, extract_research_guidance
)
from app.extractors.experience import extract_experience
from app.extractors.publications import extract_publications
from app.extractors.entity_rules import (
    extract_projects, extract_certifications, extract_languages, 
    extract_extracurriculars, extract_subject_expertise
)
from app.extractors.section_classifier import segment_cv_into_sections

logger = logging.getLogger("parser")

def calculate_confidence(data: dict) -> float:
    """
    Calculate confidence score (from 0.0 to 1.0) based on extraction success.
    - Name: 20%
    - Email: 15%
    - Phone: 15%
    - Education: 15%
    - Experience: 15%
    - Skills: 10%
    - Location: 10%
    """
    score = 0.0
    if data.get("candidate_name"):
        score += 0.20
    if data.get("email"):
        score += 0.15
    if data.get("phone"):
        score += 0.15
    if data.get("education"):
        score += 0.15
    if data.get("experience"):
        score += 0.15
    if data.get("skills"):
        score += 0.10
    if data.get("location"):
        score += 0.10
        
    return round(score, 2)

def extract_resume_info(text: str) -> dict:
    """
    Ingests document text, segments it into classified sections first,
    runs extractors only on relevant sections, validates them,
    and returns a structured candidate dictionary along with an evaluation report.
    """
    logger.info("Starting section-detection-first extraction pipeline...")
    
    # 1. Segment text into sections
    sections = segment_cv_into_sections(text)
    
    # 2. Extract base details
    name = extract_name(text, sections["PERSONAL_INFO"])
    email = extract_email(text)
    phone = extract_phone(text)
    location = extract_location(text)
    linkedin = extract_linkedin(text)
    github = extract_github(text)
    
    # 3. Qualifications flags
    quals = detect_qualifications(text)
    
    # 4. Skills
    skills = extract_skills(text)
    
    # 5. Education (restricted to EDUCATION block)
    education = extract_education(text, sections["EDUCATION"])
    
    # 6. Experience (restricted to WORK_EXPERIENCE & CURRENT_POSITION blocks)
    exp_lines = sections["WORK_EXPERIENCE"] + sections["CURRENT_POSITION"]
    experience, total_exp_years, teaching_exp_years, exp_removed, exp_reasons = extract_experience(text, exp_lines)
    
    # 7. Publications (restricted to PUBLICATION block)
    publications, publication_count, pub_removed, pub_reasons = extract_publications(text, sections["PUBLICATION"])
    
    # 8. Research Guidance (thesis supervised)
    guidance, research_guidance_count = extract_research_guidance(text)
    
    # 9. Projects, Certifications, and Extracurriculars
    projects = extract_projects(text)
    certifications = extract_certifications(text)
    languages = extract_languages(text)
    extracurriculars = extract_extracurriculars(text)
    subject_expertise = extract_subject_expertise(text)
    
    # 10. Compute Evaluation Accuracies and Report
    failure_reasons = []
    
    # Name Accuracy
    if name:
        name_acc = 1.0
    else:
        name_acc = 0.0
        failure_reasons.append("Candidate name not found or below confidence threshold (0.8)")
        
    # Education Accuracy
    if not education:
        edu_acc = 0.0
        failure_reasons.append("No education records extracted")
    else:
        # Check for discrepancies (e.g. PhD flag True but no PhD in education)
        discrepancy = False
        edu_degrees = [ed["degree"].lower() for ed in education]
        if quals["phd"] and not any("phd" in d or "ph.d." in d for d in edu_degrees):
            discrepancy = True
            failure_reasons.append("PhD flag detected but no Ph.D. degree details in education list")
        if quals["post_graduate"] and not any(d in ["mtech", "me", "ms", "msc", "mca", "mba", "m.e.", "m.tech", "m.s.", "m.sc."] for d in edu_degrees):
            discrepancy = True
            failure_reasons.append("Post Graduate flag detected but no PG degree details in education list")
            
        edu_acc = 0.8 if discrepancy else 1.0
        
    # Experience Accuracy
    valid_exp = len(experience)
    if valid_exp + exp_removed == 0:
        exp_acc = 1.0
    else:
        exp_acc = valid_exp / (valid_exp + exp_removed)
        for reason in exp_reasons:
            failure_reasons.append(f"Experience: {reason}")
            
    # Publication Accuracy
    valid_pub = len(publications)
    if valid_pub + pub_removed == 0:
        pub_acc = 1.0
    else:
        pub_acc = valid_pub / (valid_pub + pub_removed)
        for reason in pub_reasons:
            failure_reasons.append(f"Publication: {reason}")
            
    total_removed = exp_removed + pub_removed
    
    # Base confidence score
    base_confidence = calculate_confidence({
        "candidate_name": name,
        "email": email,
        "phone": phone,
        "education": education,
        "experience": experience,
        "skills": skills,
        "location": location
    })
    
    # Redesigned Overall Confidence Score is the average of our 4 key domain accuracies
    confidence = (name_acc + edu_acc + exp_acc + pub_acc) / 4.0
    
    evaluation_report = {
        "candidate_name_accuracy": f"{int(name_acc * 100)}%",
        "education_accuracy": f"{int(edu_acc * 100)}%",
        "experience_accuracy": f"{int(exp_acc * 100)}%",
        "publication_accuracy": f"{int(pub_acc * 100)}%",
        "invalid_records_removed": total_removed,
        "confidence_score": round(confidence, 2),
        "failure_reasons": failure_reasons
    }
    
    # Compile output data
    extracted_data = {
        "candidate_name": name or None,
        "email": email,
        "phone": phone,
        "location": location,
        "linkedin": linkedin,
        "github": github,
        
        "graduate": quals["graduate"],
        "post_graduate": quals["post_graduate"],
        "phd": quals["phd"],
        
        "skills": skills,
        "education": education,
        "experience": experience,
        "publications": publications,
        "research_guidance": guidance,
        "projects": projects,
        "certifications": certifications,
        "languages": languages,
        "extracurricular_activities": extracurriculars,
        "subject_expertise": subject_expertise,
        
        "total_experience_years": total_exp_years,
        "teaching_experience_years": teaching_exp_years,
        "publication_count": publication_count,
        "research_guidance_count": research_guidance_count,
        "confidence_score": round(confidence, 2),
        "evaluation_report": json.dumps(evaluation_report) # serialized for DB storage
    }
    
    logger.info(f"Redesigned extraction pipeline complete. Confidence Score: {confidence:.2f}")
    return extracted_data
