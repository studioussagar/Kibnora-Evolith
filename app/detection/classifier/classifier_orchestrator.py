
from app.detection.models import ChangeDetectionResult
from app.detection.classifier.rule_based_classifier import classify_change
from app.detection.classifier.llm_semantic_classifier import (
    LLMSemanticClassifier,
)


def classify_multiple_changes(
    detection_result: ChangeDetectionResult,
    llm_classifier: LLMSemanticClassifier,
) -> ChangeDetectionResult:

    for detected_change in detection_result.detected_changes:

        # Step 1: Rule-based classification
        rule_assessments = classify_change(
            parsed_change=detected_change.parsed_change
        )

        # Step 2: LLM semantic classification
        llm_assessments = llm_classifier.classify(
            parsed_change=detected_change.parsed_change
        )

        # Step 3: Temporarily store the LLM assessments
        detected_change.assessments = llm_assessments

    return detection_result
