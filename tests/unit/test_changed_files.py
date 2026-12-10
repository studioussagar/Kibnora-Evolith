from app.git.commits import get_changed_files
from app.events.models import Change_Types
from git import Repo

def create_repo(tmp_path):
    repo = Repo.init(tmp_path)

    with repo.config_writer() as config:
        config.set_value("user", "name", "Kibnora Evolith User")
        config.set_value("user", "email", "test@kibnora.local")

    return repo

def test_initial_commit(tmp_path):
    repo = create_repo(tmp_path)

    (tmp_path/"main.py").write_text("print('Hello World!')")
    (tmp_path/"api.py").write_text("def get_api():pass")

    repo.index.add(["main.py","api.py"])

    commit = repo.index.commit("Initial Commit: Test")

    changes = get_changed_files(repo= repo, commit = commit)

    assert len(changes) == 2
    assert changes[0].path == "api.py"
    assert changes[0].old_path is None
    assert all(change.change_type == Change_Types.A for change in changes)

def test_added_file_commit(tmp_path):
    repo = create_repo(tmp_path)

    (tmp_path/"main.py").write_text("print('Hello World!')")
    repo.index.add("main.py")

    repo.index.commit("Initial Commit:1")

    (tmp_path/"api.py").write_text("def get_api():pass")
    repo.index.add("api.py")

    commit2 = repo.index.commit("Initial Commit:2")    

    changes = get_changed_files(repo= repo, commit = commit2)

    assert len(changes) == 1
    assert changes[0].path == "api.py"
    assert changes[0].old_path is None
    assert changes[0].change_type == Change_Types.A

def test_modify_file_commit(tmp_path):
    repo = create_repo(tmp_path)

    file = tmp_path/"main.py"
    file.write_text("print('Hello World!')")
    repo.index.add("main.py")

    repo.index.commit("Initial Commit:1")

    file.write_text("print('Hello Coding World')")
    repo.index.add("main.py")

    commit2 = repo.index.commit("Modify Commit:2")    

    changes = get_changed_files(repo= repo, commit = commit2)

    assert len(changes) == 1
    assert changes[0].path == "main.py"
    assert changes[0].old_path is None
    assert changes[0].change_type == Change_Types.M

def test_deleted_file_commit(tmp_path):
    repo = create_repo(tmp_path)

    file = tmp_path/"database.py"
    file.write_text("Database = 'test'")
    repo.index.add("database.py")

    repo.index.commit("Initial Commit:1")

    file.unlink()
    repo.index.remove("database.py")

    commit2 = repo.index.commit("Deleted File Commit:2")    

    changes = get_changed_files(repo= repo, commit = commit2)

    assert len(changes) == 1
    assert changes[0].path == "database.py"
    assert changes[0].old_path is None
    assert changes[0].change_type == Change_Types.D

def test_renamed_file_commit(tmp_path):
    repo = create_repo(tmp_path)

    file = tmp_path/"old_agent.py"
    file.write_text("print('Agent Orchestrator')")
    repo.index.add("old_agent.py")

    repo.index.commit("Initial Commit:1")

    repo.git.mv("old_agent.py", "new_agent.py")
    
    commit2 = repo.index.commit("Renamed Commit:2")    

    changes = get_changed_files(repo= repo, commit = commit2)

    assert len(changes) == 1
    assert changes[0].path == "new_agent.py"
    assert changes[0].old_path == "old_agent.py"
    assert changes[0].change_type == Change_Types.R