from git import Repo
from app.git.commits import retrieve_commit

def test_repository_initialization(tmp_path):
    repo_path = tmp_path/"test_repository"

    repo = Repo.init(repo_path)

    assert repo.bare is False
    assert repo.git_dir is not None

    with repo.config_writer() as config:
        config.set_value("user","name","Code Knowledge Test")
        config.set_value("user","email","test@codeknowledge.local")

    sample_file = repo_path/"sample.py"
    sample_file.write_text(
        "print('Hello CodeKnowledge')",
        encoding="utf-8"
    )

    repo.index.add(["sample.py"])

    commit = repo.index.commit("Add sample file")

    assert commit.message.strip() == "Add sample file"
    assert len(commit.parents) == 0

    commit_hash = commit.hexsha

    retrieved_commit = retrieve_commit(repo, commit_hash)

    assert retrieved_commit.hexsha == commit.hexsha