from __future__ import annotations

from enum import Enum
from typing import List

from pydantic import BaseModel, ConfigDict, Field


class SafetyRating(str, Enum):
    STABLE = "Stable"
    WATCH = "Watch"
    CRITICAL = "Critical"


class ImageCategory(str, Enum):
    BENCH = "bench"
    HAUL_ROAD = "haul road"
    WASTE_DUMP = "waste dump"
    CRUSHER = "crusher"
    STOCKPILE = "stockpile"
    WORKSHOP = "workshop"
    OTHER = "other"


class AssessmentField(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: SafetyRating
    confidence: float = Field(
        ge=0,
        le=100,
        description="Confidence percentage",
    )
    evidence: str = Field(min_length=5, max_length=1000)


class ClassificationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: ImageCategory
    confidence: float = Field(
        ge=0,
        le=100,
        description="Confidence percentage",
    )
    rationale: str = Field(min_length=5, max_length=500)


class ImageAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slope_condition: AssessmentField
    bench_geometry: AssessmentField
    waste_dump_stability: AssessmentField
    road_development: AssessmentField
    overall_rating: AssessmentField
    inspection_remarks: str = Field(min_length=10, max_length=2000)
    recent_field_observations: List[str] = Field(min_length=1, max_length=20)
    recommendations: List[str] = Field(min_length=1, max_length=20)
    confidence_score: float = Field(ge=0.0, le=100.0)


class PerImageAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    filename: str = Field(min_length=1, max_length=255)
    classification: ClassificationResult
    assessment: ImageAssessment


class FinalInspectionAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slope_condition: AssessmentField
    bench_geometry: AssessmentField
    waste_dump_stability: AssessmentField
    road_development: AssessmentField
    overall_rating: AssessmentField
    inspection_remarks: str = Field(min_length=10, max_length=3000)
    recent_field_observations: List[str] = Field(min_length=1, max_length=30)
    recommendations: List[str] = Field(min_length=1, max_length=30)
    confidence_score: float = Field(ge=0.0, le=100.0)


class InspectionBatchResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    per_image_results: List[PerImageAnalysis] = Field(min_length=1)
    final_assessment: FinalInspectionAssessment
