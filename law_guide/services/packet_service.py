"""Create an HTML legal information packet without persisting user content."""
from __future__ import annotations

from datetime import date
from io import BytesIO
from xml.sax.saxutils import escape
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem, HRFlowable

from law_guide.security.pii_guard import guard_outbound_text

TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "templates"
ENV = Environment(loader=FileSystemLoader(TEMPLATE_DIR), autoescape=select_autoescape(["html", "xml"]))


def create_packet(payload: dict[str, Any]) -> tuple[str, str]:
    locale = payload["locale"]
    summary = payload["summary"]
    guard = guard_outbound_text(summary)
    if not guard["allowed"]:
        raise ValueError("The packet summary may contain personal information. Remove identifying details before preparing the packet.")
    for entry in payload.get("checklist", []):
        if not guard_outbound_text(entry)["allowed"]:
            raise ValueError("A checklist item may contain personal information. Remove identifying details before preparing the packet.")
    context = {
        **payload,
        "today": date.today().isoformat(),
        "title": "Dossier de renseignements juridiques" if locale == "fr-CA" else "Legal information packet",
        "summary_label": "Résumé" if locale == "fr-CA" else "Summary",
        "checklist_label": "Liste de contrôle" if locale == "fr-CA" else "Checklist",
        "sources_label": "Sources officielles" if locale == "fr-CA" else "Official sources",
        "disclaimer": (
            "Ces renseignements sont généraux. Une clinique juridique communautaire peut vous aider selon votre situation."
            if locale == "fr-CA" else
            "This is general information. A community legal clinic can help with your situation."
        ),
    }
    html = ENV.get_template("packet.html").render(**context)
    filename = f"law-guide-ontario-{ 'fr' if locale == 'fr-CA' else 'en' }-packet-{date.today().isoformat()}.html"
    return html, filename


def create_packet_pdf(payload: dict[str, Any]) -> tuple[bytes, str]:
    """Build a sanitized PDF packet; private intake fields are never accepted here."""
    locale = payload["locale"]
    summary = payload["summary"]
    if not guard_outbound_text(summary)["allowed"]:
        raise ValueError("The packet summary may contain personal information. Remove identifying details before preparing the packet.")
    checklist = payload.get("checklist", [])
    for item in checklist:
        if not guard_outbound_text(item)["allowed"]:
            raise ValueError("A checklist item may contain personal information. Remove identifying details before preparing the packet.")
    for item in payload.get("next_steps", []):
        if not guard_outbound_text(item)["allowed"]:
            raise ValueError("A next step may contain personal information. Remove identifying details before preparing the packet.")

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=LETTER, rightMargin=0.7 * inch, leftMargin=0.7 * inch,
        topMargin=0.65 * inch, bottomMargin=0.65 * inch,
        title="Legal information packet" if locale != "fr-CA" else "Dossier de renseignements juridiques",
        author="Law Guide Ontario",
    )
    styles = getSampleStyleSheet()
    body_font = "Helvetica"
    bold_font = "Helvetica-Bold"
    regular_path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    bold_path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    if regular_path.exists() and bold_path.exists():
        if "LGO-DejaVu" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("LGO-DejaVu", str(regular_path)))
            pdfmetrics.registerFont(TTFont("LGO-DejaVu-Bold", str(bold_path)))
        body_font, bold_font = "LGO-DejaVu", "LGO-DejaVu-Bold"
    styles.add(ParagraphStyle(name="LGOBody", parent=styles["BodyText"], fontName=body_font, fontSize=9.5, leading=14, textColor=colors.HexColor("#243746"), spaceAfter=7))
    styles.add(ParagraphStyle(name="LGOHeading", parent=styles["Heading1"], fontName=bold_font, fontSize=19, leading=24, textColor=colors.HexColor("#064C75"), spaceAfter=8))
    styles.add(ParagraphStyle(name="LGOSection", parent=styles["Heading2"], fontName=bold_font, fontSize=12, leading=16, textColor=colors.HexColor("#064C75"), spaceBefore=12, spaceAfter=5))
    styles.add(ParagraphStyle(name="LGOSmall", parent=styles["BodyText"], fontName=body_font, fontSize=8, leading=11, textColor=colors.HexColor("#536574")))
    title = "Dossier de renseignements juridiques" if locale == "fr-CA" else "Legal information packet"
    labels = {
        "summary": "Résumé" if locale == "fr-CA" else "Summary",
        "checklist": "Liste de contrôle" if locale == "fr-CA" else "Checklist",
        "next": "Prochaines étapes" if locale == "fr-CA" else "Next steps",
        "sources": "Sources officielles" if locale == "fr-CA" else "Official sources",
        "disclaimer": "Ces renseignements sont généraux et ne constituent pas un avis juridique." if locale == "fr-CA" else "This document contains general information, not legal advice.",
    }
    story = [Paragraph(escape(title), styles["LGOHeading"]), Paragraph(date.today().isoformat(), styles["LGOSmall"]), Spacer(1, 8),
             Paragraph(escape(payload["pathway_title"]), styles["LGOSection"]),
             Paragraph(escape(labels["summary"]), styles["LGOSection"]), Paragraph(escape(summary).replace("\n", "<br/>"), styles["LGOBody"])]
    for key, label in (("checklist", labels["checklist"]), ("next_steps", labels["next"])):
        values = payload.get(key, [])
        if values:
            story.append(Paragraph(escape(label), styles["LGOSection"]))
            story.append(ListFlowable([ListItem(Paragraph(escape(str(value)), styles["LGOBody"])) for value in values], bulletType="bullet", leftIndent=16))
    safe_hosts = {"ontario.ca", "www.ontario.ca", "tribunalsontario.ca", "tm2.tribunalsontario.ca", "laws-lois.justice.gc.ca", "antifraudcentre-centreantifraude.ca", "centreantifraude.ca", "canada.ca", "www.canada.ca"}
    sources = []
    from urllib.parse import urlparse
    for source in payload.get("sources", []):
        parsed = urlparse(source.get("url", ""))
        if parsed.scheme == "https" and parsed.hostname in safe_hosts:
            label = escape(source.get("title", "Official source"))
            url = escape(source["url"])
            publisher = escape(source.get("publisher", ""))
            sources.append(Paragraph(f'<link href="{url}" color="#075C8E">{label}</link> — {publisher}', styles["LGOBody"]))
    if sources:
        story.append(Paragraph(escape(labels["sources"]), styles["LGOSection"]))
        story.extend(sources)
    story.extend([Spacer(1, 14), HRFlowable(width="100%", color=colors.HexColor("#B8C6D0")), Spacer(1, 7), Paragraph(escape(labels["disclaimer"]), styles["LGOSmall"])])
    document.build(story)
    filename = f"law-guide-ontario-{ 'fr' if locale == 'fr-CA' else 'en' }-packet-{date.today().isoformat()}.pdf"
    return buffer.getvalue(), filename
