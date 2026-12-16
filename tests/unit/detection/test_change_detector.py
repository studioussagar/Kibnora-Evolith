
from app.detection.change_detector import retrieve_event_commit
from app.events.models import CommitEvent, Provenance


def test_retrieve_event_commit(git_repo, create_commit):
    commit = create_commit(
        "app.py",
        "def hello():\n    return True\n"
    )

    event = CommitEvent(
        commit_id=commit.hexsha,
        repo=str(git_repo.working_tree_dir),
        changed_files=[],
        provenance=Provenance.Human
    )

    result = retrieve_event_commit(event)

    assert result.hexsha == commit.hexsha


import pytest

from unittest.mock import patch

from app.detection.change_detector import process_changed_file
from app.detection.models import ParsedChange, AnalysisStatus
from app.events.models import ChangedFile, Change_Types


def create_parsed_change(path="app.py"):
    return ParsedChange(
        path=path,
        change_type=Change_Types.M,
        language="Python",
        added_symbols=["new_function"],
        removed_symbols=["old_function"],
        modified_symbols=["calculate"],
        added_imports=["import sys"],
        removed_imports=["import os"],
        analysis_status=AnalysisStatus.COMPLETED,
        errors=[]
    )


def test_process_changed_file_success():
    commit = object()

    changed_file = ChangedFile(
        path="app.py",
        change_type=Change_Types.M
    )

    expected_result = create_parsed_change()

    with patch(
        "app.detection.change_detector.parse_file_diff",
        return_value=expected_result
    ) as mocked_parser:

        result = process_changed_file(commit, changed_file)

    mocked_parser.assert_called_once_with(commit=commit,changed_file= changed_file)
    assert result == expected_result


def test_process_changed_file_added_file():
    commit = object()

    changed_file = ChangedFile(
        path="new_file.py",
        change_type=Change_Types.A
    )

    expected_result = ParsedChange(
        path="new_file.py",
        change_type=Change_Types.A,
        language="Python",
        added_symbols=["new_function"]
    )

    with patch(
        "app.detection.change_detector.parse_file_diff",
        return_value=expected_result
    ):

        result = process_changed_file(commit, changed_file)

    assert result.path == "new_file.py"
    assert result.change_type == Change_Types.A
    assert result.added_symbols == ["new_function"]


def test_process_changed_file_deleted_file():
    commit = object()

    changed_file = ChangedFile(
        path="deleted.py",
        change_type=Change_Types.D
    )

    expected_result = ParsedChange(
        path="deleted.py",
        change_type=Change_Types.D,
        language="Python",
        removed_symbols=["old_function"]
    )

    with patch(
        "app.detection.change_detector.parse_file_diff",
        return_value=expected_result
    ):

        result = process_changed_file(commit, changed_file)

    assert result.path == "deleted.py"
    assert result.removed_symbols == ["old_function"]


def test_process_changed_file_renamed_file():
    commit = object()

    changed_file = ChangedFile(
        path="new_name.py",
        old_path="old_name.py",
        change_type=Change_Types.R
    )

    expected_result = ParsedChange(
        path="new_name.py",
        old_path="old_name.py",
        change_type=Change_Types.R,
        language="Python"
    )

    with patch(
        "app.detection.change_detector.parse_file_diff",
        return_value=expected_result
    ):

        result = process_changed_file(commit, changed_file)

    assert result.path == "new_name.py"
    assert result.old_path == "old_name.py"
    assert result.change_type == Change_Types.R


def test_process_changed_file_preserves_partial_result():
    commit = object()

    changed_file = ChangedFile(
        path="app.py",
        change_type=Change_Types.M
    )

    expected_result = ParsedChange(
        path="app.py",
        change_type=Change_Types.M,
        language="Python",
        analysis_status=AnalysisStatus.PARTIAL,
        errors=["Syntax errors detected"]
    )

    with patch(
        "app.detection.change_detector.parse_file_diff",
        return_value=expected_result
    ):

        result = process_changed_file(commit, changed_file)

    assert result.analysis_status == AnalysisStatus.PARTIAL
    assert result.errors == ["Syntax errors detected"]


def test_process_changed_file_propagates_unexpected_exception():
    commit = object()

    changed_file = ChangedFile(
        path="app.py",
        change_type=Change_Types.M
    )

    with patch(
        "app.detection.change_detector.parse_file_diff",
        side_effect=RuntimeError("Unexpected parser failure")
    ):

        with pytest.raises(
            RuntimeError,
            match="Unexpected parser failure"
        ):
            process_changed_file(commit, changed_file)


