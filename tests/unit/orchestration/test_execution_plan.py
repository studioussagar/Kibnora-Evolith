
from datetime import datetime, timezone

import pytest

from app.orchestration.models import (
    ExecutionPlan,
    ExecutionTask,
    PlanStatus,
    TaskStatus,
)
from app.orchestration.execution_plan import (
    validate_execution_plan,
    validate_dependencies,
    get_ready_tasks,
    is_plan_complete,
)


def create_task(
    task_id: str,
    dependencies: list[str] | None = None,
    status: TaskStatus = TaskStatus.PENDING,
) -> ExecutionTask:
    return ExecutionTask(
        task_id=task_id,
        agent_type="test_agent",
        description=f"Test task {task_id}",
        dependencies=dependencies or [],
        status=status,
        input_context={},
    )


def create_plan(tasks: list[ExecutionTask]) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id="plan_1",
        event_id="event_1",
        tasks=tasks,
        status=PlanStatus.DRAFT,
        created_at=datetime.now(timezone.utc),
    )


# -------------------------
# validate_execution_plan
# -------------------------

def test_validate_execution_plan_with_valid_plan():
    plan = create_plan([
        create_task("task_1"),
        create_task("task_2", dependencies=["task_1"]),
    ])

    validate_execution_plan(plan)


def test_validate_execution_plan_with_duplicate_task_ids():
    plan = create_plan([
        create_task("task_1"),
        create_task("task_1"),
    ])

    with pytest.raises(ValueError, match="duplicate"):
        validate_execution_plan(plan)


# -------------------------
# validate_dependencies
# -------------------------

def test_validate_dependencies_with_missing_dependency():
    plan = create_plan([
        create_task("task_1", dependencies=["task_99"]),
    ])

    with pytest.raises(ValueError, match="nonexistent"):
        validate_dependencies(plan)


def test_validate_dependencies_with_self_dependency():
    plan = create_plan([
        create_task("task_1", dependencies=["task_1"]),
    ])

    with pytest.raises(ValueError, match="itself"):
        validate_dependencies(plan)


def test_validate_dependencies_with_circular_dependency():
    plan = create_plan([
        create_task("task_1", dependencies=["task_2"]),
        create_task("task_2", dependencies=["task_3"]),
        create_task("task_3", dependencies=["task_1"]),
    ])

    with pytest.raises(ValueError, match="circular"):
        validate_dependencies(plan)


def test_validate_dependencies_with_valid_dependency_chain():
    plan = create_plan([
        create_task("task_1"),
        create_task("task_2", dependencies=["task_1"]),
        create_task("task_3", dependencies=["task_2"]),
    ])

    validate_dependencies(plan)


# -------------------------
# get_ready_tasks
# -------------------------

def test_get_ready_tasks_returns_independent_tasks():
    plan = create_plan([
        create_task("task_1"),
        create_task("task_2"),
        create_task("task_3", dependencies=["task_1"]),
    ])

    ready_tasks = get_ready_tasks(plan)

    assert {task.task_id for task in ready_tasks} == {
        "task_1",
        "task_2",
    }


def test_get_ready_tasks_returns_task_when_dependency_completed():
    plan = create_plan([
        create_task("task_1", status=TaskStatus.COMPLETED),
        create_task("task_2", dependencies=["task_1"]),
    ])

    ready_tasks = get_ready_tasks(plan)

    assert [task.task_id for task in ready_tasks] == ["task_2"]


def test_get_ready_tasks_does_not_return_running_tasks():
    plan = create_plan([
        create_task("task_1", status=TaskStatus.RUNNING),
    ])

    ready_tasks = get_ready_tasks(plan)

    assert ready_tasks == []


def test_get_ready_tasks_does_not_return_task_with_incomplete_dependency():
    plan = create_plan([
        create_task("task_1"),
        create_task("task_2", dependencies=["task_1"]),
    ])

    ready_tasks = get_ready_tasks(plan)

    assert [task.task_id for task in ready_tasks] == ["task_1"]


# -------------------------
# is_plan_complete
# -------------------------

@pytest.mark.parametrize(
    "status",
    [
        TaskStatus.COMPLETED,
        TaskStatus.FAILED,
        TaskStatus.SKIPPED,
        TaskStatus.CANCELLED,
    ],
)
def test_is_plan_complete_when_all_tasks_are_terminal(status):
    plan = create_plan([
        create_task("task_1", status=status),
        create_task("task_2", status=status),
    ])

    assert is_plan_complete(plan) is True


@pytest.mark.parametrize(
    "status",
    [
        TaskStatus.PENDING,
        TaskStatus.READY,
        TaskStatus.RUNNING,
    ],
)
def test_is_plan_incomplete_when_task_is_not_terminal(status):
    plan = create_plan([
        create_task("task_1", status=status),
    ])

    assert is_plan_complete(plan) is False


def test_is_plan_complete_with_empty_plan():
    plan = create_plan([])

    assert is_plan_complete(plan) is False
