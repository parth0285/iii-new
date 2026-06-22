import sqlite3
import logging
from typing import Optional

logger = logging.getLogger("parser")

def save_candidate(conn: sqlite3.Connection, data: dict) -> int:
    """
    Save all parsed candidate info (including nested tables) into SQLite database.
    Performs insertions inside a transaction.
    """
    cursor = conn.cursor()
    try:
        # 1. Insert Candidate Master
        cursor.execute(
            """
            INSERT INTO candidates (
                candidate_name, email, phone, location, linkedin, github,
                graduate, post_graduate, phd, total_experience_years,
                teaching_experience_years, publication_count, research_guidance_count,
                confidence_score, evaluation_report
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("candidate_name"),
                data.get("email"),
                data.get("phone"),
                data.get("location"),
                data.get("linkedin"),
                data.get("github"),
                1 if data.get("graduate") else 0,
                1 if data.get("post_graduate") else 0,
                1 if data.get("phd") else 0,
                data.get("total_experience_years", 0),
                data.get("teaching_experience_years", 0),
                data.get("publication_count", 0),
                data.get("research_guidance_count", 0),
                data.get("confidence_score", 0.0),
                data.get("evaluation_report")
            )
        )
        candidate_id = cursor.lastrowid
        
        # 2. Insert Education
        for ed in data.get("education", []):
            cursor.execute(
                """
                INSERT INTO education (candidate_id, degree, institution, passing_year, gpa)
                VALUES (?, ?, ?, ?, ?)
                """,
                (candidate_id, ed.get("degree"), ed.get("institution"), ed.get("passing_year"), ed.get("gpa"))
            )
            
        # 3. Insert Experience
        for exp in data.get("experience", []):
            cursor.execute(
                """
                INSERT INTO experience (candidate_id, designation, organization, start_date, end_date, is_teaching, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (candidate_id, exp.get("designation"), exp.get("organization"), exp.get("start_date"), exp.get("end_date"), 1 if exp.get("is_teaching") else 0, exp.get("description"))
            )
            
        # 4. Insert Publications
        for pub in data.get("publications", []):
            cursor.execute(
                """
                INSERT INTO publications (candidate_id, title, journal_conference, year)
                VALUES (?, ?, ?, ?)
                """,
                (candidate_id, pub.get("title"), pub.get("journal_conference"), pub.get("year"))
            )
            
        # 5. Insert Research Guidance
        for rg in data.get("research_guidance", []):
            cursor.execute(
                """
                INSERT INTO research_guidance (candidate_id, degree_level, student_count, details)
                VALUES (?, ?, ?, ?)
                """,
                (candidate_id, rg.get("degree_level"), rg.get("student_count"), rg.get("details"))
            )
            
        # 6. Insert Skills
        for skill in data.get("skills", []):
            cursor.execute(
                """
                INSERT INTO skills (candidate_id, skill_name)
                VALUES (?, ?)
                """,
                (candidate_id, skill)
            )
            
        # 7. Insert Projects
        for proj in data.get("projects", []):
            cursor.execute(
                """
                INSERT INTO projects (candidate_id, title, description)
                VALUES (?, ?, ?)
                """,
                (candidate_id, proj.get("title"), proj.get("description"))
            )
            
        # 8. Insert Certifications
        for cert in data.get("certifications", []):
            cursor.execute(
                """
                INSERT INTO certifications (candidate_id, title, issuing_org)
                VALUES (?, ?, ?)
                """,
                (candidate_id, cert.get("title"), cert.get("issuing_org"))
            )
            
        conn.commit()
        logger.info(f"Candidate saved successfully with database ID: {candidate_id}")
        return candidate_id
    except Exception as e:
        conn.rollback()
        logger.error(f"Error saving candidate to database: {e}")
        raise e

def get_candidate_by_id(conn: sqlite3.Connection, candidate_id: int) -> Optional[dict]:
    """Retrieve full candidate schema details by ID."""
    cursor = conn.cursor()
    
    # 1. Fetch Candidate Master
    cursor.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,))
    row = cursor.fetchone()
    if not row:
        return None
        
    candidate = dict(row)
    # Convert booleans
    candidate["graduate"] = bool(candidate["graduate"])
    candidate["post_graduate"] = bool(candidate["post_graduate"])
    candidate["phd"] = bool(candidate["phd"])
    candidate["created_at"] = str(candidate["created_at"])
    
    # 2. Fetch Education
    cursor.execute("SELECT degree, institution, passing_year, gpa FROM education WHERE candidate_id = ?", (candidate_id,))
    candidate["education"] = [dict(r) for r in cursor.fetchall()]
    
    # 3. Fetch Experience
    cursor.execute("SELECT designation, organization, start_date, end_date, is_teaching, description FROM experience WHERE candidate_id = ?", (candidate_id,))
    candidate["experience"] = []
    for r in cursor.fetchall():
        d = dict(r)
        d["is_teaching"] = bool(d["is_teaching"])
        candidate["experience"].append(d)
        
    # 4. Fetch Publications
    cursor.execute("SELECT title, journal_conference, year FROM publications WHERE candidate_id = ?", (candidate_id,))
    candidate["publications"] = [dict(r) for r in cursor.fetchall()]
    
    # 5. Fetch Research Guidance
    cursor.execute("SELECT degree_level, student_count, details FROM research_guidance WHERE candidate_id = ?", (candidate_id,))
    candidate["research_guidance"] = [dict(r) for r in cursor.fetchall()]
    
    # 6. Fetch Skills
    cursor.execute("SELECT skill_name FROM skills WHERE candidate_id = ?", (candidate_id,))
    candidate["skills"] = [r["skill_name"] for r in cursor.fetchall()]
    
    # 7. Fetch Projects
    cursor.execute("SELECT title, description FROM projects WHERE candidate_id = ?", (candidate_id,))
    candidate["projects"] = [dict(r) for r in cursor.fetchall()]
    
    # 8. Fetch Certifications
    cursor.execute("SELECT title, issuing_org FROM certifications WHERE candidate_id = ?", (candidate_id,))
    candidate["certifications"] = [dict(r) for r in cursor.fetchall()]
    
    return candidate

def get_candidates_list(conn: sqlite3.Connection) -> list:
    """Retrieve summarized list of all candidates."""
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, candidate_name, email, phone, location, linkedin, github,
               graduate, post_graduate, phd, total_experience_years,
               teaching_experience_years, publication_count, research_guidance_count,
               confidence_score, created_at
        FROM candidates
        ORDER BY id DESC
        """
    )
    rows = cursor.fetchall()
    candidates = []
    for r in rows:
        c = dict(r)
        c["graduate"] = bool(c["graduate"])
        c["post_graduate"] = bool(c["post_graduate"])
        c["phd"] = bool(c["phd"])
        c["created_at"] = str(c["created_at"])
        candidates.append(c)
    return candidates
