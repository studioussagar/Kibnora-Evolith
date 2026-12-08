import pytest
from pydantic import ValidationError
from app.events.models import CommitEvent, ChangedFile, Provenance

def test_event_ck_commit():
    event_data = {
        "commit_id" :"abc123",
        "repo":"CodeKnowledge",
        "parent_commit":None,
        "changed_files":[
            ChangedFile(
                path="app/main.py",
                change_type="modified"
            )
        ],
        "provenance":"CK"
    }

    event = CommitEvent(**event_data)

    assert event.provenance == Provenance.CK

def test_event_human_commit():
    event_data = {
        "commit_id":"abc123",
        "repo":"CodeKnowledge",
        "parent_commit":None,
        "changed_files":[
            ChangedFile(
                path="app/main.py",
                change_type="modified"
            )
        ],
        "provenance":"Human"
    }

    event = CommitEvent(**event_data)

    assert event.provenance == Provenance.Human

def test_event_other_commit():
    event_data = {
        "commit_id":"abc123",
        "repo":"CodeKnowledge",
        "parent_commit":None,
        "changed_files":[
            ChangedFile(
                path="app/main.py",
                change_type="modified"
            )
        ],
        "provenance":"Other"
    }

    event = CommitEvent(**event_data)

    assert event.provenance == Provenance.Other

def test_event_invalid_provenance_commit():
    event_data = {
        "commit_id":"abc123",
        "repo":"CodeKnowledge",
        "parent_commit":None,
        "changed_files":[
            ChangedFile(
                path="app/main.py",
                change_type="modified"
            )
        ],
        "provenance":"Unknown"
    }

    with pytest.raises(ValidationError):
        CommitEvent(**event_data)

def test_event_empty_commit():
    event_data = {
        "commit_id":"abc123",
        "repo":"CodeKnowledge",
        "parent_commit":None,
        "changed_files":[],
        "provenance":"CK"
    }

    event = CommitEvent(**event_data)

    assert event.changed_files == []
