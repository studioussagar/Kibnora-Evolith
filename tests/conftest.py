from pathlib import Path
import pytest
from git import Repo


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "diff_parser"


@pytest.fixture
def fixture_dir():
    return FIXTURE_DIR


@pytest.fixture
def load_source():
    def _load_source(filename: str) -> bytes:
        return (FIXTURE_DIR / filename).read_bytes()

    return _load_source


@pytest.fixture
def python_syntax_tree():
    from app.detection.diff_parser import generate_syntax_tree

    def _generate(source_code: bytes):
        return generate_syntax_tree(source_code=source_code, langauge="Python")

    return _generate


@pytest.fixture
def git_repo(tmp_path):
    repo = Repo.init(tmp_path)

    with repo.config_writer() as config:
        config.set_value("user", "name", "Test User")
        config.set_value("user", "email", "test@example.com")

    return repo


@pytest.fixture
def create_commit(git_repo):
    def _create_commit(filename, content, message="Test commit"):
        file_path = Path(git_repo.working_tree_dir) / filename

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

        git_repo.index.add([filename])
        return git_repo.index.commit(message)

    return _create_commit
