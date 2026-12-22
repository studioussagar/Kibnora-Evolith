
import pytest

from app.detection.models import (
    CategoryAssessment,
    ChangeCategory,
)
from app.detection.classifier.assessment_reconciler import (
    reconcile_assessments,
)


def create_assessment(
    category: ChangeCategory,
    confidence: float,
    reason: str,
    evidence: list[str],
) -> CategoryAssessment:
    """
    Helper function to create CategoryAssessment objects.
    """
    return CategoryAssessment(
        category=category,
        confidence=confidence,
        reason=reason,
        evidence=evidence,
    )


def test_empty_inputs_return_empty_list():
    result = reconcile_assessments(
        rule_assessments=[],
        llm_assessments=[],
    )

    assert result == []


def test_rule_assessments_are_preserved():
    rule_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.85,
            reason="API endpoint changed",
            evidence=["app/routes.py"],
        )
    ]

    result = reconcile_assessments(
        rule_assessments=rule_assessments,
        llm_assessments=[],
    )

    assert len(result) == 1
    assert result[0].category == ChangeCategory.API
    assert result[0].confidence == 0.85
    assert result[0].evidence == ["app/routes.py"]


def test_llm_assessments_are_preserved():
    llm_assessments = [
        create_assessment(
            category=ChangeCategory.SECURITY,
            confidence=0.81,
            reason="Security validation changed",
            evidence=["app/security.py"],
        )
    ]

    result = reconcile_assessments(
        rule_assessments=[],
        llm_assessments=llm_assessments,
    )

    assert len(result) == 1
    assert result[0].category == ChangeCategory.SECURITY
    assert result[0].confidence == 0.81
    assert result[0].evidence == ["app/security.py"]


def test_unique_categories_from_both_sources_are_returned():
    rule_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.85,
            reason="API changed",
            evidence=["app/routes.py"],
        )
    ]

    llm_assessments = [
        create_assessment(
            category=ChangeCategory.SECURITY,
            confidence=0.81,
            reason="Security changed",
            evidence=["app/security.py"],
        )
    ]

    result = reconcile_assessments(
        rule_assessments=rule_assessments,
        llm_assessments=llm_assessments,
    )

    result_categories = {assessment.category for assessment in result}

    assert result_categories == {
        ChangeCategory.API,
        ChangeCategory.SECURITY,
    }

    assert len(result) == 2


def test_duplicate_categories_are_merged():
    rule_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.85,
            reason="API endpoint changed",
            evidence=["app/routes.py"],
        )
    ]

    llm_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.93,
            reason="Route handler was modified",
            evidence=["app/routes.py", "request validation"],
        )
    ]

    result = reconcile_assessments(
        rule_assessments=rule_assessments,
        llm_assessments=llm_assessments,
    )

    assert len(result) == 1
    assert result[0].category == ChangeCategory.API


def test_evidence_is_combined():
    rule_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.85,
            reason="API changed",
            evidence=["app/routes.py"],
        )
    ]

    llm_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.93,
            reason="Route handler changed",
            evidence=["request validation"],
        )
    ]

    result = reconcile_assessments(
        rule_assessments=rule_assessments,
        llm_assessments=llm_assessments,
    )

    assert result[0].evidence == [
        "app/routes.py",
        "request validation",
    ]


def test_duplicate_evidence_is_removed():
    rule_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.85,
            reason="API changed",
            evidence=["app/routes.py", "request validation"],
        )
    ]

    llm_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.93,
            reason="Route handler changed",
            evidence=["app/routes.py", "request validation"],
        )
    ]

    result = reconcile_assessments(
        rule_assessments=rule_assessments,
        llm_assessments=llm_assessments,
    )

    assert result[0].evidence == [
        "app/routes.py",
        "request validation",
    ]


def test_reasons_from_both_sources_are_combined():
    rule_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.85,
            reason="API endpoint changed",
            evidence=["app/routes.py"],
        )
    ]

    llm_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.93,
            reason="Request validation was modified",
            evidence=["request validation"],
        )
    ]

    result = reconcile_assessments(
        rule_assessments=rule_assessments,
        llm_assessments=llm_assessments,
    )

    assert "API endpoint changed" in result[0].reason
    assert "Request validation was modified" in result[0].reason
    assert "Rule-based:" in result[0].reason
    assert "LLM:" in result[0].reason


def test_highest_confidence_is_selected():
    rule_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.85,
            reason="API changed",
            evidence=["app/routes.py"],
        )
    ]

    llm_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.93,
            reason="Route handler changed",
            evidence=["app/routes.py"],
        )
    ]

    result = reconcile_assessments(
        rule_assessments=rule_assessments,
        llm_assessments=llm_assessments,
    )

    assert result[0].confidence == 0.93


def test_multiple_assessments_of_same_category_are_merged():
    rule_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.75,
            reason="Route changed",
            evidence=["app/routes.py"],
        ),
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.85,
            reason="Request schema changed",
            evidence=["app/schema.py"],
        ),
    ]

    llm_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.90,
            reason="API behavior changed",
            evidence=["app/routes.py"],
        )
    ]

    result = reconcile_assessments(
        rule_assessments=rule_assessments,
        llm_assessments=llm_assessments,
    )

    assert len(result) == 1
    assert result[0].category == ChangeCategory.API
    assert result[0].confidence == 0.90

    assert result[0].evidence == [
        "app/routes.py",
        "app/schema.py",
    ]


def test_input_assessments_are_not_mutated():
    rule_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.85,
            reason="API changed",
            evidence=["app/routes.py"],
        )
    ]

    llm_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.93,
            reason="Route handler changed",
            evidence=["request validation"],
        )
    ]

    original_rule = rule_assessments[0].model_copy(deep=True)
    original_llm = llm_assessments[0].model_copy(deep=True)

    reconcile_assessments(
        rule_assessments=rule_assessments,
        llm_assessments=llm_assessments,
    )

    assert rule_assessments[0] == original_rule
    assert llm_assessments[0] == original_llm


def test_output_contains_only_one_assessment_per_category():
    rule_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.75,
            reason="First API change",
            evidence=["app/routes.py"],
        ),
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.85,
            reason="Second API change",
            evidence=["app/schema.py"],
        ),
    ]

    llm_assessments = [
        create_assessment(
            category=ChangeCategory.API,
            confidence=0.90,
            reason="LLM API analysis",
            evidence=["app/routes.py"],
        ),
        create_assessment(
            category=ChangeCategory.SECURITY,
            confidence=0.80,
            reason="Security analysis",
            evidence=["app/security.py"],
        ),
    ]

    result = reconcile_assessments(
        rule_assessments=rule_assessments,
        llm_assessments=llm_assessments,
    )

    result_categories = [
        assessment.category
        for assessment in result
    ]

    assert len(result_categories) == len(set(result_categories))
