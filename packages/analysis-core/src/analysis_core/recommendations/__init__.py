"""Phase 7 engineering recommendations, testing gaps, change-impact, and roadmap engines."""

from analysis_core.recommendations.change_impact import analyze_change_impact
from analysis_core.recommendations.models import (
    ChangeImpactResult,
    ImpactEdgeRef,
    ModernizationRoadmap,
    ModernizationWave,
    RefactoringRecommendationRecord,
    RoadmapStepItem,
    TestRecommendationRecord,
)
from analysis_core.recommendations.refactoring_engine import generate_refactoring_recommendations
from analysis_core.recommendations.roadmap_generator import build_modernization_roadmap
from analysis_core.recommendations.testing_gap_engine import generate_testing_recommendations

__all__ = [
    "ChangeImpactResult",
    "ImpactEdgeRef",
    "ModernizationRoadmap",
    "ModernizationWave",
    "RefactoringRecommendationRecord",
    "RoadmapStepItem",
    "TestRecommendationRecord",
    "analyze_change_impact",
    "build_modernization_roadmap",
    "generate_refactoring_recommendations",
    "generate_testing_recommendations",
]
