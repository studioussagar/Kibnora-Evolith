from git import Repo
from app.events.git_events import create_commit_event
from app.events.models import Change_Types, Provenance

def create_test_repo(tmp_path):
    repo = Repo.init(tmp_path)

    with repo.config_writer() as config:
        config.set_value("user", "name", "Kibnora Evolith")
        config.set_value("user", "email", "Kibnora@evolith.local")

    return repo

def test_initial_commit_event(tmp_path):
    repo = create_test_repo(tmp_path)

    file = tmp_path/"main.py"
    file.write_text("print('Hello')")

    repo.index.add("main.py")
    commit1 = repo.index.commit("Initial Commit 1")

    event = create_commit_event(
        repo= repo,
        commit_id = commit1.hexsha,
        origin = "Human"
    )

    assert event.commit_id == commit1.hexsha
    assert event.repo == repo.working_dir
    assert event.parent_commit is None
    assert len(event.changed_files) == 1
    assert event.provenance == Provenance.Human
    assert event.changed_files[0].change_type == Change_Types.A

def test_normal_commit_event(tmp_path):
    repo = create_test_repo(tmp_path)

    file = tmp_path/"main.py"
    file.write_text("print('Hello')")

    repo.index.add("main.py")
    commit1 = repo.index.commit("Initial Commit 1")

    file.write_text("def call_func(): pass")

    repo.index.add("main.py")
    commit2 = repo.index.commit("Normal Commit 2")

    event = create_commit_event(
        repo= repo,
        commit_id = commit2.hexsha,
        origin = "CK"
    )

    assert event.commit_id == commit2.hexsha
    assert event.parent_commit == commit1.hexsha
    assert len(event.changed_files) == 1
    assert event.provenance == Provenance.CK
    assert event.changed_files[0].change_type == Change_Types.M


def test_unknown_commit_event(tmp_path):
    repo = create_test_repo(tmp_path)

    file = tmp_path/"main.py"
    file.write_text("print('Hello')")

    repo.index.add("main.py")
    commit = repo.index.commit("Initial Commit 1")

    event = create_commit_event(
        repo= repo,
        commit_id = commit.hexsha,
        origin = "Unknown"
    )

    assert event.provenance == Provenance.Other
