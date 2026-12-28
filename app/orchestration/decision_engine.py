from app.detection.models import ChangeDetectionResult, ChangeCategory
from app.orchestration.models import ExecutionPlan, ExecutionTask, TaskStatus, PlanStatus
import uuid
from datetime import datetime, timezone
from app.orchestration.execution_plan import validate_execution_plan

CATEGORY_AGENT_MAP = {
    ChangeCategory.API: "api_agent",
    ChangeCategory.DATABASE: "database_agent",
    ChangeCategory.SECURITY: "security_agent",
    ChangeCategory.ARCHITECTURE: "architecture_agent",
    ChangeCategory.CONFIGURATION: "configuration_agent",
    ChangeCategory.DEPENDENCY: "dependency_agent",
    ChangeCategory.TESTING: "testing_agent",
    ChangeCategory.DOCUMENTATION: "document_updater",
    ChangeCategory.FRONTEND: "code_agent",
    ChangeCategory.BACKEND: "code_agent",
}

TASK_DESCRIPTION_MAP = {
    "api_agent": "Analyze API-related changes, including endpoints, request and response schemas, and API contracts.",
    "architecture_agent": "Analyze architectural changes, component relationships, system structure, and design implications.",
    "code_agent": "Analyze code changes, implementation logic, and potential code-level impacts across frontend and backend components.",
    "configuration_agent": "Analyze configuration changes, environment settings, application configuration, and potential configuration inconsistencies.",
    "database_agent": "Analyze database changes, including schemas, models, migrations, and data relationships.",
    "dependency_agent": "Analyze dependency changes, package versions, compatibility, and potential dependency conflicts.",
    "security_agent": "Analyze security-related changes, potential vulnerabilities, and security implications.",
    "testing_agent": "Analyze testing-related changes, test coverage, test structure, and potential testing gaps.",
    "document_updater": "Analyze documentation impacts and identify documentation files that require updates based on repository changes.",
}

AGENT_CATEGORY_MAP = {
    "api_agent": {ChangeCategory.API},
    "architecture_agent": {ChangeCategory.ARCHITECTURE},
    "code_agent": {ChangeCategory.FRONTEND,ChangeCategory.BACKEND},
    "configuration_agent": {ChangeCategory.CONFIGURATION},
    "database_agent": {ChangeCategory.DATABASE},
    "dependency_agent": {ChangeCategory.DEPENDENCY},
    "security_agent": {ChangeCategory.SECURITY},
    "testing_agent": {ChangeCategory.TESTING},
    "document_updater": {ChangeCategory.DOCUMENTATION}
}

def create_execution_plan(detection_result: ChangeDetectionResult, event_id: str) -> ExecutionPlan:
    selected_agents = select_agent(detection_results= detection_result)
    tasks = create_tasks(detection_results= detection_result, selected_agents= selected_agents)

    tasks = establish_dependencies(tasks= tasks, detection_result= detection_result)

    execution_plan = ExecutionPlan(
        plan_id= str(uuid.uuid4()),
        event_id= event_id,
        tasks = tasks,
        status= PlanStatus.READY,
        created_at= datetime.now(timezone.utc)
    )
    validate_execution_plan(execution_plan)

    return execution_plan

def prepare_input_context(detection_result: ChangeDetectionResult, agent_type: str) -> dict:
    """Prepare agent-specific context from detected changes."""
    relevant_categories = AGENT_CATEGORY_MAP.get(agent_type)
    if relevant_categories is None:
        raise ValueError(f"Unknown agent type: {agent_type}")
    relevant_changes = []
    for detected_change in detection_result.detected_changes:
        matching_assessments = [assessment for assessment in detected_change.assessments if assessment.category in relevant_categories]
        if not matching_assessments:
            continue
        relevant_changes.append({
            "path": detected_change.path,
            "old_path": detected_change.old_path,
            "change_type": detected_change.change_type.value,
            "parsed_change": detected_change.parsed_change.model_dump(
                mode="json"
            ),
            "assessments": [
                assessment.model_dump(mode="json")
                for assessment in matching_assessments
            ],
        })

    return {
        "commit_id": detection_result.commit_id,
        "analysis_status": detection_result.analysis_status.value,
        "changes": relevant_changes,
    }

def select_agent(detection_results: ChangeDetectionResult) -> list[str]:
    x = set()
    for detected_change in detection_results.detected_changes:
        for assessment in detected_change.assessments:
            category = assessment.category
            agent_type = CATEGORY_AGENT_MAP.get(category)
            if agent_type:
                x.add(agent_type)
    return sorted(list(x))

def create_tasks(detection_results: ChangeDetectionResult, selected_agents: list[str]) -> list[ExecutionTask]:
    execution_tasks = []
    for i in selected_agents:
        task_id = str(uuid.uuid4())
        task_description = TASK_DESCRIPTION_MAP.get(i)
        if not task_description:
            raise ValueError(f"Unknown Agent Type:{i}")
        context = prepare_input_context(agent_type = i, detection_result= detection_results)
        exec = ExecutionTask(
            task_id= task_id,
            agent_type= i,
            description= task_description,
            status= TaskStatus.PENDING,
            input_context= context,
            dependencies= []
        )

        execution_tasks.append(exec)

    return execution_tasks


def establish_dependencies(tasks: list[ExecutionTask], detection_result: ChangeDetectionResult) -> list[ExecutionTask]:
    documentation_tasks = [task for task in tasks if task.agent_type == "document_updater"]

    analysis_tasks = [task for task in tasks if task.agent_type != "document_updater"]

    for documentation_task in documentation_tasks:
        documentation_task.dependencies = [task.task_id for task in analysis_tasks]

    return tasks
