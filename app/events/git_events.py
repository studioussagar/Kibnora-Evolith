from app.events.models import CommitEvent
from git import Commit, Repo
from app.events.provenance import identify_provenance
from app.git.commits import retrieve_commit,get_changed_files

def create_commit_event(repo: Repo, commit_id: str, origin: str )-> CommitEvent:
    commit = retrieve_commit(repo= repo, commit_id= commit_id)
    changed_files = get_changed_files(commit=commit)
    provenance = identify_provenance(origin= origin)

    if commit.parents:
        parent_commit = commit.parents[0].hexsha
    else:
        parent_commit = None

    return CommitEvent(
        commit_id= commit.hexsha, 
        repo= repo.working_dir, 
        parent_commit= parent_commit, 
        changed_files= changed_files, 
        provenance=provenance
    )

