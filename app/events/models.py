from pydantic import BaseModel
from enum import Enum

class Change_Types(str, Enum):
    A = "A"
    M = "M"
    D = "D"
    R = "R"

class ChangedFile(BaseModel):
    path:str
    change_type: Change_Types
    old_path : str | None = None

class Provenance(str, Enum):
    CK = "CK"
    Human = "Human"
    Other = "Other"

class CommitEvent(BaseModel):
    commit_id: str
    repo: str
    parent_commit: str|None = None
    changed_files: list[ChangedFile]
    provenance: Provenance

