
import pytest

from app.events.models import Change_Types
from app.detection.models import (
    AnalysisStatus,
    CategoryAssessment,
    ChangeCategory,
    ChangeDetectionResult,
    DetectedChange,
    ParsedChange,
)
from app.orchestration.models import (
    ExecutionPlan,
    ExecutionTask,
    PlanStatus,
    TaskStatus,
)
from app.orchestration.decision_engine import (
    select_agent,
    prepare_input_context,
    create_tasks,
    establish_dependencies,
    create_execution_plan,
    CATEGORY_AGENT_MAP,
    TASK_DESCRIPTION_MAP,
    AGENT_CATEGORY_MAP,
)


# ---------------------------------------------------------
# Test Fixtures
# ---------------------------------------------------------

@pytest.fixture
def parsed_api_change():
    return ParsedChange(
        path="app/api/routes.py",
        change_type=Change_Types.M,
        language="python",
        added_symbols=["new_endpoint"],
        removed_symbols=[],
        modified_symbols=["existing_endpoint"],
    )


@pytest.fixture
def api_assessment():
    return CategoryAssessment(
        category=ChangeCategory.API,
        confidence=0.95,
        reason="An API endpoint was modified.",
        evidence=["new_endpoint", "existing_endpoint"],
    )


@pytest.fixture
def backend_assessment():
    return CategoryAssessment(
        category=ChangeCategory.BACKEND,
        confidence=0.90,
        reason="Backend implementation was changed.",
        evidence=["app/api/routes.py"],
    )


@pytest.fixture
def documentation_assessment():
    return CategoryAssessment(
        category=ChangeCategory.DOCUMENTATION,
        confidence=0.98,
        reason="Documentation needs updating.",
        evidence=["README.md"],
    )


@pytest.fixture
def detected_api_change(parsed_api_change, api_assessment):
    return DetectedChange(
        path="app/api/routes.py",
        change_type=Change_Types.M,
        parsed_change=parsed_api_change,
        assessments=[api_assessment],
    )


@pytest.fixture
def detection_result(detected_api_change):
    return ChangeDetectionResult(
        commit_id="abc123",
        detected_changes=[detected_api_change],
        analysis_status=AnalysisStatus.COMPLETED,
        errors=[],
    )


# ---------------------------------------------------------
# select_agent()
# ---------------------------------------------------------

def test_select_agent_returns_correct_agent(detection_result):
    selected_agents = select_agent(detection_result)

    assert "api_agent" in selected_agents


def test_select_agent_deduplicates_agents(
    detection_result,
    backend_assessment,
):
    detection_result.detected_changes[0].assessments.append(
        backend_assessment
    )

    selected_agents = select_agent(detection_result)

    # API and BACKEND map to different agents in this case.
    assert len(selected_agents) == 2
    assert len(selected_agents) == len(set(selected_agents))


def test_select_agent_maps_frontend_and_backend_to_code_agent(
    detection_result,
):
    detection_result.detected_changes[0].assessments = [
        CategoryAssessment(
            category=ChangeCategory.FRONTEND,
            confidence=0.9,
            reason="Frontend change.",
            evidence=["frontend component"],
        ),
        CategoryAssessment(
            category=ChangeCategory.BACKEND,
            confidence=0.9,
            reason="Backend change.",
            evidence=["backend service"],
        ),
    ]

    selected_agents = select_agent(detection_result)

    assert selected_agents == ["code_agent"]


def test_select_agent_returns_empty_list_for_no_changes():
    detection_result = ChangeDetectionResult(
        commit_id="empty123",
        detected_changes=[],
        analysis_status=AnalysisStatus.COMPLETED,
        errors=[],
    )

    assert select_agent(detection_result) == []


# ---------------------------------------------------------
# prepare_input_context()
# ---------------------------------------------------------

def test_prepare_input_context_contains_commit_information(
    detection_result,
):
    context = prepare_input_context(
        detection_result=detection_result,
        agent_type="api_agent",
    )

    assert context["commit_id"] == "abc123"
    assert context["analysis_status"] == "completed"


def test_prepare_input_context_includes_relevant_changes(
    detection_result,
):
    context = prepare_input_context(
        detection_result=detection_result,
        agent_type="api_agent",
    )

    assert len(context["changes"]) == 1
    assert context["changes"][0]["path"] == "app/api/routes.py"


def test_prepare_input_context_filters_irrelevant_changes(
    detection_result,
):
    context = prepare_input_context(
        detection_result=detection_result,
        agent_type="database_agent",
    )

    assert context["changes"] == []