from app.detection.change_detector import aggregate_results
from app.detection.models import (
    ParsedChange,
    DetectedChange,
    ChangeDetectionResult,
    AnalysisStatus
)
from app.events.models import Change_Types


def make_parsed_change(
    path,
    status=AnalysisStatus.COMPLETED,
    errors=None
):
    return ParsedChange(
        path=path,
        change_type=Change_Types.M,
        language="Python",
        analysis_status=status,
        errors=errors or []
    )


def test_aggregate_empty_results():
    result = aggregate_results(
        commit_id="commit123",
        parsed_changes=[]
    )

    assert result.commit_id == "commit123"
    assert result.detected_changes == []
    assert result.unclassified_files == []
    assert result.errors == []
    assert result.analysis_status == AnalysisStatus.COMPLETED


def test_aggregate_single_completed_result():
    parsed = make_parsed_change("app.py")

    result = aggregate_results(
        commit_id="commit123",
        parsed_changes=[parsed]
    )

    assert len(result.detected_changes) == 1
    assert isinstance(result.detected_changes[0], DetectedChange)
    assert result.detected_changes[0].path == "app.py"
    assert result.detected_changes[0].parsed_change == parsed
    assert result.detected_changes[0].assessments == []

    assert result.unclassified_files == []
    assert result.analysis_status == AnalysisStatus.COMPLETED


def test_aggregate_multiple_completed_results():
    parsed_changes = [
        make_parsed_change("app.py"),
        make_parsed_change("database.py"),
        make_parsed_change("config.py")
    ]

    result = aggregate_results(
        commit_id="commit123",
        parsed_changes=parsed_changes
    )

    assert len(result.detected_changes) == 3
    assert result.analysis_status == AnalysisStatus.COMPLETED
    assert result.unclassified_files == []


def test_aggregate_partial_result():
    parsed = make_parsed_change(
        "app.py",
        status=AnalysisStatus.PARTIAL,
        errors=["Syntax errors detected"]
    )

    result = aggregate_results(
        commit_id="commit123",
        parsed_changes=[parsed]
    )

    assert result.analysis_status == AnalysisStatus.PARTIAL
    assert result.unclassified_files == ["app.py"]
    assert result.errors == ["Syntax errors detected"]


def test_aggregate_failed_result():
    parsed = make_parsed_change(
        "app.py",
        status=AnalysisStatus.FAILED,
        errors=["Parser unavailable"]
    )

    result = aggregate_results(
        commit_id="commit123",
        parsed_changes=[parsed]
    )

    assert result.analysis_status == AnalysisStatus.FAILED
    assert result.unclassified_files == ["app.py"]
    assert result.errors == ["Parser unavailable"]


def test_aggregate_mixed_completed_and_failed():
    parsed_changes = [
        make_parsed_change("app.py"),
        make_parsed_change(
            "database.py",
            status=AnalysisStatus.FAILED,
            errors=["Parser unavailable"]
        )
    ]

    result = aggregate_results(
        commit_id="commit123",
        parsed_changes=parsed_changes
    )

    assert result.analysis_status == AnalysisStatus.PARTIAL
    assert result.unclassified_files == ["database.py"]
    assert result.errors == ["Parser unavailable"]


def test_aggregate_mixed_partial_and_failed():
    parsed_changes = [
        make_parsed_change(
            "app.py",
            status=AnalysisStatus.PARTIAL,
            errors=["Syntax error"]
        ),
        make_parsed_change(
            "database.py",
            status=AnalysisStatus.FAILED,
            errors=["Parser unavailable"]
        )
    ]

    result = aggregate_results(
        commit_id="commit123",
        parsed_changes=parsed_changes
    )

    assert result.analysis_status == AnalysisStatus.PARTIAL
    assert result.unclassified_files == ["app.py", "database.py"]
    assert result.errors == [
        "Syntax error",
        "Parser unavailable"
    ]


def test_aggregate_preserves_renamed_file_information():
    parsed = ParsedChange(
        path="new_name.py",
        old_path="old_name.py",
        change_type=Change_Types.R,
        language="Python"
    )

    result = aggregate_results(
        commit_id="commit123",
        parsed_changes=[parsed]
    )

    detected = result.detected_changes[0]

    assert detected.path == "new_name.py"
    assert detected.old_path == "old_name.py"
    assert detected.change_type == Change_Types.R


from unittest.mock import patch

import pytest

from app.detection.change_detector import detect_changes
from app.detection.models import (
    ParsedChange,
    AnalysisStatus,
    ChangeDetectionResult
)
from app.events.models import (
    CommitEvent,
    ChangedFile,
    Change_Types,
    Provenance
)


