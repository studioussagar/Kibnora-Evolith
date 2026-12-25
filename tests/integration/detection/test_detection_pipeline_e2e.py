from git import Repo

from app.events.git_events import create_commit_event
from app.detection.detection_pipeline import run_detection_pipeline
from app.detection.models import AnalysisStatus, ChangeCategory
from app.detection.classifier.llm_semantic_classifier import LLMSemanticClassifier
from app.llm.config import load_llm_config
from app.llm.client import LLMClient
from app.llm.providers.gemini import GeminiProvider
from app.llm.routing import GeminiModelRouter


def test_detection_pipeline_with_real_git_and_gemini(tmp_path):
    repo = Repo.init(tmp_path)

    repo.config_writer().set_value(
        "user",
        "name",
        "Kibnora Integration Test",
    ).release()

    repo.config_writer().set_value(
        "user",
        "email",
        "integration-test@kibnora.local",
    ).release()

    source_file = tmp_path / "app" / "security" / "auth.py"
    source_file.parent.mkdir(parents=True)

    source_file.write_text(
        """
def check_access(user):
    return user is not None
""",
        encoding="utf-8",
    )

    repo.index.add(["app/security/auth.py"])
    baseline_commit = repo.index.commit("Initial baseline")

    source_file.write_text(
        """
def authenticate_user(username, password):
    if not username or not password:
        raise ValueError("Credentials are required")

    return verify_credentials(username, password)


def verify_credentials(username, password):
    return username == "admin" and password == "secure"
""",
        encoding="utf-8",
    )

    repo.index.add(["app/security/auth.py"])
    current_commit = repo.index.commit("Add user authentication")

    assert current_commit.hexsha != baseline_commit.hexsha

    event = create_commit_event(
        repo=repo,
        commit_id=current_commit.hexsha,
        origin="Human",
    )

    assert event.commit_id == current_commit.hexsha
    assert event.repo == str(tmp_path)
    assert len(event.changed_files) == 1

    primary_config, fallback_config = load_llm_config()

    primary_provider = GeminiProvider(
        config=primary_config,
    )

    fallback_provider = GeminiProvider(
        config=fallback_config,
    )

    router = GeminiModelRouter(
        primary_provider=primary_provider,
        fallback_provider=fallback_provider,
    )

    llm_client = LLMClient(
        provider=router,
    )

    llm_classifier = LLMSemanticClassifier(
        llm_client=llm_client,
    )

    result = run_detection_pipeline(
        event=event,
        llm_classifier=llm_classifier,
    )

    print("\nAnalysis Status:", result.analysis_status)
    print("\nPipeline Errors:")
    for error in result.errors:
        print(error)

    print("\nDetected Changes:")
    for change in result.detected_changes:
        print("Path:", change.path)
        print("Parse Status:", change.parsed_change.analysis_status)
        print("Assessments:", change.assessments)

    assert result.commit_id == current_commit.hexsha
    assert result.analysis_status == AnalysisStatus.COMPLETED
    assert len(result.detected_changes) == 1

    detected_change = result.detected_changes[0]

    assert detected_change.path == "app/security/auth.py"
    assert detected_change.parsed_change.analysis_status == AnalysisStatus.COMPLETED
    assert detected_change.parsed_change.added_symbols
    assert detected_change.assessments

    categories = {
        assessment.category
        for assessment in detected_change.assessments
    }

    assert ChangeCategory.SECURITY in categories

    for assessment in detected_change.assessments:
        assert 0.0 <= assessment.confidence <= 1.0
        assert assessment.reason
        assert isinstance(assessment.evidence, list)
