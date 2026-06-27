from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import Iterable

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from inspector.schemas import FinalInspectionAssessment, PerImageAnalysis


def _status_color(status: str) -> colors.Color:
    if status == "Critical":
        return colors.HexColor("#B91C1C")
    if status == "Watch":
        return colors.HexColor("#B45309")
    return colors.HexColor("#166534")


def _rows_for_assessment(assessment: FinalInspectionAssessment) -> list[list[str]]:
    return [
        [
            "Slope Condition",
            assessment.slope_condition.status.value,
            f"{assessment.slope_condition.confidence:.1f}%",
            assessment.slope_condition.evidence,
        ],
        [
            "Bench Geometry",
            assessment.bench_geometry.status.value,
            f"{assessment.bench_geometry.confidence:.1f}%",
            assessment.bench_geometry.evidence,
        ],
        [
            "Waste Dump Stability",
            assessment.waste_dump_stability.status.value,
            f"{assessment.waste_dump_stability.confidence:.1f}%",
            assessment.waste_dump_stability.evidence,
        ],
        [
            "Road Development",
            assessment.road_development.status.value,
            f"{assessment.road_development.confidence:.1f}%",
            assessment.road_development.evidence,
        ],
        [
            "Overall Rating",
            assessment.overall_rating.status.value,
            f"{assessment.overall_rating.confidence:.1f}%",
            assessment.overall_rating.evidence,
        ],
    ]


def _bullets(items: Iterable[str]) -> str:
    return "<br/>".join([f"- {item}" for item in items])


def build_pdf_report(
    final_assessment: FinalInspectionAssessment,
    per_image_results: list[PerImageAnalysis],
) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title="AI Ground Inspector Report",
        author="AI Ground Inspector",
        leftMargin=28,
        rightMargin=28,
        topMargin=28,
        bottomMargin=28,
    )

    styles = getSampleStyleSheet()
    heading = ParagraphStyle(
        "heading",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=8,
    )
    body = ParagraphStyle(
        "body",
        parent=styles["BodyText"],
        fontSize=10,
        leading=14,
    )

    story = [
        Paragraph("AI Ground Inspector - Surface Mine Safety Inspection", heading),
        Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", body),
        Paragraph(f"Images analyzed: {len(per_image_results)}", body),
        Spacer(1, 10),
    ]

    table_rows = [["Assessment Field", "Status", "Confidence", "Evidence"]] + _rows_for_assessment(final_assessment)
    table = Table(table_rows, colWidths=[110, 70, 70, 255], repeatRows=1)
    table_style = TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
    )

    for idx, row in enumerate(table_rows[1:], start=1):
        color = _status_color(row[1])
        table_style.add("TEXTCOLOR", (1, idx), (1, idx), color)

    table.setStyle(table_style)
    story.append(table)
    story.append(Spacer(1, 10))

    story.append(Paragraph("Inspection Remarks", styles["Heading3"]))
    story.append(Paragraph(final_assessment.inspection_remarks.replace("\n", "<br/>"), body))
    story.append(Spacer(1, 6))

    story.append(Paragraph("Recent Field Observations", styles["Heading3"]))
    story.append(Paragraph(_bullets(final_assessment.recent_field_observations), body))
    story.append(Spacer(1, 6))

    story.append(Paragraph("Recommendations", styles["Heading3"]))
    story.append(Paragraph(_bullets(final_assessment.recommendations), body))
    story.append(Spacer(1, 6))

    story.append(Paragraph(f"Confidence Score: {final_assessment.confidence_score:.1f}%", styles["Heading3"]))

    doc.build(story)
    return buffer.getvalue()
