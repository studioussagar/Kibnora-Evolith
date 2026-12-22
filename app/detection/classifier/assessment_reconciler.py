from collections import defaultdict
from app.detection.models import CategoryAssessment


def _group_by_category(
    assessments: list[CategoryAssessment],
) -> dict:
    """
    Group assessments by their category.

    Example:
        API -> [assessment_1, assessment_2]
        BACKEND -> [assessment_3]
    """
    grouped_assessments = defaultdict(list)

    for assessment in assessments:
        grouped_assessments[assessment.category].append(assessment)

    return grouped_assessments


def _merge_evidence(
    rule_assessments: list[CategoryAssessment],
    llm_assessments: list[CategoryAssessment],
) -> list[str]:
    """
    Combine evidence from both sources while removing duplicates.
    """
    evidence = []

    for assessment in rule_assessments + llm_assessments:
        evidence.extend(assessment.evidence)

    # dict.fromkeys preserves insertion order while removing duplicates.
    return list(dict.fromkeys(evidence))


def _merge_reasons(
    rule_assessments: list[CategoryAssessment],
    llm_assessments: list[CategoryAssessment],
) -> str:
    """
    Combine the reasons provided by the rule-based and LLM classifiers.
    """
    rule_reasons = list(
        dict.fromkeys(
            assessment.reason
            for assessment in rule_assessments
            if assessment.reason.strip()
        )
    )

    llm_reasons = list(
        dict.fromkeys(
            assessment.reason
            for assessment in llm_assessments
            if assessment.reason.strip()
        )
    )

    combined_reasons = []

    if rule_reasons:
        combined_reasons.append(
            "Rule-based: " + "; ".join(rule_reasons)
        )

    if llm_reasons:
        combined_reasons.append(
            "LLM: " + "; ".join(llm_reasons)
        )

    return " | ".join(combined_reasons)


def _resolve_confidence(
    rule_assessments: list[CategoryAssessment],
    llm_assessments: list[CategoryAssessment],
) -> float:
    """
    Use the highest confidence score among the assessments.

    This is a provisional policy, not a calibrated probability.
    """
    confidence_scores = [
        assessment.confidence
        for assessment in rule_assessments + llm_assessments
    ]

    return max(confidence_scores)


def reconcile_assessments(
    rule_assessments: list[CategoryAssessment],
    llm_assessments: list[CategoryAssessment],
) -> list[CategoryAssessment]:
    """
    Reconcile assessments from rule-based and LLM classifiers.

    Each category will appear at most once in the final result.
    """
    rule_grouped = _group_by_category(rule_assessments)
    llm_grouped = _group_by_category(llm_assessments)

    # Combine the categories found by both classifiers.
    all_categories = dict.fromkeys(
        list(rule_grouped.keys()) + list(llm_grouped.keys())
    )

    reconciled_assessments = []

    for category in all_categories:
        # Get assessments belonging to the current category.
        rule_category_assessments = rule_grouped.get(category, [])
        llm_category_assessments = llm_grouped.get(category, [])

        # Merge the evidence.
        merged_evidence = _merge_evidence(
            rule_assessments=rule_category_assessments,
            llm_assessments=llm_category_assessments,
        )

        # Merge the reasons.
        merged_reason = _merge_reasons(
            rule_assessments=rule_category_assessments,
            llm_assessments=llm_category_assessments,
        )

        # Resolve the confidence score.
        resolved_confidence = _resolve_confidence(
            rule_assessments=rule_category_assessments,
            llm_assessments=llm_category_assessments,
        )

        # Construct the final assessment for this category.
        reconciled_assessment = CategoryAssessment(
            category=category,
            confidence=resolved_confidence,
            reason=merged_reason,
            evidence=merged_evidence,
        )

        reconciled_assessments.append(reconciled_assessment)

    return reconciled_assessments
