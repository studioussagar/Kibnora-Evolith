from app.detection.models import ChangeDetectionResult
from app.detection.classifier.rule_based_classifier import classify_change

def classify_multiple_changes(
    detection_result: ChangeDetectionResult,
) -> ChangeDetectionResult:

    for detected_change in detection_result.detected_changes:
        assessments = classify_change(
            parsed_change=detected_change.parsed_change
        )

        detected_change.assessments = assessments

    return detection_result