"""
H-BRIDGE Final Graduation Report Generator
Builds HBRIDGE_Graduation_Project_Report_FINAL.docx and compiles to PDF via Word COM.
"""

import os
import re
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn
import win32com.client

# Color Palette Constants
COLOR_NAVY = RGBColor(11, 37, 69)      # #0B2545 Primary Dark Academic Navy
COLOR_TEAL = RGBColor(19, 78, 94)      # #134E5E Secondary Teal/Cyan Accent
COLOR_BODY = RGBColor(26, 32, 44)      # #1A202C High-contrast body text
COLOR_MUTED = RGBColor(74, 85, 104)    # #4A5568 Caption & secondary text
COLOR_WHITE = RGBColor(255, 255, 255)
HEX_NAVY = "0B2545"
HEX_TEAL = "134E5E"
HEX_ROW_ALT = "F8FAFC"
HEX_BORDER = "CBD5E0"
HEX_CALLOUT_BG = "F0F4F8"

def set_cell_margins(cell, top=120, bottom=120, left=140, right=140):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def set_cell_shading(cell, color_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    tcPr.append(shd)

def set_cell_borders(cell, top=True, bottom=True, left=True, right=True, color_hex=HEX_BORDER, sz="4"):
    tcPr = cell._tc.get_or_add_tcPr()
    b_top = f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color_hex}"/>' if top else '<w:top w:val="none"/>'
    b_bottom = f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color_hex}"/>' if bottom else '<w:bottom w:val="none"/>'
    b_left = f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color_hex}"/>' if left else '<w:left w:val="none"/>'
    b_right = f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color_hex}"/>' if right else '<w:right w:val="none"/>'
    tcBorders = parse_xml(f'<w:tcBorders {nsdecls("w")}>{b_top}{b_bottom}{b_left}{b_right}</w:tcBorders>')
    tcPr.append(tcBorders)

def clean_math_text(expr):
    expr = re.sub(r'\\text\{([^}]+)\}', r'\1', expr)
    expr = expr.replace('\\mu', 'μ')
    expr = expr.replace('\\sigma', 'σ')
    expr = expr.replace('\\alpha', 'α')
    expr = expr.replace('\\Delta', 'Δ')
    expr = expr.replace('\\in', '∈')
    expr = expr.replace('\\mathbb{R}', 'ℝ')
    expr = expr.replace('\\circ', '°')
    expr = expr.replace('\\pm', '±')
    expr = expr.replace('\\le', '≤')
    expr = expr.replace('\\ge', '≥')
    expr = expr.replace('\\times', '×')
    expr = expr.replace('\\quad', ' ')
    expr = expr.replace('\\,', ' ')
    expr = expr.replace('\\;', ' ')
    expr = expr.replace('\\!', '')
    expr = expr.replace('\\to', '→')
    expr = expr.replace('\\neq', '≠')
    expr = expr.replace('\\approx', '≈')
    return expr

def add_formatted_runs(paragraph, text, base_size=Pt(11), base_color=COLOR_BODY, base_font='Calibri', is_italic=False, is_bold=False):
    pattern = re.compile(r'(\*\*\*.*?\*\*\*|\*\*.*?\*\*|\*.*?\*|`.*?`|\$.*?\$|[^\*`\$]+)')
    tokens = pattern.findall(text)
    for t in tokens:
        if not t:
            continue
        run = paragraph.add_run()
        run.font.name = base_font
        run.font.size = base_size
        run.font.color.rgb = base_color
        run.font.italic = is_italic
        run.font.bold = is_bold
        
        if t.startswith('***') and t.endswith('***') and len(t) >= 6:
            run.text = t[3:-3]
            run.font.bold = True
            run.font.italic = True
        elif t.startswith('**') and t.endswith('**') and len(t) >= 4:
            run.text = t[2:-2]
            run.font.bold = True
        elif t.startswith('*') and t.endswith('*') and len(t) >= 2:
            run.text = t[1:-1]
            run.font.italic = True
        elif t.startswith('`') and t.endswith('`') and len(t) >= 2:
            run.text = t[1:-1]
            run.font.name = 'Consolas'
            run.font.size = Pt(base_size.pt * 0.92)
            run.font.color.rgb = RGBColor(199, 37, 78)
        elif t.startswith('$') and t.endswith('$') and len(t) >= 2:
            run.text = clean_math_text(t[1:-1])
            run.font.italic = True
            run.font.color.rgb = RGBColor(30, 41, 59)
        else:
            run.text = t

