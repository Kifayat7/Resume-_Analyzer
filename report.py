"""PDF export for analysis reports and cover letters."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer

INK = colors.HexColor("#14201E")
TEAL = colors.HexColor("#1F5F5B")
H1 = ParagraphStyle("H1", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=TEAL, spaceAfter=4)
H2 = ParagraphStyle("H2", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=TEAL,
                    spaceBefore=12, spaceAfter=4)
BODY = ParagraphStyle("Body", fontName="Helvetica", fontSize=10.5, leading=15, textColor=INK, spaceAfter=4)


def _safe(text):
    """Escape markup and swap characters the built-in PDF font cannot draw."""
    return escape(str(text).encode("cp1252", "replace").decode("cp1252"))


def _build(story, title):
    buf = BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                      topMargin=18 * mm, bottomMargin=18 * mm, title=title).build(story)
    return buf.getvalue()


def _bullets(items):
    if not items:
        return [Paragraph("None found", BODY)]
    return [ListFlowable([ListItem(Paragraph(_safe(i), BODY)) for i in items],
                         bulletType="bullet", leftIndent=14)]


def analysis_pdf(result, label):
    story = [
        Paragraph(_safe(label), H1),
        Paragraph(f"Match score: {result['match_score']}/100", H2),
        Paragraph(_safe(result["match_summary"]), BODY),
        Paragraph("Skills you have", H2), *_bullets(result["matched_skills"]),
        Paragraph("Skills to add", H2), *_bullets(result["missing_skills"]),
        Paragraph("Your strengths", H2), *_bullets(result["strengths"]),
        Paragraph("What to change", H2),
    ]
    for t in result["improvement_suggestions"]:
        story.append(Paragraph(
            f"<b>{_safe(t.get('area', 'General'))}:</b> {_safe(t.get('suggestion', ''))}", BODY))
    story += [Paragraph("Keywords for applicant tracking systems", H2), *_bullets(result["ats_keywords_missing"])]
    return _build(story, "Resume report")


def text_pdf(title, text):
    story = [Paragraph(_safe(title), H1), Spacer(1, 6)]
    for block in text.split("\n\n"):
        if block.strip():
            story.append(Paragraph(_safe(block.strip()).replace("\n", "<br/>"), BODY))
    return _build(story, title)
