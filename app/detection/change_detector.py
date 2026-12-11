from app.events.models import CommitEvent
from git import Repo
from app.detection.models import ChangeDetectionResult

def detect_changes(repo: Repo, event: CommitEvent)-> ChangeDetectionResult:
    ...