
from pathlib import Path

from app.events.models import ChangedFile, Change_Types
from app.detection.diff_parser import parse_file_diff
from app.detection.models import AnalysisStatus


def test_parse_initial_commit(git_repo, create_commit):
    """Initial commit should identify all symbols and imports as added."""

    commit = create_commit(
        "app.py",
        "import math\n\n"
        "def hello():\n"
        "    return math.sqrt(16)\n"
    )

    changed_file = ChangedFile(
        path="app.py",
        change_type=Change_Types.A,
    )

    result = parse_file_diff(commit, changed_file)

    assert result.path == "app.py"
    assert result.change_type == Change_Types.A
    assert result.language == "Python"

    assert result.added_symbols == ["hello"]
    assert result.removed_symbols == []
    assert result.modified_symbols == []

    assert result.added_imports == ["import math"]
    assert result.removed_imports == []

    assert result.analysis_status == AnalysisStatus.COMPLETED
    assert result.errors == []


def test_parse_added_file(git_repo, create_commit):
    """A newly added file should identify all its symbols as added."""

    create_commit(
        "existing.py",
        "def existing_function():\n"
        "    return True\n"
    )

    commit = create_commit(
        "new_file.py",
        "def new_function():\n"
        "    return 100\n"
    )

    changed_file = ChangedFile(
        path="new_file.py",
        change_type=Change_Types.A,
    )

    result = parse_file_diff(commit, changed_file)

    assert result.path == "new_file.py"
    assert result.change_type == Change_Types.A
    assert result.language == "Python"

    assert result.added_symbols == ["new_function"]
    assert result.removed_symbols == []
    assert result.modified_symbols == []

    assert result.analysis_status == AnalysisStatus.COMPLETED


def test_parse_modified_file(git_repo, create_commit):
    """Modified files should identify added, removed and modified symbols."""

    create_commit(
        "app.py",
        "def hello():\n"
        "    return 1\n\n"
        "def old_function():\n"
        "    return 10\n"
    )

    commit = create_commit(
        "app.py",
        "import os\n\n"
        "def hello():\n"
        "    return 2\n\n"
        "def new_function():\n"
        "    return 20\n"
    )

    changed_file = ChangedFile(
        path="app.py",
        change_type=Change_Types.M,
    )

    result = parse_file_diff(commit, changed_file)

    assert result.path == "app.py"
    assert result.change_type == Change_Types.M
    assert result.language == "Python"

    assert result.added_symbols == ["new_function"]
    assert result.removed_symbols == ["old_function"]
    assert result.modified_symbols == ["hello"]

    assert result.added_imports == ["import os"]
    assert result.removed_imports == []

    assert result.analysis_status == AnalysisStatus.COMPLETED
    assert result.errors == []


def test_parse_deleted_file(git_repo, create_commit):
    """Deleted files should identify all previous symbols as removed."""

    create_commit(
        "app.py",
        "import os\n\n"
        "def hello():\n"
        "    return True\n"
    )

    git_repo.index.remove(["app.py"], working_tree=True)
    commit = git_repo.index.commit("Delete app.py")

    changed_file = ChangedFile(
        path="app.py",
        change_type=Change_Types.D,
    )

    result = parse_file_diff(commit, changed_file)

    assert result.path == "app.py"
    assert result.change_type == Change_Types.D
    assert result.language == "Python"

    assert result.added_symbols == []
    assert result.removed_symbols == ["hello"]
    assert result.modified_symbols == []

    assert result.added_imports == []
    assert result.removed_imports == ["import os"]

    assert result.analysis_status == AnalysisStatus.COMPLETED
    assert result.errors == []


def test_parse_renamed_file(git_repo, create_commit):
    """Renamed files should compare the old path against the new path."""

    create_commit(
        "old_name.py",
        "def calculate():\n"
        "    return 100\n"
    )

    git_repo.git.mv("old_name.py", "new_name.py")
    commit = git_repo.index.commit("Rename old_name.py")

    changed_file = ChangedFile(
        path="new_name.py",
        old_path="old_name.py",
        change_type=Change_Types.R,
    )

    result = parse_file_diff(commit, changed_file)

    assert result.path == "new_name.py"
    assert result.old_path == "old_name.py"
    assert result.change_type == Change_Types.R
    assert result.language == "Python"

    assert result.added_symbols == []
    assert result.removed_symbols == []
    assert result.modified_symbols == []

    assert result.analysis_status == AnalysisStatus.COMPLETED
    assert result.errors == []


def test_parse_renamed_file_with_unchanged_symbols(
    git_repo,
    create_commit
):
    """A rename should preserve symbols when their qualified names remain unchanged."""

    source = (
        "def calculate():\n"
        "    return 100\n"
    )

    create_commit("old_name.py", source)

    git_repo.git.mv("old_name.py", "new_name.py")
    commit = git_repo.index.commit("Rename file")

    changed_file = ChangedFile(
        path="new_name.py",
        old_path="old_name.py",
        change_type=Change_Types.R,
    )

    result = parse_file_diff(commit, changed_file)

    assert result.added_symbols == []
    assert result.removed_symbols == []
    assert result.modified_symbols == []

    assert result.analysis_status == AnalysisStatus.COMPLETED


def test_parse_empty_file(git_repo, create_commit):
    """An empty Python file should be a valid completed analysis."""

    commit = create_commit("empty.py", "")

    changed_file = ChangedFile(
        path="empty.py",
        change_type=Change_Types.A,
    )

    result = parse_file_diff(commit, changed_file)

    assert result.path == "empty.py"
    assert result.language == "Python"

    assert result.added_symbols == []
    assert result.removed_symbols == []
    assert result.modified_symbols == []

    assert result.analysis_status == AnalysisStatus.COMPLETED


def test_parse_modified_file_with_import_changes(
    git_repo,
    create_commit
):
    """Import comparison should identify both additions and removals."""

    create_commit(
        "app.py",
        "import os\n"
        "import math\n\n"
        "def calculate():\n"
        "    return 10\n"
    )

    commit = create_commit(
        "app.py",
        "import sys\n"
        "import math\n\n"
        "def calculate():\n"
        "    return 10\n"
    )

    changed_file = ChangedFile(
        path="app.py",
        change_type=Change_Types.M,
    )

    result = parse_file_diff(commit, changed_file)

    assert result.added_imports == ["import sys"]
    assert result.removed_imports == ["import os"]

    assert result.added_symbols == []
    assert result.removed_symbols == []
    assert result.modified_symbols == []

    assert result.analysis_status == AnalysisStatus.COMPLETED
