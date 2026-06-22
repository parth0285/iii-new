from pydantic import BaseModel, EmailStr
from typing import List, Optional

# Nested schemas matching the database structures
class EducationSchema(BaseModel):
    degree: str
    institution: str
    passing_year: str
    gpa: str

class ExperienceSchema(BaseModel):
    designation: str
    organization: str
    start_date: str
    end_date: str
    is_teaching: bool
    description: str

class PublicationSchema(BaseModel):
    title: str
    journal_conference: str
    year: str

class ResearchGuidanceSchema(BaseModel):
    degree_level: str
    student_count: int
    details: str

class ProjectSchema(BaseModel):
    title: str
    description: str

class CertificationSchema(BaseModel):
    title: str
    issuing_org: str

# Master Candidate Schema
class CandidateSchema(BaseModel):
    candidate_name: Optional[str] = None
    email: str
    phone: str
    location: str
    linkedin: str
    github: str
    
    graduate: bool
    post_graduate: bool
    phd: bool
    
    skills: List[str]
    education: List[EducationSchema]
    experience: List[ExperienceSchema]
    publications: List[PublicationSchema]
    research_guidance: List[ResearchGuidanceSchema]
    projects: List[ProjectSchema]
    certifications: List[CertificationSchema]
    languages: List[str]
    extracurricular_activities: List[str]
    subject_expertise: List[str]
    
    total_experience_years: float
    teaching_experience_years: float
    publication_count: int
    research_guidance_count: int
    confidence_score: float
    evaluation_report: Optional[str] = None

class CandidateResponse(BaseModel):
    id: int
    candidate_name: Optional[str] = None
    email: str
    phone: str
    location: str
    linkedin: str
    github: str
    graduate: bool
    post_graduate: bool
    phd: bool
    total_experience_years: float
    teaching_experience_years: float
    publication_count: int
    research_guidance_count: int
    confidence_score: float
    evaluation_report: Optional[str] = None
    created_at: str
    
    skills: List[str] = []
    education: List[EducationSchema] = []
    experience: List[ExperienceSchema] = []
    publications: List[PublicationSchema] = []
    research_guidance: List[ResearchGuidanceSchema] = []
    projects: List[ProjectSchema] = []
    certifications: List[CertificationSchema] = []
