"""
PDF Screening Report Generator using ReportLab.

Generates a downloadable academic screening report containing:
- Prominent non-diagnostic disclaimer
- Sample patient metadata and screening date
- Predicted DR class and 5-class probability table
- Original retinal image and Grad-CAM overlay side by side
- Screening guidance and Grad-CAM interpretation limitation note
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.app.core.config import settings
from backend.app.models.models import Screening
from backend.app.services.screening_service import (
    DISCLAIMER_TEXT,
    DR_CLASS_LABELS,
    GRADCAM_EXPLANATION,
)


def generate_screening_pdf(screening: Screening) -> Path:
    """Build and save a PDF report for the given Screening ORM object."""
    reports_dir = Path(settings.STORAGE_DIR) / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = reports_dir / f"screening_report_{screening.id}.pdf"

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=6,
    )
    warn_style = ParagraphStyle(
        "DisclaimerStyle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#92400e"),
        backColor=colors.HexColor("#fef3c7"),
        borderPadding=6,
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "SectionTitle",
        parent=styles["Heading3"],
        fontSize=11,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9.5, leading=13)

    story = [
        Paragraph("Explainable AI Diabetic Retinopathy Screening Report", title_style),
        Paragraph(f"<b>IMPORTANT DISCLAIMER:</b> {DISCLAIMER_TEXT}", warn_style),
        Paragraph("Patient / Sample Details", section_style),
    ]

    patient = screening.patient
    meta_rows = [
        ["Sample / Patient ID:", patient.patient_code, "Screening ID:", f"#{screening.id}"],
        ["Sample Name:", patient.full_name, "Screening Date (UTC):", screening.screened_at.strftime("%Y-%m-%d %H:%M")],
        ["Age / Sex:", f"{patient.age} yrs / {patient.sex}", "Location (Synthetic):", patient.village_or_district],
        ["Model Version:", screening.model_version.version_tag, "Image Quality:", screening.image_quality_status.upper()],
    ]
    meta_table = Table(meta_rows, colWidths=[38 * mm, 48 * mm, 42 * mm, 46 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.extend([meta_table, Spacer(1, 8)])

    story.append(Paragraph("AI Screening Prediction", section_style))
    story.append(
        Paragraph(
            f"<b>Predicted Category:</b> Class {screening.predicted_class} — {screening.predicted_label} "
            f"(Top Probability: {screening.confidence_score * 100:.1f}%)",
            body_style,
        )
    )
    story.append(Spacer(1, 4))

    probs = [
        screening.prob_class_0,
        screening.prob_class_1,
        screening.prob_class_2,
        screening.prob_class_3,
        screening.prob_class_4,
    ]
    prob_rows = [["DR Category", "Probability (%)"]]
    for idx, prob in enumerate(probs):
        prob_rows.append([f"Class {idx}: {DR_CLASS_LABELS[idx]}", f"{prob * 100:.2f}%"])

    prob_table = Table(prob_rows, colWidths=[110 * mm, 64 * mm])
    prob_table.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.extend([prob_table, Spacer(1, 8)])

    story.append(Paragraph("Retinal Image & Grad-CAM Explainability Overlay", section_style))
    orig_path = Path(screening.original_image_path)
    grad_path = Path(screening.gradcam_image_path)
    if orig_path.exists() and grad_path.exists():
        img_table = Table(
            [
                [
                    Paragraph("<b>Preprocessed Original</b>", body_style),
                    Paragraph("<b>Grad-CAM Attention Overlay</b>", body_style),
                ],
                [
                    Image(str(orig_path), width=75 * mm, height=75 * mm),
                    Image(str(grad_path), width=75 * mm, height=75 * mm),
                ],
            ],
            colWidths=[87 * mm, 87 * mm],
        )
        img_table.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(img_table)
    else:
        story.append(Paragraph("<i>Image files unavailable on storage disk.</i>", body_style))

    story.extend(
        [
            Spacer(1, 6),
            Paragraph("Screening Guidance", section_style),
            Paragraph(screening.screening_guidance, body_style),
            Paragraph("Grad-CAM Interpretation Note", section_style),
            Paragraph(GRADCAM_EXPLANATION, body_style),
        ]
    )

    doc.build(story)
    return pdf_path
