from git import Repo, NULL_TREE
from git.objects.commit import Commit
from app.events.models import ChangedFile

def retrieve_commit(repo: Repo, commit_id: str) -> Commit:
    commit = repo.commit(commit_id)

    return commit

def get_changed_files(repo:Repo, commit:Commit)-> list[ChangedFile]:
    if not commit.parents:
        diffs = commit.diff(NULL_TREE)
    else:
        diffs = commit.parents[0].diff(commit)

    changes = []
    for d in diffs:
        if d.b_path is None:
            changes.append(ChangedFile(path=d.a_path, old_path=None, change_type= d.change_type))
        elif d.b_path == d.a_path or d.a_path is None:
            changes.append(ChangedFile(path=d.b_path, old_path=None, change_type= d.change_type))
        else:
            changes.append(ChangedFile(path=d.b_path, old_path=d.a_path, change_type= d.change_type))

    return changes
