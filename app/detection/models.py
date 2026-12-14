from pydantic import BaseModel, Field
from enum import Enum
from app.events.models import Change_Types

class AnalysisStatus(str, Enum):
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"

class ParsedChange(BaseModel):
    path : str
    old_path : str|None = None
    change_type : Change_Types
    language : str|None = None
    added_symbols: list[str] = Field(default_factory=list)
    removed_symbols: list[str] = Field(default_factory=list)
    modified_symbols: list[str] = Field(default_factory=list)
    added_imports: list[str] = Field(default_factory=list)
    removed_imports: list[str] = Field(default_factory=list)
    analysis_status: AnalysisStatus = AnalysisStatus.COMPLETED
    errors: list[str] = Field(default_factory=list)

class ChangeCategory(str, Enum):
    API = "API"
    DATABASE = "DATABASE"
    SECURITY = "SECURITY"
    ARCHITECTURE = "ARCHITECTURE"
    CONFIGURATION = "CONFIGURATION"
    DEPENDENCY = "DEPENDENCY"
    TESTING = "TESTING"
    DOCUMENTATION = "DOCUMENTATION"
    FRONTEND = "FRONTEND"
    BACKEND = "BACKEND"

class CategoryAssessment(BaseModel):
    category: ChangeCategory
    confidence: float = Field(ge= 0.0, le= 1.0)
    reason: str
    evidence: list[str] = Field(default_factory=list)


class DetectedChange(BaseModel):
    path: str
    old_path: str|None = None
    change_type: Change_Types
    parsed_change: ParsedChange
    assessments: list[CategoryAssessment] = Field(default_factory=list)

class AnalysisStatus(str, Enum):
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"

class ChangeDetectionResult(BaseModel):
    commit_id: str
    detected_changes: list[DetectedChange] = Field(default_factory=list)
    unclassified_files: list[str] = Field(default_factory=list)
    analysis_status: AnalysisStatus
    errors: list[str] = Field(default_factory=list)