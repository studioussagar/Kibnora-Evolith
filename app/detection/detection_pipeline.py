
from app.events.models import CommitEvent
from app.detection.models import ChangeDetectionResult, AnalysisStatus
from app.detection.change_detector import detect_changes
from app.detection.classifier.classifier_orchestrator import classify_multiple_changes
from app.detection.classifier.llm_semantic_classifier import LLMSemanticClassifier


def run_detection_pipeline(event: CommitEvent, llm_classifier: LLMSemanticClassifier) -> ChangeDetectionResult:

    detection_result = detect_changes(event=event)

    if detection_result.analysis_status == AnalysisStatus.FAILED:
        return detection_result

    classified_result = classify_multiple_changes(
        detection_result=detection_result,
        llm_classifier=llm_classifier,
    )

    return classified_result
