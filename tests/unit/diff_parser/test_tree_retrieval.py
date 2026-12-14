import os

from app.events.models import ChangedFile, Change_Types
from app.detection.diff_parser import tree_retrieval_helper


def test_retrieve_added_file_from_current_tree(git_repo, create_commit):
    commit = create_commit("app.py", "def hello(): pass")

    changed_file = ChangedFile(
        path="app.py",
        change_type=Change_Types.A,
    )

    result = tree_retrieval_helper(
        commit.tree, changed_file, True
    )

    assert result == b"def hello(): pass"


def test_added_file_has_no_parent_content(git_repo, create_commit):
    commit = create_commit(
        "app.py", "def hello(): pass"
    )

    changed_file = ChangedFile(
        path="app.py",
        change_type=Change_Types.A,
    )

    result = tree_retrieval_helper(
        commit.tree, changed_file, False
    )

    assert result is None


def test_retrieve_modified_file_from_both_trees(git_repo, create_commit):
    old_commit = create_commit(
        "app.py", "def hello(): pass"
    )

    new_commit = create_commit(
        "app.py", "def hello(): return 1"
    )

    changed_file = ChangedFile(
        path="app.py",
        change_type=Change_Types.M,
    )

    old_content = tree_retrieval_helper(
        old_commit.tree, changed_file, False
    )

    new_content = tree_retrieval_helper(
        new_commit.tree, changed_file, True
    )

    assert old_content == b"def hello(): pass"
    assert new_content == b"def hello(): return 1"


def test_deleted_file_has_no_current_content(git_repo, create_commit):
    old_commit = create_commit(
        "app.py", "def hello(): pass"
    )

    git_repo.index.remove(["app.py"], working_tree=True)
    new_commit = git_repo.index.commit("Delete app.py")

    changed_file = ChangedFile(
        path="app.py",
        change_type=Change_Types.D,
    )

    old_content = tree_retrieval_helper(
        old_commit.tree, changed_file, False
    )

    new_content = tree_retrieval_helper(
        new_commit.tree, changed_file, True
    )

    assert old_content == b"def hello(): pass"
    assert new_content is None


def test_retrieve_renamed_file_from_both_trees(git_repo, create_commit):
    old_commit = create_commit(
        "old.py", "def hello(): pass"
    )

    old_path = os.path.join(git_repo.working_tree_dir, "old.py")
    new_path = os.path.join(git_repo.working_tree_dir, "new.py")

    os.rename(old_path, new_path)

    git_repo.index.add(["new.py"])
    git_repo.index.remove(["old.py"])
    new_commit = git_repo.index.commit("Rename file")

    changed_file = ChangedFile(
        path="new.py",
        old_path="old.py",
        change_type=Change_Types.R,
    )

    old_content = tree_retrieval_helper(
        old_commit.tree, changed_file, False
    )

    new_content = tree_retrieval_helper(
        new_commit.tree, changed_file, True
    )

    assert old_content == b"def hello(): pass"
    assert new_content == b"def hello(): pass"
