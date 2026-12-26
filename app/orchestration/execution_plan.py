from app.orchestration.models import ExecutionPlan, ExecutionTask, TaskStatus, PlanStatus


def validate_execution_plan(plan: ExecutionPlan) -> None:
    """Validate the execution plan's task IDs and dependencies."""

    task_ids = [task.task_id for task in plan.tasks]

    if len(task_ids) != len(set(task_ids)):
        raise ValueError("Execution plan contains duplicate task IDs")

    validate_dependencies(plan)


def validate_dependencies(plan: ExecutionPlan) -> None:
    """Validate dependency references and detect circular dependencies."""

    task_ids = {task.task_id for task in plan.tasks}

    dependencies = {
        task.task_id: task.dependencies
        for task in plan.tasks
    }

    for task in plan.tasks:
        for dependency in task.dependencies:

            if dependency not in task_ids:
                raise ValueError(
                    f"Task '{task.task_id}' depends on "
                    f"nonexistent task '{dependency}'"
                )

            if dependency == task.task_id:
                raise ValueError(
                    f"Task '{task.task_id}' cannot depend on itself"
                )

    visited = set()
    recursion_stack = set()

    def has_cycle(task_id: str) -> bool:

        if task_id in recursion_stack:
            return True

        if task_id in visited:
            return False

        visited.add(task_id)
        recursion_stack.add(task_id)

        for dependency in dependencies[task_id]:
            if has_cycle(dependency):
                return True

        recursion_stack.remove(task_id)

        return False

    for task_id in task_ids:
        if has_cycle(task_id):
            raise ValueError("Execution plan contains circular dependencies")


def get_ready_tasks(plan: ExecutionPlan) -> list[ExecutionTask]:
    """Return tasks whose dependencies have completed."""

    completed_task_ids = {task.task_id for task in plan.tasks if task.status == TaskStatus.COMPLETED}

    ready_tasks = []

    for task in plan.tasks:

        if task.status not in (TaskStatus.PENDING, TaskStatus.READY):
            continue

        if all(dependency in completed_task_ids for dependency in task.dependencies):
            ready_tasks.append(task)

    return ready_tasks


def is_plan_complete(plan: ExecutionPlan) -> bool:
    """Return whether all tasks have reached a terminal state."""

    terminal_statuses = {
        TaskStatus.COMPLETED,
        TaskStatus.FAILED,
        TaskStatus.SKIPPED,
        TaskStatus.CANCELLED,
    }
    if not plan.tasks:
        return False
    
    return all(task.status in terminal_statuses for task in plan.tasks)
