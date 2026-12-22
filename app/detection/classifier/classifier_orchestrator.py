from app.detection.models import ChangeDetectionResult, AnalysisStatus
from app.detection.classifier.rule_based_classifier import classify_change
from app.detection.classifier.llm_semantic_classifier import LLMSemanticClassifier
from app.detection.classifier.assessment_reconciler import reconcile_assessments
from app.llm.exceptions import LLMResponseError,LLMProviderError,LLMTimeoutError


def classify_multiple_changes(detection_result: ChangeDetectionResult, llm_classifier: LLMSemanticClassifier,) -> ChangeDetectionResult:

    llm_failure_occurred = False

    for detected_change in detection_result.detected_changes:
        rule_assessments = classify_change(
            parsed_change=detected_change.parsed_change
        )
        try:
            llm_assessments = llm_classifier.classify(
                parsed_change=detected_change.parsed_change
            )
        except (LLMTimeoutError,LLMResponseError,LLMProviderError) as e:
            llm_assessments = []
            detection_result.errors.append(f"LLM classification failed for {detected_change.path}: {e}")
            llm_failure_occurred = True



        reconciled_assessments = reconcile_assessments(
            rule_assessments=rule_assessments,
            llm_assessments=llm_assessments,
        )
        
        detected_change.assessments = reconciled_assessments

    if (llm_failure_occurred and detection_result.analysis_status == AnalysisStatus.COMPLETED):
        detection_result.analysis_status = AnalysisStatus.PARTIAL

    return detection_result