def add_callout(doc, title, text):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_margins(cell, top=140, bottom=140, left=180, right=180)
    set_cell_shading(cell, HEX_CALLOUT_BG)
    set_cell_borders(cell, top=False, bottom=False, left=True, right=False, color_hex=HEX_NAVY, sz="24")
    cell.width = Inches(6.5)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(4)
    run_t = p.add_run(f"ARCHITECTURAL NOTE: {title}\n" if title else "ARCHITECTURAL NOTE:\n")
    run_t.font.name = 'Calibri'
    run_t.font.size = Pt(10.5)
    run_t.font.bold = True
    run_t.font.color.rgb = COLOR_NAVY
    
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(2)
    add_formatted_runs(p2, text, base_size=Pt(10), base_color=COLOR_BODY, is_italic=True)
    
    sp_p = doc.add_paragraph()
    sp_p.paragraph_format.space_before = Pt(0)
    sp_p.paragraph_format.space_after = Pt(6)

def add_figure(doc, img_path, caption_text, width=Inches(5.8)):
    if not os.path.exists(img_path):
        print(f"Warning: Figure image not found: {img_path}")
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run()
    run.add_picture(img_path, width=width)
    
    cap_p = doc.add_paragraph()
    cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap_p.paragraph_format.space_before = Pt(2)
    cap_p.paragraph_format.space_after = Pt(14)
    
    parts = caption_text.split(':', 1)
    if len(parts) == 2:
        r_lbl = cap_p.add_run(parts[0] + ":")
        r_lbl.font.name = 'Calibri'
        r_lbl.font.size = Pt(9.5)
        r_lbl.font.bold = True
        r_lbl.font.color.rgb = COLOR_NAVY
        r_desc = cap_p.add_run(parts[1])
        r_desc.font.name = 'Calibri'
        r_desc.font.size = Pt(9.5)
        r_desc.font.italic = True
        r_desc.font.color.rgb = COLOR_MUTED
    else:
        r = cap_p.add_run(caption_text)
        r.font.name = 'Calibri'
        r.font.size = Pt(9.5)
        r.font.italic = True
        r.font.color.rgb = COLOR_MUTED

def add_table_from_md(doc, header_cells, data_rows):
    col_count = len(header_cells)
    if col_count == 0:
        return
    table = doc.add_table(rows=len(data_rows) + 1, cols=col_count)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    hdr_tr = table.rows[0]._tr.get_or_add_trPr()
    hdr_tr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    hdr_tr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    
    # Calculate approximate width distribution
    lens = [max(len(h), 5) for h in header_cells]
    for r in data_rows:
        for c_idx, val in enumerate(r[:col_count]):
            lens[c_idx] = max(lens[c_idx], min(len(val), 80))
    total_len = sum(lens)
    total_w = 6.5
    widths = [Inches(max(0.6, (l / total_len) * total_w)) for l in lens]
    
    for idx, h_text in enumerate(header_cells):
        cell = table.cell(0, idx)
        set_cell_shading(cell, HEX_NAVY)
        set_cell_margins(cell, top=100, bottom=100, left=120, right=120)
        set_cell_borders(cell, top=True, bottom=True, left=True, right=True, color_hex=HEX_BORDER, sz="6")
        cell.width = widths[idx]
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        add_formatted_runs(p, h_text, base_size=Pt(9.5), base_color=COLOR_WHITE, is_bold=True)
        
    for r_idx, row_vals in enumerate(data_rows):
        tr = table.rows[r_idx + 1]._tr.get_or_add_trPr()
        tr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        fill_hex = HEX_ROW_ALT if r_idx % 2 == 1 else "FFFFFF"
        for c_idx in range(col_count):
            val = row_vals[c_idx] if c_idx < len(row_vals) else ""
            cell = table.cell(r_idx + 1, c_idx)
            set_cell_shading(cell, fill_hex)
            set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
            set_cell_borders(cell, top=True, bottom=True, left=True, right=True, color_hex=HEX_BORDER, sz="4")
            cell.width = widths[c_idx]
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(1.5)
            add_formatted_runs(p, val, base_size=Pt(9), base_color=COLOR_BODY)

    sp_p = doc.add_paragraph()
    sp_p.paragraph_format.space_before = Pt(2)
    sp_p.paragraph_format.space_after = Pt(8)

print("Helper definitions loaded successfully.")
