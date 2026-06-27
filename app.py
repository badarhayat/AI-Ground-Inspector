from __future__ import annotations

import os
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv

from inspector.analyzer import MineInspectionAnalyzer
from inspector.config import APP_SUBTITLE, APP_TITLE, MAX_UPLOAD_IMAGES, MIN_UPLOAD_IMAGES
from inspector.report_generator import build_pdf_report
from inspector.schemas import AssessmentField, FinalInspectionAssessment
from inspector.utils import APIResponseError, InvalidImageError, PreparedImage, validate_image_bytes

load_dotenv()

st.set_page_config(page_title=APP_TITLE, page_icon="⛏️", layout="wide")

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=Source+Serif+4:wght@500;600&display=swap');

      :root {
        --bg-start: #f8fafc;
        --bg-end: #e2e8f0;
        --ink: #0f172a;
        --accent: #0b3c5d;
        --accent-soft: #dbeafe;
        --critical: #b91c1c;
        --watch: #b45309;
        --stable: #166534;
      }

      .stApp {
        font-family: 'IBM Plex Sans', 'Segoe UI', sans-serif;
        background: radial-gradient(circle at 5% 10%, #ffffff 0%, var(--bg-start) 45%, var(--bg-end) 100%);
      }

      .block-container {
        padding-top: 1.5rem;
      }

      .agi-hero {
        background: linear-gradient(135deg, #0b3c5d 0%, #123a56 55%, #1f2937 100%);
        border-radius: 16px;
        padding: 1.3rem 1.5rem;
        box-shadow: 0 10px 25px rgba(15, 23, 42, 0.18);
        color: #f8fafc;
        margin-bottom: 1rem;
      }

      .agi-hero h1 {
        font-family: 'Source Serif 4', Georgia, serif;
        font-size: 1.9rem;
        margin: 0;
      }

      .agi-hero p {
        margin: 0.45rem 0 0;
        opacity: 0.94;
      }

      .field-card {
        border: 1px solid #d1d5db;
        border-radius: 12px;
        background: #ffffff;
        padding: 0.9rem 1rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
      }

      .field-label {
        color: #334155;
        font-size: 0.84rem;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 0.2rem;
      }

      .status-pill {
        display: inline-block;
        font-weight: 700;
        border-radius: 999px;
        padding: 0.14rem 0.6rem;
        color: white;
      }

      .status-critical { background: var(--critical); }
      .status-watch { background: var(--watch); }
      .status-stable { background: var(--stable); }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    f"""
    <div class="agi-hero">
      <h1>{APP_TITLE}</h1>
      <p>{APP_SUBTITLE}</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def _status_css_class(status: str) -> str:
    if status == "Critical":
        return "status-critical"
    if status == "Watch":
        return "status-watch"
    return "status-stable"


def _assessment_card(label: str, field: AssessmentField) -> None:
    css_class = _status_css_class(field.status.value)
    st.markdown(
        f"""
        <div class="field-card">
          <div class="field-label">{label}</div>
          <span class="status-pill {css_class}">{field.status.value}</span>
          <div style="margin-top: 0.45rem;"><strong>Confidence:</strong> {field.confidence:.1f}%</div>
          <div style="margin-top: 0.25rem;"><strong>Evidence:</strong> {field.evidence}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_final_assessment(final: FinalInspectionAssessment) -> None:
    st.subheader("Inspection Assessment")

    col1, col2 = st.columns(2)
    with col1:
        _assessment_card("Slope Condition", final.slope_condition)
        _assessment_card("Bench Geometry", final.bench_geometry)
        _assessment_card("Waste Dump Stability", final.waste_dump_stability)
    with col2:
        _assessment_card("Road Development", final.road_development)
        _assessment_card("Overall Rating", final.overall_rating)

    st.markdown("### Inspection Remarks")
    st.write(final.inspection_remarks)

    st.markdown("### Recent Field Observations")
    for observation in final.recent_field_observations:
        st.write(f"- {observation}")

    st.markdown("### Recommendations")
    for recommendation in final.recommendations:
        st.write(f"- {recommendation}")

    st.metric("Confidence Score", f"{final.confidence_score:.1f}%")


def _prepare_images(uploaded_files: list) -> list[PreparedImage]:
    prepared: list[PreparedImage] = []
    for file in uploaded_files:
        prepared.append(validate_image_bytes(file.read(), file.type, file.name))
    return prepared


left, right = st.columns([1.7, 1])

with left:
    uploaded_files = st.file_uploader(
        "Upload Mine Photographs (1-20)",
        type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=True,
        help="Supported formats: JPG, PNG, WEBP",
    )

with right:
    st.markdown("#### Input Requirements")
    st.write("- 1 to 20 images")
    st.write("- Surface mine areas such as benches, roads, dumps, crusher, stockpiles, workshops")
    st.write("- Clear and representative field photos")

api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    st.error(
        "Google Gemini API key not found.\n\n"
        "Create a .env file in the project root containing:\n\n"
        "GOOGLE_API_KEY=your_actual_api_key\n\n"
        "Then restart the application."
    )

analyze_clicked = st.button("Run Inspection Analysis", type="primary", use_container_width=True)

if analyze_clicked:
    if not api_key:
        st.error(
            "Google Gemini API key not found.\n\n"
            "Create a .env file in the project root containing:\n\n"
            "GOOGLE_API_KEY=your_actual_api_key\n\n"
            "Then restart the application."
        )
        st.stop()

    if not uploaded_files:
        st.error("Please upload at least one image.")
        st.stop()

    if not (MIN_UPLOAD_IMAGES <= len(uploaded_files) <= MAX_UPLOAD_IMAGES):
        st.error(f"Please upload between {MIN_UPLOAD_IMAGES} and {MAX_UPLOAD_IMAGES} images.")
        st.stop()

    try:
        prepared_images = _prepare_images(uploaded_files)
        analyzer = MineInspectionAnalyzer(api_key=api_key)

        status_box = st.empty()
        progress_bar = st.progress(0)

        def on_progress(step: int, total_steps: int, message: str) -> None:
            progress_bar.progress(min(step / total_steps, 1.0))
            status_box.info(message)

        with st.spinner("Inspecting images and generating assessment..."):
            result = analyzer.run_full_inspection(prepared_images, progress_callback=on_progress)

        status_box.success("Inspection completed.")
        _render_final_assessment(result.final_assessment)

        with st.expander("Image Classification Summary"):
            for item in result.per_image_results:
                st.write(
                    f"- {item.filename}: {item.classification.category.value.title()} "
                    f"({item.classification.confidence:.1f}% confidence)"
                )

        pdf_bytes = build_pdf_report(result.final_assessment, result.per_image_results)
        report_name = f"ai_ground_inspection_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        st.download_button(
            "Download PDF Report",
            data=pdf_bytes,
            file_name=report_name,
            mime="application/pdf",
            use_container_width=True,
        )

    except InvalidImageError as exc:
        st.error(f"Image validation failed: {exc}")
    except APIResponseError as exc:
        st.error(f"Analysis failed: {exc}")
    except Exception as exc:
        st.error(f"Unexpected error: {exc}")
