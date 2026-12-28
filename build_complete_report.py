"""
build_complete_report.py
Master orchestrator script that compiles the complete, rigorous H-BRIDGE Graduation Project Report
(Chapters 1 to 3) strictly adhering to the "Research-based projects (AI experiments & datasets)" curriculum guideline.
Executes a two-pass compilation to guarantee 100% accurate Table of Contents, List of Figures,
and List of Tables pagination.
"""

import os
import sys
import shutil
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate

from report_styles import get_academic_styles, AcademicNumberedCanvas
from report_frontmatter import build_frontmatter
from report_chapter1 import build_chapter1
from report_chapter2 import build_chapter2
from report_chapter3 import build_chapter3
from report_references import build_references

def compile_report(output_filename: str):
    output_path = Path(output_filename).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    styles = get_academic_styles()
    page_tracker = {}

    def assemble_story(tracker):
        story = []
        story.extend(build_frontmatter(styles, tracker))
        story.extend(build_chapter1(styles, tracker))
        story.extend(build_chapter2(styles, tracker))
        story.extend(build_chapter3(styles, tracker))
        story.extend(build_references(styles, tracker))
        return story

    temp_pdf = str(output_path.with_suffix(".temp.pdf"))

    print("[1/3] Running Pass 1 to capture dynamic page indices...")
    doc_pass1 = SimpleDocTemplate(
        temp_pdf,
        pagesize=A4,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )
    story_pass1 = assemble_story(page_tracker)
    doc_pass1.build(story_pass1, canvasmaker=AcademicNumberedCanvas)
    print(f"      Pass 1 completed. Recorded {len(page_tracker)} section/table/figure bookmarks.")

    print("[2/3] Running Pass 2 to render publication PDF with exact pagination...")
    doc_pass2 = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )
    story_pass2 = assemble_story(page_tracker)
    doc_pass2.build(story_pass2, canvasmaker=AcademicNumberedCanvas)
    print(f"      Pass 2 completed: {output_path}")

    # Remove temp PDF
    if os.path.exists(temp_pdf):
        os.remove(temp_pdf)

    # Copy to artifacts directory
    artifact_dir = Path(r"C:\Users\User\.gemini\antigravity\brain\a82496a1-8504-4d94-94ab-24fdb96d6b88")
    if artifact_dir.exists():
        dest_artifact = artifact_dir / output_path.name
        shutil.copy2(str(output_path), str(dest_artifact))
        print(f"[3/3] Copied to artifact directory: {dest_artifact}")

    return str(output_path)

if __name__ == "__main__":
    target_path = r"d:\College\Semester 7\Graduation project\HBRIDGE_Graduation_Project_Report_Chapters_1_to_3.pdf"
    compile_report(target_path)
