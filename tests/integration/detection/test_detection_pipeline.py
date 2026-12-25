
from unittest.mock import MagicMock

import pytest

from app.events.models import CommitEvent
from app.detection.models import ChangeDetectionResult, AnalysisStatus
from app.detection.classifier.llm_semantic_classifier import LLMSemanticClassifier

import app.detection.detection_pipeline as detection_pipeline


@pytest.fixture
def mock_event():
    return MagicMock(spec=CommitEvent)


@pytest.fixture
def mock_llm_classifier():
    return MagicMock(spec=LLMSemanticClassifier)


@pytest.fixture
def detection_result():
    return ChangeDetectionResult(
        commit_id="test_commit",
        analysis_status=AnalysisStatus.COMPLETED,
    )


def test_pipeline_returns_failed_result_without_classification(
    monkeypatch,
    mock_event,
    mock_llm_classifier,
):
    failed_result = ChangeDetectionResult(
        commit_id="test_commit",
        analysis_status=AnalysisStatus.FAILED,
    )

    detect_changes_mock = MagicMock(return_value=failed_result)
    classify_mock = MagicMock()

    monkeypatch.setattr(
        detection_pipeline,
        "detect_changes",
        detect_changes_mock,
    )

    monkeypatch.setattr(
        detection_pipeline,
        "classify_multiple_changes",
        classify_mock,
    )

    result = detection_pipeline.run_detection_pipeline(
        event=mock_event,
        llm_classifier=mock_llm_classifier,
    )

    assert result is failed_result
    detect_changes_mock.assert_called_once_with(event=mock_event)
    classify_mock.assert_not_called()


@pytest.mark.parametrize(
    "status",
    [
        AnalysisStatus.COMPLETED,
        AnalysisStatus.PARTIAL,
    ],
)
def test_pipeline_classifies_successful_or_partial_detection(
    monkeypatch,
    mock_event,
    mock_llm_classifier,
    status,
):
    detection_result = ChangeDetectionResult(
        commit_id="test_commit",
        analysis_status=status,
    )

    classified_result = detection_result

    detect_changes_mock = MagicMock(return_value=detection_result)
    classify_mock = MagicMock(return_value=classified_result)

    monkeypatch.setattr(
        detection_pipeline,
        "detect_changes",
        detect_changes_mock,
    )

    monkeypatch.setattr(
        detection_pipeline,
        "classify_multiple_changes",
        classify_mock,
    )

    result = detection_pipeline.run_detection_pipeline(
        event=mock_event,
        llm_classifier=mock_llm_classifier,
    )

    assert result is classified_result

    detect_changes_mock.assert_called_once_with(event=mock_event)

    classify_mock.assert_called_once_with(
        detection_result=detection_result,
        llm_classifier=mock_llm_classifier,
    )
