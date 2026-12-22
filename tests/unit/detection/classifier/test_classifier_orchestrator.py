
from unittest.mock import MagicMock, call, patch

import pytest

from app.detection.models import AnalysisStatus
from app.detection.classifier.classifier_orchestrator import (
    classify_multiple_changes,
)
from app.llm.exceptions import (
    LLMResponseError,
    LLMProviderError,
    LLMTimeoutError,
)


@pytest.fixture
def make_detection_result():
    """Create a mock detection result containing detected changes."""

    def _make_result(paths):
        detection_result = MagicMock()
        detection_result.analysis_status = AnalysisStatus.COMPLETED
        detection_result.errors = []

        detected_changes = []

        for path in paths:
            detected_change = MagicMock()
            detected_change.path = path
            detected_change.parsed_change = MagicMock()
            detected_change.assessments = []

            detected_changes.append(detected_change)

        detection_result.detected_changes = detected_changes

        return detection_result

    return _make_result


def test_llm_failure_records_error_with_file_path(make_detection_result):
    detection_result = make_detection_result(["app/api/routes.py"])

    rule_assessments = [MagicMock()]

    llm_classifier = MagicMock()
    llm_classifier.classify.side_effect = LLMProviderError(
        "Provider unavailable"
    )

    with patch(
        "app.detection.classifier.classifier_orchestrator.classify_change",
        return_value=rule_assessments,
    ), patch(
        "app.detection.classifier.classifier_orchestrator.reconcile_assessments",
        return_value=rule_assessments,
    ) as mock_reconciler:

        result = classify_multiple_changes(
            detection_result=detection_result,
            llm_classifier=llm_classifier,
        )

    assert len(result.errors) == 1
    assert "app/api/routes.py" in result.errors[0]
    assert "Provider unavailable" in result.errors[0]

    mock_reconciler.assert_called_once_with(
        rule_assessments=rule_assessments,
        llm_assessments=[],
    )


def test_llm_failure_preserves_rule_assessments(make_detection_result):
    detection_result = make_detection_result(["app/api/routes.py"])

    rule_assessments = [MagicMock()]

    llm_classifier = MagicMock()
    llm_classifier.classify.side_effect = LLMTimeoutError(
        "Request timed out"
    )

    with patch(
        "app.detection.classifier.classifier_orchestrator.classify_change",
        return_value=rule_assessments,
    ), patch(
        "app.detection.classifier.classifier_orchestrator.reconcile_assessments",
        return_value=rule_assessments,
    ):

        result = classify_multiple_changes(
            detection_result=detection_result,
            llm_classifier=llm_classifier,
        )

    assert (
        result.detected_changes[0].assessments
        == rule_assessments
    )


def test_llm_failure_changes_status_to_partial(make_detection_result):
    detection_result = make_detection_result(["app/api/routes.py"])
    

    llm_classifier = MagicMock()
    llm_classifier.classify.side_effect = LLMResponseError(
        "Invalid response"
    )

    with patch(
        "app.detection.classifier.classifier_orchestrator.classify_change",
        return_value=[],
    ), patch(
        "app.detection.classifier.classifier_orchestrator.reconcile_assessments",
        return_value=[],
    ):

        result = classify_multiple_changes(
            detection_result=detection_result,
            llm_classifier=llm_classifier,
        )
    
    assert result.analysis_status == AnalysisStatus.PARTIAL


def test_processing_continues_after_llm_failure(make_detection_result):
    detection_result = make_detection_result(
        [
            "app/api/routes.py",
            "app/models/user.py",
        ]
    )

    llm_classifier = MagicMock()

    llm_classifier.classify.side_effect = [
        LLMProviderError("Provider unavailable"),
        [],
    ]

    with patch(
        "app.detection.classifier.classifier_orchestrator.classify_change",
        return_value=[],
    ), patch(
        "app.detection.classifier.classifier_orchestrator.reconcile_assessments",
        return_value=[],
    ):

        result = classify_multiple_changes(
            detection_result=detection_result,
            llm_classifier=llm_classifier,
        )

    assert llm_classifier.classify.call_count == 2

    assert len(result.errors) == 1
    assert "app/api/routes.py" in result.errors[0]

    assert result.analysis_status == AnalysisStatus.PARTIAL


def test_failed_status_is_not_overwritten(make_detection_result):
    detection_result = make_detection_result(["app/api/routes.py"])
    detection_result.analysis_status = AnalysisStatus.FAILED

    llm_classifier = MagicMock()
    llm_classifier.classify.side_effect = LLMProviderError(
        "Provider unavailable"
    )

    with patch(
        "app.detection.classifier.classifier_orchestrator.classify_change",
        return_value=[],
    ), patch(
        "app.detection.classifier.classifier_orchestrator.reconcile_assessments",
        return_value=[],
    ):

        result = classify_multiple_changes(
            detection_result=detection_result,
            llm_classifier=llm_classifier,
        )

    assert result.analysis_status == AnalysisStatus.FAILED


def test_llm_classifier_not_called_when_no_changes_exist(
    make_detection_result,
):
    detection_result = make_detection_result([])

    llm_classifier = MagicMock()

    result = classify_multiple_changes(
        detection_result=detection_result,
        llm_classifier=llm_classifier,
    )

    llm_classifier.classify.assert_not_called()

    assert result.errors == []
    assert result.analysis_status == AnalysisStatus.COMPLETED
