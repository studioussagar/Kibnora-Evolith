from git import Repo
from git.objects.commit import Commit

def retrieve_commit(repo: Repo, commit_id: str) -> Commit:
    commit = repo.commit(commit_id)

    return commit