
import json
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from app.detection.models import (
    AnalysisStatus,
    CategoryAssessment,
    ChangeCategory,
    Change_Types,
    LLMResponse,
    ParsedChange,
)
from app.detection.classifier.llm_semantic_classifier import (
    LLMSemanticClassifier,
)
from app.llm.models import LLMRequest, LLMResult, LLMTask


@pytest.fixture
def parsed_change() -> ParsedChange:
    return ParsedChange(
        path="app/api/routes.py",
        change_type=Change_Types("M"),
        language="python",
        added_symbols=["create_user"],
        removed_symbols=[],
        modified_symbols=["get_user"],
        added_imports=["fastapi.APIRouter"],
        removed_imports=[],
        analysis_status=AnalysisStatus.COMPLETED,
        errors=[],
    )


@pytest.fixture
def mock_llm_client():
    return MagicMock()


@pytest.fixture
def classifier(mock_llm_client):
    return LLMSemanticClassifier(llm_client=mock_llm_client)


@pytest.fixture
def valid_llm_response():
    return {
        "assessments": [
            {
                "category": "API",
                "confidence": 0.92,
                "reason": "The changes modify API route handlers.",
                "evidence": [
                    "app/api/routes.py",
                    "create_user",
                    "get_user",
                ],
            },
            {
                "category": "BACKEND",
                "confidence": 0.85,
                "reason": "The modified symbols are backend route handlers.",
                "evidence": [
                    "app/api/routes.py",
                    "fastapi.APIRouter",
                ],
            },
        ]
    }


@pytest.fixture
def mock_llm_result(valid_llm_response):
    return LLMResult(
        content=json.dumps(valid_llm_response),
        task=LLMTask.CLASSIFICATION,
        model="test-model",
        usage={},
    )


def test_classify_returns_category_assessments(
    classifier,
    mock_llm_client,
    parsed_change,
    mock_llm_result,
):
    mock_llm_client.generate.return_value = mock_llm_result

    result = classifier.classify(parsed_change=parsed_change)

    assert isinstance(result, list)
    assert len(result) == 2

    assert all(
        isinstance(assessment, CategoryAssessment)
        for assessment in result
    )

    assert result[0].category == ChangeCategory.API
    assert result[1].category == ChangeCategory.BACKEND


def test_classify_returns_empty_assessments(
    classifier,
    mock_llm_client,
    parsed_change,
):
    mock_llm_client.generate.return_value = LLMResult(
        content=json.dumps({"assessments": []}),
        task=LLMTask.CLASSIFICATION,
        model="test-model",
        usage={},
    )

    result = classifier.classify(parsed_change=parsed_change)

    assert result == []


def test_classify_calls_llm_client_with_correct_request(
    classifier,
    mock_llm_client,
    parsed_change,
    mock_llm_result,
):
    mock_llm_client.generate.return_value = mock_llm_result

    classifier.classify(parsed_change=parsed_change)

    mock_llm_client.generate.assert_called_once()

    request = mock_llm_client.generate.call_args.kwargs["request"]

    assert isinstance(request, LLMRequest)
    assert request.task == LLMTask.CLASSIFICATION
    assert request.response_schema is LLMResponse
    assert request.system_prompt
    assert request.prompt


def test_classify_uses_parsed_change_context(
    classifier,
    mock_llm_client,
    parsed_change,
    mock_llm_result,
):
    mock_llm_client.generate.return_value = mock_llm_result

    classifier.classify(parsed_change=parsed_change)

    request = mock_llm_client.generate.call_args.kwargs["request"]

    assert "app/api/routes.py" in request.prompt
    assert "create_user" in request.prompt


def test_classify_rejects_invalid_json(
    classifier,
    mock_llm_client,
    parsed_change,
):
    mock_llm_client.generate.return_value = LLMResult(
        content="This is not valid JSON",
        task=LLMTask.CLASSIFICATION,
        model="test-model",
        usage={},
    )

    with pytest.raises(ValidationError):
        classifier.classify(parsed_change=parsed_change)


def test_classify_rejects_invalid_assessments_structure(
    classifier,
    mock_llm_client,
    parsed_change,
):
    mock_llm_client.generate.return_value = LLMResult(
        content=json.dumps({"assessments": "not-a-list"}),
        task=LLMTask.CLASSIFICATION,
        model="test-model",
        usage={},
    )

    with pytest.raises(ValidationError):
        classifier.classify(parsed_change=parsed_change)


def test_classify_rejects_invalid_category(
    classifier,
    mock_llm_client,
    parsed_change,
):
    invalid_response = {
        "assessments": [
            {
                "category": "INVALID_CATEGORY",
                "confidence": 0.9,
                "reason": "Invalid category test.",
                "evidence": ["some evidence"],
            }
        ]
    }

    mock_llm_client.generate.return_value = LLMResult(
        content=json.dumps(invalid_response),
        task=LLMTask.CLASSIFICATION,
        model="test-model",
        usage={},
    )

    with pytest.raises(ValidationError):
        classifier.classify(parsed_change=parsed_change)


@pytest.mark.parametrize(
    "confidence",
    [-0.1, 1.1],
)
def test_classify_rejects_out_of_range_confidence(
    classifier,
    mock_llm_client,
    parsed_change,
    confidence,
):
    invalid_response = {
        "assessments": [
            {
                "category": "API",
                "confidence": confidence,
                "reason": "Confidence validation test.",
                "evidence": ["some evidence"],
            }
        ]
    }

    mock_llm_client.generate.return_value = LLMResult(
        content=json.dumps(invalid_response),
        task=LLMTask.CLASSIFICATION,
        model="test-model",
        usage={},
    )

    with pytest.raises(ValidationError):
        classifier.classify(parsed_change=parsed_change)


def test_classify_propagates_llm_provider_error(
    classifier,
    mock_llm_client,
    parsed_change,
):
    mock_llm_client.generate.side_effect = RuntimeError(
        "LLM provider unavailable"
    )

    with pytest.raises(RuntimeError, match="LLM provider unavailable"):
        classifier.classify(parsed_change=parsed_change)
