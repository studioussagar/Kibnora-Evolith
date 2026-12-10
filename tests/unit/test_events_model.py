import pytest
from pydantic import ValidationError
from app.events.models import CommitEvent, ChangedFile, Provenance,Change_Types

def test_event_ck_commit():
    event_data = {
        "commit_id" :"abc123",
        "repo":"CodeKnowledge",
        "parent_commit":None,
        "changed_files":[
            ChangedFile(
                path="app/main.py",
                change_type=Change_Types.M
            )
        ],
        "provenance":"CK"
    }

    event = CommitEvent(**event_data)

    assert event.provenance == Provenance.CK
    assert event.changed_files[0].old_path is None

def test_event_human_commit():
    event_data = {
        "commit_id":"abc123",
        "repo":"CodeKnowledge",
        "parent_commit":None,
        "changed_files":[
            ChangedFile(
                path="app/main.py",
                change_type=Change_Types.M
            )
        ],
        "provenance":"Human"
    }

    event = CommitEvent(**event_data)

    assert event.provenance == Provenance.Human
    assert event.changed_files[0].old_path is None

def test_event_other_commit():
    event_data = {
        "commit_id":"abc123",
        "repo":"CodeKnowledge",
        "parent_commit":None,
        "changed_files":[
            ChangedFile(
                path="app/main.py",
                change_type=Change_Types.M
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
                change_type=Change_Types.M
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

def test_renamed_file():
    changed_file = ChangedFile(
        path="app/new_agent.py",
        old_path="app/old_agent.py",
        change_type=Change_Types.R
    )

    assert changed_file.path == "app/new_agent.py"
    assert changed_file.old_path == "app/old_agent.py"

    