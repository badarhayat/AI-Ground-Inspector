from __future__ import annotations

import json
from typing import Callable, Optional, Type, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from inspector.config import VISION_MODEL
from inspector.prompts import SYSTEM_PROMPT, classification_prompt, image_analysis_prompt, merge_prompt
from inspector.schemas import (
    ClassificationResult,
    FinalInspectionAssessment,
    ImageAssessment,
    InspectionBatchResult,
    PerImageAnalysis,
)
from inspector.utils import APIResponseError, PreparedImage, parse_json_model

T = TypeVar("T", bound=BaseModel)


class MineInspectionAnalyzer:
    """Service layer for image classification, analysis, and final report synthesis."""

    def __init__(self, api_key: str, model: str = VISION_MODEL, client: Optional[genai.Client] = None):
        self.model = model
        self.client = client or genai.Client(api_key=api_key)

    def run_full_inspection(
        self,
        images: list[PreparedImage],
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
    ) -> InspectionBatchResult:
        per_image_results: list[PerImageAnalysis] = []
        total_steps = len(images) * 2 + 1
        step = 0

        for image in images:
            classification = self.classify_image(image)
            step += 1
            if progress_callback:
                progress_callback(step, total_steps, f"Classified {image.filename} as {classification.category.value}.")

            analysis = self.analyze_image(image, classification)
            step += 1
            if progress_callback:
                progress_callback(step, total_steps, f"Analyzed {image.filename}.")

            per_image_results.append(
                PerImageAnalysis(
                    filename=image.filename,
                    classification=classification,
                    assessment=analysis,
                )
            )

        final = self.merge_image_analyses(per_image_results)
        step += 1
        if progress_callback:
            progress_callback(step, total_steps, "Generated final inspection assessment.")

        return InspectionBatchResult(per_image_results=per_image_results, final_assessment=final)

    def classify_image(self, image: PreparedImage) -> ClassificationResult:
        return self._call_with_schema(
            schema=ClassificationResult,
            schema_name="classification_result",
            user_prompt=classification_prompt(),
            image=image,
        )

    def analyze_image(self, image: PreparedImage, classification: ClassificationResult) -> ImageAssessment:
        return self._call_with_schema(
            schema=ImageAssessment,
            schema_name="image_assessment",
            user_prompt=image_analysis_prompt(classification.category),
            image=image,
        )

    def merge_image_analyses(self, analyses: list[PerImageAnalysis]) -> FinalInspectionAssessment:
        compiled = json.dumps([item.model_dump(mode="json") for item in analyses], indent=2)
        return self._call_with_schema(
            schema=FinalInspectionAssessment,
            schema_name="final_inspection_assessment",
            user_prompt=merge_prompt(compiled),
            image=None,
        )

    def _call_with_schema(
        self,
        schema: Type[T],
        schema_name: str,
        user_prompt: str,
        image: Optional[PreparedImage],
    ) -> T:
        base_prompt = self._build_structured_prompt(user_prompt=user_prompt, schema=schema)
        raw_text = self._request_json_text(prompt=base_prompt, schema_name=schema_name, image=image)

        try:
            return parse_json_model(raw_text, schema)
        except APIResponseError as exc:
            # Retry once only when the model output is not parseable JSON.
            if "Model returned malformed JSON." not in str(exc):
                raise

        retry_prompt = (
            f"{base_prompt}\n\n"
            "Your previous response was not valid JSON. Return ONLY valid JSON."
        )
        retry_raw_text = self._request_json_text(prompt=retry_prompt, schema_name=schema_name, image=image)
        return parse_json_model(retry_raw_text, schema)

    def _request_json_text(
        self,
        prompt: str,
        schema_name: str,
        image: Optional[PreparedImage],
    ) -> str:
        parts = [types.Part.from_text(text=prompt)]
        if image:
            parts.append(types.Part.from_bytes(data=image.data, mime_type=image.mime_type))

        contents = [types.Content(role="user", parts=parts)]

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                ),
            )
        except Exception as exc:
            raise APIResponseError(f"Gemini API request failed: {exc}") from exc

        raw_text = getattr(response, "text", "") or ""
        if not raw_text.strip():
            raise APIResponseError(
                f"Gemini response did not contain text output for schema '{schema_name}'."
            )
        return raw_text

    def _build_structured_prompt(self, user_prompt: str, schema: Type[T]) -> str:
        structure = self._json_structure_for_schema(schema)
        structure_text = json.dumps(structure, indent=2)
        return (
            f"{user_prompt}\n\n"
            "Return ONLY valid JSON matching the following structure.\n"
            f"{structure_text}"
        )

    def _json_structure_for_schema(self, schema: Type[T]) -> dict:
        if schema is ClassificationResult:
            return {
                "category": "bench|haul road|waste dump|crusher|stockpile|workshop|other",
                "confidence": 0.0,
                "rationale": "string",
            }

        if schema is ImageAssessment:
            return {
                "slope_condition": {
                    "status": "Stable|Watch|Critical",
                    "confidence": 0.0,
                    "evidence": "string",
                },
                "bench_geometry": {
                    "status": "Stable|Watch|Critical",
                    "confidence": 0.0,
                    "evidence": "string",
                },
                "waste_dump_stability": {
                    "status": "Stable|Watch|Critical",
                    "confidence": 0.0,
                    "evidence": "string",
                },
                "road_development": {
                    "status": "Stable|Watch|Critical",
                    "confidence": 0.0,
                    "evidence": "string",
                },
                "overall_rating": {
                    "status": "Stable|Watch|Critical",
                    "confidence": 0.0,
                    "evidence": "string",
                },
                "inspection_remarks": "string",
                "recent_field_observations": ["string"],
                "recommendations": ["string"],
                "confidence_score": 0.0,
            }

        if schema is FinalInspectionAssessment:
            return {
                "slope_condition": {
                    "status": "Stable|Watch|Critical",
                    "confidence": 0.0,
                    "evidence": "string",
                },
                "bench_geometry": {
                    "status": "Stable|Watch|Critical",
                    "confidence": 0.0,
                    "evidence": "string",
                },
                "waste_dump_stability": {
                    "status": "Stable|Watch|Critical",
                    "confidence": 0.0,
                    "evidence": "string",
                },
                "road_development": {
                    "status": "Stable|Watch|Critical",
                    "confidence": 0.0,
                    "evidence": "string",
                },
                "overall_rating": {
                    "status": "Stable|Watch|Critical",
                    "confidence": 0.0,
                    "evidence": "string",
                },
                "inspection_remarks": "string",
                "recent_field_observations": ["string"],
                "recommendations": ["string"],
                "confidence_score": 0.0,
            }

        raise APIResponseError(f"Unsupported schema requested: {schema.__name__}")
