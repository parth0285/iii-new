import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

def setup_marking_scheme_sheet(ws, candidates_data: list):
    """
    Set up the USSC Interview Marking Scheme layout inside the given worksheet
    and populate it with candidate data.
    """
    # Enable grid lines explicitly
    ws.views.sheetView[0].showGridLines = True
    
    # Fonts
    font_name = "Segoe UI"
    title_font = Font(name=font_name, size=14, bold=True)
    header_font = Font(name=font_name, size=9, bold=True)
    sub_header_font = Font(name=font_name, size=8, bold=True)
    data_font = Font(name=font_name, size=9)
    total_font = Font(name=font_name, size=9, bold=True)
    
    # Alignments
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center")
    
    # Borders
    thin_border_side = Side(border_style="thin", color="000000")
    double_border_side = Side(border_style="double", color="000000")
    
    border_all = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=thin_border_side)
    border_double_bottom = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=double_border_side)
    
    # Rows 1-3: Blank spacing/margin
    
    # Row 4: Title
    ws.merge_cells("A4:L4")
    title_cell = ws["A4"]
    title_cell.value = "Marking Scheme at the time of USSC Interview"
    title_cell.font = title_font
    title_cell.alignment = center_align
    ws.row_dimensions[4].height = 25
    
    # Row 6: Meta Info
    ws["B6"] = "Subject"
    ws["B6"].font = header_font
    ws["C6"] = "Computer Engg."
    ws["C6"].font = Font(name=font_name, size=9, bold=True)
    ws.merge_cells("C6:D6")
    
    ws["F6"] = "Post"
    ws["F6"].font = header_font
    ws["G6"] = "Professor"
    ws["G6"].font = Font(name=font_name, size=9, bold=True)
    ws.merge_cells("G6:H6")
    
    ws["J6"] = "Date"
    ws["J6"].font = header_font
    ws["K6"] = "26-08-2022"
    ws["K6"].font = Font(name=font_name, size=9, bold=True)
    
    # Row 8: Table Header Level 1
    headers_l1 = [
        ("A8", "Sr. No."),
        ("B8", "Name of the Candidate"),
        ("C8", "Qualification ( 25 marks )"),
        ("F8", "Teaching Research & Administrative Experience ( 25 marks )"),
        ("J8", "Personal Interivew ( 50 marks )"),
        ("L8", "Total ( 100 marks )")
    ]
    
    ws.merge_cells("A8:A9")
    ws.merge_cells("B8:B9")
    ws.merge_cells("C8:E8")
    ws.merge_cells("F8:I8")
    ws.merge_cells("J8:K8")
    ws.merge_cells("L8:L9")
    
    for cell_ref, text in headers_l1:
        cell = ws[cell_ref]
        cell.value = text
        cell.font = header_font
        cell.alignment = center_align
        
    # Row 9: Table Header Level 2
    headers_l2 = {
        "C9": "Graduate",
        "D9": "Post Graduate",
        "E9": "Ph.D.",
        "F9": "Research Guide",
        "G9": "Standard Academic publication",
        "H9": "Teaching Experience",
        "I9": "Extra-Curricular Activities",
        "J9": "Subject Mater of Interview",
        "K9": "Communication Skills & Overall Impression"
    }
    
    for cell_ref, text in headers_l2.items():
        cell = ws[cell_ref]
        cell.value = text
        cell.font = sub_header_font
        cell.alignment = center_align
        
    # Set Row Heights
    ws.row_dimensions[8].height = 20
    ws.row_dimensions[9].height = 35
    
    # Apply borders to headers (Rows 8 & 9)
    for row in range(8, 10):
        for col in range(1, 13):
            ws.cell(row=row, column=col).border = border_all
            
    # Row 10: Maximum Marks Row
    ws["A10"] = ""
    ws["B10"] = "Maximum Marks"
    ws["B10"].font = header_font
    ws["B10"].alignment = left_align
    
    max_marks = {
        "C10": 5, "D10": 10, "E10": 10,
        "F10": 5, "G10": 10, "H10": 5, "I10": 5,
        "J10": 35, "K10": 15
    }
    
    for cell_ref, val in max_marks.items():
        cell = ws[cell_ref]
        cell.value = val
        cell.font = header_font
        cell.alignment = center_align
        
    ws["L10"] = "=SUM(C10:K10)"
    ws["L10"].font = header_font
    ws["L10"].alignment = center_align
    
    ws.row_dimensions[10].height = 20
    for col in range(1, 13):
        ws.cell(row=10, column=col).border = border_double_bottom
        
    # Row 11+: Candidate Records
    start_row = 11
    for idx, candidate in enumerate(candidates_data):
        curr_row = start_row + idx
        
        # Parse scores based on credentials
        score_grad = 5 if candidate.get("graduate") else 0
        score_pg = 10 if candidate.get("post_graduate") else 0
        score_phd = 10 if candidate.get("phd") else 0
        
        score_guide = 5 if (candidate.get("research_guidance_count") or 0) > 0 else 0
        score_pub = min(10, (candidate.get("publication_count") or 0) * 2)
        
        # Calculate teaching experience marks (1 mark per year, max 5)
        teaching_exp = candidate.get("teaching_experience_years") or 0
        score_teaching = min(5, int(round(teaching_exp)))
        
        score_extracur = 5 if len(candidate.get("extracurricular_activities") or []) > 0 else 0
        
        # Fill Candidate Row
        ws.cell(row=curr_row, column=1, value=idx + 1).alignment = center_align # Sr. No
        ws.cell(row=curr_row, column=2, value=candidate.get("candidate_name") or "Unknown").alignment = left_align
        
        # Scores
        ws.cell(row=curr_row, column=3, value=score_grad).alignment = center_align
        ws.cell(row=curr_row, column=4, value=score_pg).alignment = center_align
        ws.cell(row=curr_row, column=5, value=score_phd).alignment = center_align
        ws.cell(row=curr_row, column=6, value=score_guide).alignment = center_align
        ws.cell(row=curr_row, column=7, value=score_pub).alignment = center_align
        ws.cell(row=curr_row, column=8, value=score_teaching).alignment = center_align
        ws.cell(row=curr_row, column=9, value=score_extracur).alignment = center_align
        
        # Interview scores left blank (manual entry)
        ws.cell(row=curr_row, column=10, value="").alignment = center_align
        ws.cell(row=curr_row, column=11, value="").alignment = center_align
        
        # Total Formula (d = a + b + c)
        ws.cell(row=curr_row, column=12, value=f"=SUM(C{curr_row}:K{curr_row})").alignment = center_align
        
        # Set fonts & borders
        for col in range(1, 13):
            cell = ws.cell(row=curr_row, column=col)
            cell.border = border_all
            if col == 12:
                cell.font = total_font
            else:
                cell.font = data_font
                
        ws.row_dimensions[curr_row].height = 22
        
    # Auto-fit column widths
    column_widths = {
        "A": 8,   # Sr. No
        "B": 28,  # Name
        "C": 12,  # Grad
        "D": 12,  # PG
        "E": 12,  # PhD
        "F": 12,  # Guide
        "G": 18,  # Pub
        "H": 12,  # Teaching
        "I": 15,  # Extracur
        "J": 18,  # Interview Subject
        "K": 18,  # Interview Comm
        "L": 14   # Total
    }
    
    for col_letter, width in column_widths.items():
        ws.column_dimensions[col_letter].width = width

def generate_candidate_excel(candidate_data: dict, output_dir: str, file_name: str) -> str:
    """Generate a formatted Excel sheet for a single candidate matching the USSC layout."""
    os.makedirs(output_dir, exist_ok=True)
    file_path = os.path.join(output_dir, file_name)
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Evaluation Report"
    
    # Render with just this candidate in a list
    setup_marking_scheme_sheet(ws, [candidate_data])
    
    wb.save(file_path)
    return file_path

def generate_consolidated_excel(candidates_data_list: list, output_dir: str, file_name: str) -> str:
    """Generate a consolidated Excel sheet containing all parsed candidates in the USSC table layout."""
    os.makedirs(output_dir, exist_ok=True)
    file_path = os.path.join(output_dir, file_name)
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Marking Scheme"
    
    # Sort candidates by ID to maintain correct zero-padded ordering
    sorted_candidates = sorted(candidates_data_list, key=lambda x: x.get("id") or 0)
    
    setup_marking_scheme_sheet(ws, sorted_candidates)
    
    wb.save(file_path)
    return file_path
