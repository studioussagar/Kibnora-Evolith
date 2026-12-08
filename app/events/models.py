from pydantic import BaseModel
from enum import Enum

class ChangedFile(BaseModel):
    path:str
    change_type: str

class Provenance(Enum):
    CK = "CK"
    Human = "Human"
    Other = "Other"

class CommitEvent(BaseModel):
    commit_id: str
    repo: str
    parent_commit: str|None = None
    changed_files: list[ChangedFile]
    provenance: Provenance

