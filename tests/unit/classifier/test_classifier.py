import pytest
from unittest.mock import Mock

from app.detection.classifier.rule_based_classifier import (
    classify_change,
)
from app.detection.classifier.classifier_orchestrator import classify_multiple_changes


from app.detection.models import (
    ParsedChange,
    CategoryAssessment,
    ChangeCategory,
    ChangeDetectionResult,
    DetectedChange,
    AnalysisStatus,
)

from app.events.models import Change_Types


# --------------------------------------------------
# Test Helper
# --------------------------------------------------

def create_parsed_change(
    path: str,
    language: str = "Python",
    added_symbols: list[str] | None = None,
    removed_symbols: list[str] | None = None,
    modified_symbols: list[str] | None = None,
    added_imports: list[str] | None = None,
    removed_imports: list[str] | None = None,
) -> ParsedChange:

    return ParsedChange(
        path=path,
        change_type=Change_Types.M,
        language=language,
        added_symbols=added_symbols or [],
        removed_symbols=removed_symbols or [],
        modified_symbols=modified_symbols or [],
        added_imports=added_imports or [],
        removed_imports=removed_imports or [],
        analysis_status=AnalysisStatus.COMPLETED,
        errors=[],
    )


def get_categories(
    assessments: list[CategoryAssessment],
) -> set[ChangeCategory]:

    return {
        assessment.category
        for assessment in assessments
    }


def get_assessment(
    assessments: list[CategoryAssessment],
    category: ChangeCategory,
) -> CategoryAssessment:

    return next(
        assessment
        for assessment in assessments
        if assessment.category == category
    )


# --------------------------------------------------
# API Classification Tests
# --------------------------------------------------

