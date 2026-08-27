"""Real PDF report generation via reportlab (pure Python, no native
dependencies — chosen over WeasyPrint specifically to avoid dragging
cairo/pango system packages into the Docker image for a demo-scale
report). Pulls real twin/alert/health data; the caller is responsible for
fetching that data and uploading the resulting bytes (see
services/exports/storage.py).
"""
import io
from datetime import datetime, timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from digitwin.db.models.alert import Alert
from digitwin.db.models.org import Project
from digitwin.db.models.twin import TwinObject


def generate_report_pdf(project: Project, twins: list[TwinObject], alerts: list[Alert]) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, title=f"{project.name} Fleet Report")
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"DigiTwin Fleet Report — {project.name}", styles["Title"]),
        Paragraph(f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]),
        Spacer(1, 0.3 * inch),
        Paragraph("Twin Objects", styles["Heading2"]),
    ]

    twin_rows = [["Name", "Type", "Health", "Risk"]]
    for twin in sorted(twins, key=lambda t: t.health_score):
        twin_rows.append([twin.name, twin.type.value, f"{twin.health_score:.0f}", f"{twin.risk_score:.0f}"])
    story.append(_styled_table(twin_rows))
    story.append(Spacer(1, 0.3 * inch))

    story.append(Paragraph("Alerts", styles["Heading2"]))
    if not alerts:
        story.append(Paragraph("No alerts in the reporting window.", styles["Normal"]))
    else:
        alert_rows = [["Severity", "Title", "Status", "Created"]]
        for alert in alerts:
            alert_rows.append(
                [alert.severity.value, alert.title, alert.status.value, alert.created_at.strftime("%Y-%m-%d %H:%M")]
            )
        story.append(_styled_table(alert_rows))

    doc.build(story)
    return buffer.getvalue()


def _styled_table(rows: list[list[str]]) -> Table:
    table = Table(rows, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1c2027")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5f5")]),
            ]
        )
    )
    return table