def create_event(changed_files):
    return CommitEvent(
        commit_id="commit123",
        repo="dummy_repo",
        changed_files=changed_files,
        provenance=Provenance.Human
    )


def create_successful_parsed_change(path):
    return ParsedChange(
        path=path,
        change_type=Change_Types.M,
        language="Python",
        analysis_status=AnalysisStatus.COMPLETED
    )


def test_detect_changes_single_file():
    event = create_event([
        ChangedFile(path="app.py", change_type=Change_Types.M)
    ])

    commit = object()

    parsed = create_successful_parsed_change("app.py")

    with patch(
        "app.detection.change_detector.retrieve_event_commit",
        return_value=commit
    ) as mocked_retrieve, patch(
        "app.detection.change_detector.process_changed_file",
        return_value=parsed
    ) as mocked_process:

        result = detect_changes(event)

    mocked_retrieve.assert_called_once_with(event= event)
    mocked_process.assert_called_once_with(
        commit = commit,
        changed_files = event.changed_files[0]
    )

    assert isinstance(result, ChangeDetectionResult)
    assert result.commit_id == event.commit_id
    assert len(result.detected_changes) == 1
    assert result.analysis_status == AnalysisStatus.COMPLETED


def test_detect_changes_multiple_files():
    event = create_event([
        ChangedFile(path="app.py", change_type=Change_Types.M),
        ChangedFile(path="database.py", change_type=Change_Types.M),
        ChangedFile(path="config.py", change_type=Change_Types.M)
    ])

    commit = object()

    parsed_changes = [
        create_successful_parsed_change("app.py"),
        create_successful_parsed_change("database.py"),
        create_successful_parsed_change("config.py")
    ]

    with patch(
        "app.detection.change_detector.retrieve_event_commit",
        return_value=commit
    ), patch(
        "app.detection.change_detector.process_changed_file",
        side_effect=parsed_changes
    ) as mocked_process:

        result = detect_changes(event)

    assert mocked_process.call_count == 3
    assert len(result.detected_changes) == 3
    assert result.analysis_status == AnalysisStatus.COMPLETED


def test_detect_changes_empty_commit():
    event = create_event([])

    commit = object()

    with patch(
        "app.detection.change_detector.retrieve_event_commit",
        return_value=commit
    ), patch(
        "app.detection.change_detector.process_changed_file"
    ) as mocked_process:

        result = detect_changes(event)

    mocked_process.assert_not_called()

    assert result.commit_id == event.commit_id
    assert result.detected_changes == []
    assert result.unclassified_files == []
    assert result.analysis_status == AnalysisStatus.COMPLETED


def test_detect_changes_partial_file_analysis():
    event = create_event([
        ChangedFile(path="app.py", change_type=Change_Types.M)
    ])

    commit = object()

    parsed = ParsedChange(
        path="app.py",
        change_type=Change_Types.M,
        analysis_status=AnalysisStatus.PARTIAL,
        errors=["Syntax errors detected"]
    )

    with patch(
        "app.detection.change_detector.retrieve_event_commit",
        return_value=commit
    ), patch(
        "app.detection.change_detector.process_changed_file",
        return_value=parsed
    ):

        result = detect_changes(event)

    assert result.analysis_status == AnalysisStatus.PARTIAL
    assert result.unclassified_files == ["app.py"]


def test_detect_changes_continues_after_file_failure():
    event = create_event([
        ChangedFile(path="app.py", change_type=Change_Types.M),
        ChangedFile(path="database.py", change_type=Change_Types.M)
    ])

    commit = object()

    successful_result = create_successful_parsed_change("database.py")

    with patch(
        "app.detection.change_detector.retrieve_event_commit",
        return_value=commit
    ), patch(
        "app.detection.change_detector.process_changed_file",
        side_effect=[
            RuntimeError("Unexpected parser failure"),
            successful_result
        ]
    ):

        result = detect_changes(event)

    assert len(result.detected_changes) == 2
    assert result.analysis_status == AnalysisStatus.PARTIAL
    assert result.unclassified_files == ["app.py"]
    assert any(
        "Unexpected parser failure" in error
        for error in result.errors
    )


def test_detect_changes_repository_failure_propagates():
    event = create_event([])

    with patch(
        "app.detection.change_detector.retrieve_event_commit",
        side_effect=RuntimeError("Repository unavailable")
    ):

        with pytest.raises(
            RuntimeError,
            match="Repository unavailable"
        ):
            detect_changes(event)
