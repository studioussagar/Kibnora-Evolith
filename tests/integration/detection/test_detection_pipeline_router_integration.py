
from unittest.mock import Mock
import json

import pytest
from git import Repo

from app.events.git_events import create_commit_event
from app.detection.detection_pipeline import run_detection_pipeline
from app.detection.models import AnalysisStatus, ChangeCategory
from app.detection.classifier.llm_semantic_classifier import LLMSemanticClassifier
from app.llm.client import LLMClient
from app.llm.models import LLMRequest, LLMResult, LLMTask
from app.llm.exceptions import LLMQuotaExceededError
from app.llm.routing import GeminiModelRouter


@pytest.fixture
def valid_llm_result():
    return LLMResult(
        content=json.dumps(
            {
                "assessments": [
                    {
                        "category": "SECURITY",
                        "confidence": 0.9,
                        "reason": "Authentication logic changed.",
                        "evidence": ["app/security/auth.py"],
                    }
                ]
            }
        ),
        task=LLMTask.CLASSIFICATION,
        model="gemini-3.5-flash-lite",
        usage={},
    )


def _make_repo(tmp_path):
    repo = Repo.init(tmp_path)
    repo.config_writer().set_value("user", "name", "Test").release()
    repo.config_writer().set_value("user", "email", "t@t.com").release()

    source_file = tmp_path / "app" / "security" / "auth.py"
    source_file.parent.mkdir(parents=True)
    source_file.write_text(
        "def check_access(user):\n    return user is not None\n",
        encoding="utf-8",
    )
    repo.index.add(["app/security/auth.py"])
    repo.index.commit("baseline")

    source_file.write_text(
        "def authenticate_user(username, password):\n    "
        "return verify_credentials(username, password)\n",
        encoding="utf-8",
    )
    repo.index.add(["app/security/auth.py"])
    repo.index.commit("add auth")

    return repo


@pytest.fixture
def commit_event(tmp_path):
    repo = _make_repo(tmp_path)
    commit = repo.head.commit
    return create_commit_event(
        repo=repo,
        commit_id=commit.hexsha,
        origin="Human",
    )


@pytest.fixture
def primary_provider(valid_llm_result):
    provider = Mock()
    provider.generate.return_value = valid_llm_result
    return provider


@pytest.fixture
def fallback_provider(valid_llm_result):
    provider = Mock()
    provider.generate.return_value = valid_llm_result
    return provider


@pytest.fixture
def router(primary_provider, fallback_provider):
    return GeminiModelRouter(
        primary_provider=primary_provider,
        fallback_provider=fallback_provider,
    )


@pytest.fixture
def llm_classifier(router):
    return LLMSemanticClassifier(llm_client=LLMClient(provider=router))


def test_detection_pipeline_uses_router_primary_provider(
    commit_event,
    llm_classifier,
    router,
    primary_provider,
    fallback_provider,
):
    """The detection pipeline routes classification through the configured
    router's primary provider, not the provider directly."""
    result = run_detection_pipeline(
        event=commit_event,
        llm_classifier=llm_classifier,
    )

    assert result.analysis_status == AnalysisStatus.COMPLETED
    assert len(result.detected_changes) == 1

    detected_change = result.detected_changes[0]
    categories = {
        assessment.category for assessment in detected_change.assessments
    }
    assert ChangeCategory.SECURITY in categories

    primary_provider.generate.assert_called()
    fallback_provider.generate.assert_not_called()

    call_args = primary_provider.generate.call_args
    request = (
        call_args.args[0]
        if call_args.args
        else call_args.kwargs["request"]
    )
    assert isinstance(request, LLMRequest)
    assert request.task == LLMTask.CLASSIFICATION


def test_detection_pipeline_quota_exhaustion_routes_to_fallback(
    commit_event,
    llm_classifier,
    router,
    primary_provider,
    fallback_provider,
):
    """When the primary provider exhausts its daily quota, the pipeline
    completes via the fallback provider instead of failing."""
    primary_provider.generate.side_effect = LLMQuotaExceededError(
        "primary quota exhausted"
    )

    result = run_detection_pipeline(
        event=commit_event,
        llm_classifier=llm_classifier,
    )

    assert result.analysis_status == AnalysisStatus.COMPLETED
    assert len(result.detected_changes) == 1

    detected_change = result.detected_changes[0]
    categories = {
        assessment.category for assessment in detected_change.assessments
    }
    assert ChangeCategory.SECURITY in categories

    primary_provider.generate.assert_called()
    fallback_provider.generate.assert_called()
    assert router.primary_quota_exhausted_date is not None
