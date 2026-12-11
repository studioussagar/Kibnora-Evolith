import pytest
from pydantic import ValidationError

from app.detection.models import (ChangeDetectionResult, 
                                  DetectedChange, 
                                  ParsedChange, 
                                  AnalysisStatus, 
                                  CategoryAssessment,
                                  ChangeCategory)
from app.events.models import Change_Types


def test_parsed_change_valid():
    parsed = ParsedChange(
        path= "app/api/routes.py",
        change_type= Change_Types.M,
        language="python",
        added_symbols= ["create_user"],
        removed_symbols= ["old_user"],
        modified_symbols= ["get_user"],
        added_imports= ["fastapi"],
        removed_imports= ["flask"],
    )

    assert parsed.path == "app/api/routes.py"
    assert parsed.change_type == Change_Types.M
    assert parsed.language == "python"
    assert parsed.added_symbols == ["create_user"]

def test_parsed_change_defaults():
    parsed = ParsedChange(
        path= "README.md",
        change_type= Change_Types.A
    )

    assert parsed.path == "README.md"
    assert parsed.change_type == Change_Types.A
    assert parsed.language is None
    assert parsed.old_path is None
    assert parsed.added_symbols == []
    assert parsed.removed_symbols == []
    assert parsed.modified_symbols == []
    assert parsed.added_imports == []
    assert parsed.removed_imports == []

def test_parsed_invalid_change():
    with pytest.raises(ValidationError):
        ParsedChange(
        path= "README.md",
        change_type= "INVALID"
    )

def test_change_category_valid():
    assert ChangeCategory.API == "API"
    assert ChangeCategory.SECURITY == "SECURITY"

def test_change_category_invalid():
    with pytest.raises(ValueError):
        ChangeCategory("UNKNOWN")

def test_category_assessment_valid():
    assessment = CategoryAssessment(
        category= ChangeCategory.API,
        confidence= 0.85,
        reason= "API endpoint Identified",
        evidence= ["New Endpoint Detected"]
    )

    assert assessment.category == ChangeCategory.API
    assert assessment.confidence == 0.85
    assert assessment.reason is not None


@pytest.mark.parametrize("confidence", [0.0, 0.5, 1.0])
def test_category_assessment_valid_confidence(confidence):
    assessment = CategoryAssessment(
        category= ChangeCategory.SECURITY,
        confidence= confidence,
        reason= "Security Related Changes"
    )

    assert assessment.confidence == confidence

@pytest.mark.parametrize("confidence", [-0.1, -1.5, 2.0])
def test_category_assessment_invalid_confidence(confidence):
    with pytest.raises(ValidationError):
        CategoryAssessment(
            category= ChangeCategory.ARCHITECTURE,
            confidence= confidence,
            reason= "Invalid Confidence"
        )

def test_detected_change_valid():
    parsed = ParsedChange(
        path="app/api/routes.py",
        change_type= Change_Types.A,
        language= "python"
    )

    assessment = CategoryAssessment(
        category= ChangeCategory.API,
        confidence= 0.95,
        reason= "API Endpoint Found",
    )

    detected = DetectedChange(
        path="app/api/routes.py",
        change_type= Change_Types.A,
        parsed_change= parsed,
        assessments= [assessment],
    )

    assert detected.path == "app/api/routes.py"
    assert len(detected.assessments) == 1
    assert detected.parsed_change.language == "python"

def test_detected_change_multiple_categories():
    parsed = ParsedChange(
        path="app/api/auth.py",
        change_type=Change_Types.M,
    )

    assessments = [
        CategoryAssessment(
            category=ChangeCategory.API,
            confidence=0.95,
            reason="API endpoint modified",
        ),
        CategoryAssessment(
            category=ChangeCategory.SECURITY,
            confidence=0.90,
            reason="Authentication logic modified",
        ),
    ]

    detected = DetectedChange(
        path="app/api/auth.py",
        change_type=Change_Types.M,
        parsed_change=parsed,
        assessments=assessments,
    )

    assert len(detected.assessments) == 2
    assert detected.assessments[0].category == ChangeCategory.API
    assert detected.assessments[1].category == ChangeCategory.SECURITY

@pytest.mark.parametrize(
    "status",
    [
        AnalysisStatus.COMPLETED,
        AnalysisStatus.PARTIAL,
        AnalysisStatus.FAILED,
    ],
)
def test_analysis_status_valid(status):
    assert status.value in ["completed", "partial", "failed"]

def test_analysis_status_invalid():
    with pytest.raises(ValueError):
        AnalysisStatus("unknown")

def test_change_detection_result_valid():
    result = ChangeDetectionResult(
        commit_id="abc123",
        detected_changes=[],
        analysis_status=AnalysisStatus.COMPLETED,
    )

    assert result.commit_id == "abc123"
    assert result.detected_changes == []
    assert result.analysis_status == AnalysisStatus.COMPLETED
    assert result.unclassified_files == []
    assert result.errors == []

def test_change_detection_result_with_changes():
    parsed = ParsedChange(
        path="app/main.py",
        change_type=Change_Types.M,
        language="python",
    )

    detected = DetectedChange(
        path="app/main.py",
        change_type=Change_Types.M,
        parsed_change=parsed,
        assessments=[
            CategoryAssessment(
                category=ChangeCategory.BACKEND,
                confidence=0.88,
                reason="Backend logic modified",
            )
        ],
    )

    result = ChangeDetectionResult(
        commit_id="abc123",
        detected_changes=[detected],
        analysis_status=AnalysisStatus.COMPLETED,
    )

    assert len(result.detected_changes) == 1
    assert result.detected_changes[0].path == "app/main.py"