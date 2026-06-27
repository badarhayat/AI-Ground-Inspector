from __future__ import annotations

from inspector.schemas import ImageCategory


SYSTEM_PROMPT = """
You are an expert mine safety inspector assistant specialized in surface mine geotechnical and operational safety.
Always prioritize factual, observable evidence from images.
Never infer details that are not visible.
""".strip()


def classification_prompt() -> str:
    return (
        "Classify the mine scene in this image into one category only: "
        "bench, haul road, waste dump, crusher, stockpile, workshop, or other. "
        "Base your decision only on visible evidence."
    )


CATEGORY_GUIDANCE = {
    ImageCategory.BENCH: (
        "Focus on bench face condition, berm width, scaling signs, rill erosion, water seepage, and visible instability indicators."
    ),
    ImageCategory.HAUL_ROAD: (
        "Focus on road width, gradient, drainage, edge protection, rutting, potholes, loose material, and traffic safety controls."
    ),
    ImageCategory.WASTE_DUMP: (
        "Focus on dump slope angle, crest condition, toe stability, erosion, drainage, and evidence of sloughing or movement."
    ),
    ImageCategory.CRUSHER: (
        "Focus on guarding, housekeeping, dust control, access safety, and signs of mechanical or structural risk."
    ),
    ImageCategory.STOCKPILE: (
        "Focus on stockpile slope condition, loading areas, dozer/loader access paths, and risk of material collapse."
    ),
    ImageCategory.WORKSHOP: (
        "Focus on housekeeping, fire controls, signage, pedestrian segregation, and equipment maintenance safety."
    ),
    ImageCategory.OTHER: (
        "Focus on general visible mine safety hazards and any geotechnical, traffic, or operational concerns in view."
    ),
}


def image_analysis_prompt(category: ImageCategory) -> str:
    guidance = CATEGORY_GUIDANCE[category]
    return (
        f"Analyze this image as category: {category.value}. "
        f"{guidance} "
        "Provide a complete safety assessment with ratings for slope condition, bench geometry, waste dump stability, road development, and overall rating. "
        "If a field is not clearly visible, assign a cautious status with lower confidence and explain why. "
        "Include concise inspection remarks, recent field observations, recommendations, and confidence score (0-100)."
    )


def merge_prompt(compiled_assessments_json: str) -> str:
    return (
        "You are combining multiple mine image assessments into one final inspection. "
        "Use conservative engineering judgment: prioritize critical findings. "
        "Do not average away severe risks. "
        "Return one final structured assessment using only the provided analyses.\n\n"
        f"Per-image analyses:\n{compiled_assessments_json}"
    )