def test_classify_api_file_path():

    parsed_change = create_parsed_change(
        path="app/api/routes.py"
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.API in get_categories(result)

    assessment = get_assessment(
        result,
        ChangeCategory.API,
    )

    assert assessment.confidence == 0.95
    assert parsed_change.path in assessment.evidence


def test_classify_api_using_changed_symbols():

    parsed_change = create_parsed_change(
        path="app/service.py",
        modified_symbols=["endpoint"],
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.API in get_categories(result)

    assessment = get_assessment(
        result,
        ChangeCategory.API,
    )

    assert assessment.confidence == 0.85


# --------------------------------------------------
# DATABASE Classification Tests
# --------------------------------------------------

def test_classify_database_using_file_path():

    parsed_change = create_parsed_change(
        path="app/database/models.py"
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.DATABASE in get_categories(result)

    assessment = get_assessment(
        result,
        ChangeCategory.DATABASE,
    )

    assert assessment.confidence == 0.95


def test_classify_database_using_imports():

    parsed_change = create_parsed_change(
        path="app/services/payment.py",
        added_imports=["sqlalchemy"],
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.DATABASE in get_categories(result)

    assessment = get_assessment(
        result,
        ChangeCategory.DATABASE,
    )

    assert assessment.confidence == 0.85
    assert "sqlalchemy" in assessment.evidence


def test_classify_database_using_symbols():

    parsed_change = create_parsed_change(
        path="app/services/payment.py",
        modified_symbols=["session.commit"],
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.DATABASE in get_categories(result)

    assessment = get_assessment(
        result,
        ChangeCategory.DATABASE,
    )

    assert assessment.confidence == 0.85


# --------------------------------------------------
# SECURITY Classification Tests
# --------------------------------------------------

def test_classify_security_using_file_path():

    parsed_change = create_parsed_change(
        path="app/security/authentication.py"
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.SECURITY in get_categories(result)

    assessment = get_assessment(
        result,
        ChangeCategory.SECURITY,
    )

    assert assessment.confidence == 0.95


def test_classify_security_using_imports():

    parsed_change = create_parsed_change(
        path="app/services/user_service.py",
        added_imports=["authentication"],
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.SECURITY in get_categories(result)

    assessment = get_assessment(
        result,
        ChangeCategory.SECURITY,
    )

    assert assessment.confidence == 0.85


def test_classify_security_using_symbols():

    parsed_change = create_parsed_change(
        path="app/services/user_service.py",
        modified_symbols=["authenticate_user"],
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.SECURITY in get_categories(result)

    assessment = get_assessment(
        result,
        ChangeCategory.SECURITY,
    )

    assert assessment.confidence == 0.85


def test_security_category_is_not_duplicated():

    parsed_change = create_parsed_change(
        path="app/security/authentication.py",
        added_imports=["authentication"],
        modified_symbols=["authenticate_user"],
    )

    result = classify_change(parsed_change)

    security_assessments = [
        assessment
        for assessment in result
        if assessment.category == ChangeCategory.SECURITY
    ]

    assert len(security_assessments) == 1

    # Strongest matching confidence should be retained.
    assert security_assessments[0].confidence == 0.95


# --------------------------------------------------
# ARCHITECTURE Classification Tests
# --------------------------------------------------

def test_classify_architecture_file():

    parsed_change = create_parsed_change(
        path="app/orchestration/orchestrator.py"
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.ARCHITECTURE in get_categories(result)

    assessment = get_assessment(
        result,
        ChangeCategory.ARCHITECTURE,
    )

    assert assessment.confidence == 0.95


# --------------------------------------------------
# CONFIGURATION Classification Tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "path",
    [
        ".env",
        "config.py",
        "settings.py",
        "config.json",
        "config.yaml",
        "app/configuration/settings.py",
    ],
)
def test_classify_configuration_files(path):

    parsed_change = create_parsed_change(
        path=path
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.CONFIGURATION in get_categories(result)


# --------------------------------------------------
# DEPENDENCY Classification Tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "path",
    [
        "requirements.txt",
        "pyproject.toml",
        "package.json",
        "package-lock.json",
        "poetry.lock",
        "pom.xml",
        "build.gradle",
    ],
)
def test_classify_dependency_files(path):

    parsed_change = create_parsed_change(
        path=path
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.DEPENDENCY in get_categories(result)


# --------------------------------------------------
# TESTING Classification Tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "path",
    [
        "tests/test_service.py",
        "test_auth.py",
        "app/service_test.py",
        "frontend/component.spec.ts",
    ],
)
def test_classify_testing_files(path):

    parsed_change = create_parsed_change(
        path=path
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.TESTING in get_categories(result)


# --------------------------------------------------
# DOCUMENTATION Classification Tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "path",
    [
        "README.md",
        "docs/architecture.md",
        "documentation/guide.rst",
        "docs/notes.txt",
    ],
)
def test_classify_documentation_files(path):

    parsed_change = create_parsed_change(
        path=path
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.DOCUMENTATION in get_categories(result)


# --------------------------------------------------
# FRONTEND Classification Tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "path",
    [
        "frontend/App.tsx",
        "components/Button.jsx",
        "styles/main.css",
        "frontend/index.html",
        "frontend/App.vue",
    ],
)
def test_classify_frontend_files(path):

    parsed_change = create_parsed_change(
        path=path,
        language="TypeScript",
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.FRONTEND in get_categories(result)


# --------------------------------------------------
# BACKEND Classification Tests
# --------------------------------------------------

def test_classify_backend_using_path():

    parsed_change = create_parsed_change(
        path="app/backend/service.py"
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.BACKEND in get_categories(result)

    assessment = get_assessment(
        result,
        ChangeCategory.BACKEND,
    )

    assert assessment.confidence == 0.95


def test_classify_backend_using_language():

    parsed_change = create_parsed_change(
        path="app/service.py"
    )

    result = classify_change(parsed_change)

    assert ChangeCategory.BACKEND in get_categories(result)

    assessment = get_assessment(
        result,
        ChangeCategory.BACKEND,
    )

    assert assessment.confidence == 0.55


# --------------------------------------------------
# Multiple Category Tests
# --------------------------------------------------

def test_classify_file_into_multiple_categories():

    parsed_change = create_parsed_change(
        path="app/api/authentication.py",
        modified_symbols=["authenticate_user"],
    )

    result = classify_change(parsed_change)

    categories = get_categories(result)

    assert ChangeCategory.API in categories
    assert ChangeCategory.SECURITY in categories
    assert ChangeCategory.BACKEND in categories


# --------------------------------------------------
# Empty / Unknown Classification Tests
# --------------------------------------------------

def test_classify_unknown_file_returns_empty_list():

    parsed_change = create_parsed_change(
        path="assets/image.bin",
        language="Unknown",
    )

    result = classify_change(parsed_change)

    assert result == []


# --------------------------------------------------
# Assessment Validation Tests
# --------------------------------------------------

def test_all_confidence_scores_are_within_valid_range():

    parsed_change = create_parsed_change(
        path="app/api/authentication.py",
        added_imports=["sqlalchemy"],
        modified_symbols=["authenticate_user"],
    )

    result = classify_change(parsed_change)

    for assessment in result:

        assert 0.0 <= assessment.confidence <= 1.0


def test_all_assessments_have_reason_and_evidence():

    parsed_change = create_parsed_change(
        path="app/api/authentication.py",
        modified_symbols=["authenticate_user"],
    )

    result = classify_change(parsed_change)

    for assessment in result:

        assert assessment.reason
        assert assessment.evidence


def test_no_duplicate_categories_in_assessments():

    parsed_change = create_parsed_change(
        path="app/api/authentication.py",
        added_imports=["authentication"],
        modified_symbols=["authenticate_user"],
    )

    result = classify_change(parsed_change)

    categories = [
        assessment.category
        for assessment in result
    ]

    assert len(categories) == len(set(categories))


# --------------------------------------------------
# classify_multiple_changes Tests
# --------------------------------------------------

def test_classify_multiple_changes_populates_assessments():

    llm_classifier = Mock()
    llm_classifier.classify.return_value = []

    parsed_change = create_parsed_change(
        path="app/api/routes.py"
    )

    detected_change = DetectedChange(
        path=parsed_change.path,
        change_type=parsed_change.change_type,
        parsed_change=parsed_change,
        assessments=[],
    )

    detection_result = ChangeDetectionResult(
        commit_id="commit123",
        detected_changes=[detected_change],
        unclassified_files=[],
        analysis_status=AnalysisStatus.COMPLETED,
        errors=[],
    )

    result = classify_multiple_changes(detection_result = detection_result, llm_classifier= llm_classifier)

    assert result is detection_result

    assert (
        ChangeCategory.API
        in get_categories(
            result.detected_changes[0].assessments
        )
    )


def test_classify_multiple_changes_preserves_analysis_status():

    llm_classifier = Mock()
    llm_classifier.classify.return_value = []
    
    parsed_change = create_parsed_change(
        path="app/api/routes.py"
    )

    detected_change = DetectedChange(
        path=parsed_change.path,
        change_type=parsed_change.change_type,
        parsed_change=parsed_change,
        assessments=[],
    )

    detection_result = ChangeDetectionResult(
        commit_id="commit123",
        detected_changes=[detected_change],
        unclassified_files=["broken.py"],
        analysis_status=AnalysisStatus.PARTIAL,
        errors=["Parser failed"],
    )

    result = classify_multiple_changes(detection_result = detection_result, llm_classifier= llm_classifier)

    assert result.analysis_status == AnalysisStatus.PARTIAL
    assert result.unclassified_files == ["broken.py"]
    assert result.errors == ["Parser failed"]


def test_classify_multiple_changes_handles_empty_result():

    llm_classifier = Mock()
    llm_classifier.classify.return_value = []

    detection_result = ChangeDetectionResult(
        commit_id="commit123",
        detected_changes=[],
        unclassified_files=[],
        analysis_status=AnalysisStatus.COMPLETED,
        errors=[],
    )

    result = classify_multiple_changes(detection_result = detection_result, llm_classifier = llm_classifier)

    assert result.detected_changes == []
    assert result.analysis_status == AnalysisStatus.COMPLETED


def test_classify_multiple_changes_handles_multiple_files():

    llm_classifier = Mock()
    llm_classifier.classify.return_value = []

    parsed_api = create_parsed_change(
        path="app/api/routes.py"
    )

    parsed_database = create_parsed_change(
        path="app/database/models.py"
    )

    detected_changes = [
        DetectedChange(
            path=parsed_api.path,
            change_type=parsed_api.change_type,
            parsed_change=parsed_api,
            assessments=[],
        ),
        DetectedChange(
            path=parsed_database.path,
            change_type=parsed_database.change_type,
            parsed_change=parsed_database,
            assessments=[],
        ),
    ]

    detection_result = ChangeDetectionResult(
        commit_id="commit123",
        detected_changes=detected_changes,
        unclassified_files=[],
        analysis_status=AnalysisStatus.COMPLETED,
        errors=[],
    )

    result = classify_multiple_changes(detection_result = detection_result, llm_classifier= llm_classifier)

    assert len(result.detected_changes) == 2

    assert (
        ChangeCategory.API
        in get_categories(result.detected_changes[0].assessments)
    )

    assert (
        ChangeCategory.DATABASE
        in get_categories(result.detected_changes[1].assessments)
    )