def test_prepare_input_context_raises_for_unknown_agent(
    detection_result,
):
    with pytest.raises(ValueError, match="Unknown agent type"):
        prepare_input_context(
            detection_result=detection_result,
            agent_type="unknown_agent",
        )


# ---------------------------------------------------------
# create_tasks()
# ---------------------------------------------------------

def test_create_tasks_creates_task_for_selected_agent(
    detection_result,
):
    tasks = create_tasks(
        detection_results=detection_result,
        selected_agents=["api_agent"],
    )

    assert len(tasks) == 1
    assert tasks[0].agent_type == "api_agent"
    assert tasks[0].status == TaskStatus.PENDING
    assert tasks[0].description == TASK_DESCRIPTION_MAP["api_agent"]


def test_create_tasks_generates_unique_task_ids(
    detection_result,
):
    tasks = create_tasks(
        detection_results=detection_result,
        selected_agents=["api_agent", "database_agent"],
    )

    task_ids = [task.task_id for task in tasks]

    assert len(task_ids) == 2
    assert len(set(task_ids)) == 2


def test_create_tasks_initializes_empty_dependencies(
    detection_result,
):
    tasks = create_tasks(
        detection_results=detection_result,
        selected_agents=["api_agent"],
    )

    assert tasks[0].dependencies == []


def test_create_tasks_raises_for_unknown_agent(
    detection_result,
):
    with pytest.raises(ValueError, match="Unknown Agent Type"):
        create_tasks(
            detection_results=detection_result,
            selected_agents=["unknown_agent"],
        )


def test_create_tasks_returns_empty_list_for_no_agents(
    detection_result,
):
    tasks = create_tasks(
        detection_results=detection_result,
        selected_agents=[],
    )

    assert tasks == []


# ---------------------------------------------------------
# establish_dependencies()
# ---------------------------------------------------------

def test_documentation_task_depends_on_analysis_tasks(
    detection_result,
):
    tasks = create_tasks(
        detection_results=detection_result,
        selected_agents=[
            "api_agent",
            "database_agent",
            "document_updater",
        ],
    )

    establish_dependencies(
        tasks=tasks,
        detection_result=detection_result,
    )

    analysis_task_ids = {
        task.task_id
        for task in tasks
        if task.agent_type != "document_updater"
    }

    documentation_task = next(
        task for task in tasks
        if task.agent_type == "document_updater"
    )

    assert set(documentation_task.dependencies) == analysis_task_ids


def test_analysis_tasks_have_no_dependencies(
    detection_result,
):
    tasks = create_tasks(
        detection_results=detection_result,
        selected_agents=["api_agent", "database_agent"],
    )

    establish_dependencies(
        tasks=tasks,
        detection_result=detection_result,
    )

    for task in tasks:
        assert task.dependencies == []


def test_documentation_task_without_analysis_has_no_dependencies(
    detection_result,
):
    tasks = create_tasks(
        detection_results=detection_result,
        selected_agents=["document_updater"],
    )

    establish_dependencies(
        tasks=tasks,
        detection_result=detection_result,
    )

    assert tasks[0].dependencies == []


# ---------------------------------------------------------
# create_execution_plan()
# ---------------------------------------------------------

def test_create_execution_plan_returns_execution_plan(
    detection_result,
):
    plan = create_execution_plan(
        detection_result=detection_result,
        event_id="event123",
    )

    assert isinstance(plan, ExecutionPlan)
    assert plan.event_id == "event123"
    assert plan.status == PlanStatus.READY


def test_create_execution_plan_generates_plan_id(
    detection_result,
):
    plan = create_execution_plan(
        detection_result=detection_result,
        event_id="event123",
    )

    assert plan.plan_id
    assert isinstance(plan.plan_id, str)


def test_create_execution_plan_contains_selected_agents(
    detection_result,
):
    plan = create_execution_plan(
        detection_result=detection_result,
        event_id="event123",
    )

    plan_agent_types = {
        task.agent_type for task in plan.tasks
    }

    assert plan_agent_types == {"api_agent"}


def test_create_execution_plan_validates_dependencies(
    detection_result,
):
    plan = create_execution_plan(
        detection_result=detection_result,
        event_id="event123",
    )

    # If validation fails, create_execution_plan raises an exception.
    assert plan.status == PlanStatus.READY


def test_create_execution_plan_with_empty_detection_result():
    detection_result = ChangeDetectionResult(
        commit_id="empty123",
        detected_changes=[],
        analysis_status=AnalysisStatus.COMPLETED,
        errors=[],
    )

    plan = create_execution_plan(
        detection_result=detection_result,
        event_id="event123",
    )

    assert plan.tasks == []
    assert plan.status == PlanStatus.READY
