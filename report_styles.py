"""
report_styles.py
Shared typography, color palette, and canvas decorations for the H-BRIDGE Graduation Project Report.
"""

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import Flowable
from reportlab.pdfgen import canvas

# Institutional Colors
PRIMARY = colors.HexColor("#1A365D")    # Dark Navy
SECONDARY = colors.HexColor("#2B6CB0")  # Slate Blue
ACCENT = colors.HexColor("#0D9488")     # Academic Teal
TEXT_DARK = colors.HexColor("#1A202C")  # Body text
TEXT_MUTED = colors.HexColor("#4A5568") # Secondary text
BORDER_COLOR = colors.HexColor("#CBD5E0")
BG_LIGHT = colors.HexColor("#F7FAFC")
BG_ALT = colors.HexColor("#EDF2F7")
BOX_BG = colors.HexColor("#F0F9FF")
BOX_BORDER = colors.HexColor("#0284C7")

class BookmarkFlowable(Flowable):
    """Flowable that captures the page number where it is rendered."""
    def __init__(self, key, tracker):
        super().__init__()
        self.key = key
        self.tracker = tracker
        self.width = 0
        self.height = 0

    def draw(self):
        self.tracker[self.key] = self.canv._pageNumber


class AcademicNumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas that adds professional running headers and footers with exact total page count,
    suppressing them on the cover page.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        if self._pageNumber == 1:
            # Suppress headers/footers on Cover Page
            return

        page_width, page_height = 595.27, 841.89  # A4 dimensions in points
        margin = 54.0

        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(TEXT_MUTED)

        # Running Header
        self.drawString(margin, page_height - 36, "H-BRIDGE: A Hybrid BDS-BHS Framework for Transaction-Based User Verification")
        self.drawRightString(page_width - margin, page_height - 36, "Senior Graduation Project Report")
        self.setStrokeColor(BORDER_COLOR)
        self.setLineWidth(0.5)
        self.line(margin, page_height - 42, page_width - margin, page_height - 42)

        # Running Footer
        self.drawString(margin, 36, "International University of Technology Twintech (I.U.T.T.) — Faculty of CS & IT")
        self.drawRightString(page_width - margin, 36, f"Page {self._pageNumber} of {page_count}")
        self.line(margin, 46, page_width - margin, 46)
        self.restoreState()


def get_academic_styles():
    base = getSampleStyleSheet()

    styles = {
        # Front matter / Cover styles
        "CoverUniv": ParagraphStyle(
            "CoverUniv",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=16,
            alignment=1,
            textColor=PRIMARY
        ),
        "CoverFaculty": ParagraphStyle(
            "CoverFaculty",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=15,
            alignment=1,
            textColor=SECONDARY
        ),
        "CoverDept": ParagraphStyle(
            "CoverDept",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            alignment=1,
            textColor=TEXT_DARK
        ),
        "CoverTitle": ParagraphStyle(
            "CoverTitle",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=17,
            leading=21,
            alignment=1,
            textColor=PRIMARY
        ),
        "CoverSubtitle": ParagraphStyle(
            "CoverSubtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=11,
            leading=15,
            alignment=1,
            textColor=SECONDARY
        ),
        "CoverDegree": ParagraphStyle(
            "CoverDegree",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=10,
            leading=14,
            alignment=1,
            textColor=TEXT_MUTED
        ),
        "CoverMetadata": ParagraphStyle(
            "CoverMetadata",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=14,
            alignment=1,
            textColor=TEXT_DARK
        ),
        "CoverMetadataBold": ParagraphStyle(
            "CoverMetadataBold",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=14,
            alignment=1,
            textColor=PRIMARY
        ),

        # Section Headings
        "ChapterHeading": ParagraphStyle(
            "ChapterHeading",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=PRIMARY,
            spaceAfter=6,
            keepWithNext=True
        ),
        "ChapterSub": ParagraphStyle(
            "ChapterSub",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=12,
            leading=16,
            textColor=SECONDARY,
            spaceAfter=14,
            keepWithNext=True
        ),
        "SecHeading": ParagraphStyle(
            "SecHeading",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            leading=16,
            textColor=PRIMARY,
            spaceBefore=12,
            spaceAfter=6,
            keepWithNext=True
        ),
        "SubSecHeading": ParagraphStyle(
            "SubSecHeading",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=14,
            textColor=SECONDARY,
            spaceBefore=8,
            spaceAfter=4,
            keepWithNext=True
        ),
        "SubSubSecHeading": ParagraphStyle(
            "SubSubSecHeading",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.5,
            leading=13,
            textColor=TEXT_DARK,
            spaceBefore=6,
            spaceAfter=3,
            keepWithNext=True
        ),

        # Body & Text styles
        "Body": ParagraphStyle(
            "AcademicBody",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=13.8,
            alignment=4, # Justified
            textColor=TEXT_DARK,
            spaceAfter=6
        ),
        "BodyBold": ParagraphStyle(
            "AcademicBodyBold",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.5,
            leading=13.8,
            textColor=TEXT_DARK,
            spaceAfter=4
        ),
        "Bullet": ParagraphStyle(
            "AcademicBullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.0,
            leading=13.0,
            leftIndent=14,
            firstLineIndent=-10,
            alignment=4,
            textColor=TEXT_DARK,
            spaceAfter=3
        ),
        "CalloutText": ParagraphStyle(
            "CalloutText",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12.5,
            textColor=TEXT_DARK
        ),
        "CalloutHeader": ParagraphStyle(
            "CalloutHeader",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.5,
            leading=13.5,
            textColor=PRIMARY,
            spaceAfter=3
        ),

        # Table Styles
        "TableHeader": ParagraphStyle(
            "TableHeader",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11.5,
            alignment=1,
            textColor=colors.white
        ),
        "TableCell": ParagraphStyle(
            "TableCell",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.0,
            leading=10.8,
            textColor=TEXT_DARK
        ),
        "TableCellBold": ParagraphStyle(
            "TableCellBold",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.0,
            leading=10.8,
            textColor=TEXT_DARK
        ),
        "TableCellCenter": ParagraphStyle(
            "TableCellCenter",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.0,
            leading=10.8,
            alignment=1,
            textColor=TEXT_DARK
        ),
        "TableCaption": ParagraphStyle(
            "TableCaption",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.0,
            leading=12.0,
            textColor=PRIMARY,
            spaceBefore=8,
            spaceAfter=4,
            keepWithNext=True
        ),

        # Figure Caption
        "FigureCaption": ParagraphStyle(
            "FigureCaption",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8.5,
            leading=11.5,
            alignment=1,
            textColor=TEXT_MUTED,
            spaceBefore=4,
            spaceAfter=10
        ),

        # References
        "ReferenceItem": ParagraphStyle(
            "ReferenceItem",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.2,
            leading=11.5,
            leftIndent=24,
            firstLineIndent=-24,
            alignment=4,
            textColor=TEXT_DARK,
            spaceAfter=5
        ),

        # Front Matter Specific
        "FMTitle": ParagraphStyle(
            "FMTitle",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=19,
            alignment=1,
            textColor=PRIMARY,
            spaceAfter=14
        ),
        "FMBody": ParagraphStyle(
            "FMBody",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=14.5,
            alignment=4,
            textColor=TEXT_DARK,
            spaceAfter=8
        ),
    }

    return styles
