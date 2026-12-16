from git import Repo, InvalidGitRepositoryError, NoSuchPathError

def open_repository(repo_path: str)-> Repo:

    return Repo(repo_path)

def validate_repository(repo: Repo)-> bool:

    return repo.git_dir is not None and repo.working_tree_dir is not None