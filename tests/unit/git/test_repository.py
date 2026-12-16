import pytest

from git import Repo, InvalidGitRepositoryError, NoSuchPathError

from app.git.repository import open_repository, validate_repository


def test_open_valid_repository(git_repo):
    repo = open_repository(str(git_repo.working_tree_dir))

    assert isinstance(repo, Repo)
    assert repo.git_dir is not None


def test_open_invalid_repository(tmp_path):
    with pytest.raises(InvalidGitRepositoryError):
        open_repository(str(tmp_path))


def test_open_nonexistent_repository(tmp_path):
    missing_path = tmp_path / "does_not_exist"

    with pytest.raises(NoSuchPathError):
        open_repository(str(missing_path))


def test_validate_repository(git_repo):
    assert validate_repository(git_repo) is True