from app.events.models import CommitEvent, ChangedFile
from app.git.repository import open_repository
from app.git.commits import retrieve_commit
from app.detection.diff_parser import parse_file_diff
from git import Repo, Commit
from app.detection.models import ChangeDetectionResult, ParsedChange, DetectedChange,AnalysisStatus

def retrieve_event_commit(event: CommitEvent) -> Commit:
    repo = open_repository(event.repo)
    commit = retrieve_commit(repo= repo, commit_id= event.commit_id)

    return commit

def process_changed_file(commit: Commit, changed_files: ChangedFile) -> ParsedChange:
    parsed = parse_file_diff(commit= commit, changed_file= changed_files)

    return parsed

def aggregate_results(commit_id:str, parsed_changes:list[ParsedChange])-> ChangeDetectionResult:
    if parsed_changes is None:
        return ChangeDetectionResult(
            commit_id= commit_id,
            detected_changes= [],
            unclassified_files= [],
            errors= [],
            analysis_status= AnalysisStatus.COMPLETED
        )
    
    detected = []
    unclassified_files = []
    errors_list = []
    fail = 0
    partial = 0

    for parsed_change in parsed_changes:
        detected.append(
            DetectedChange(
                path= parsed_change.path,
                old_path= parsed_change.old_path,
                change_type= parsed_change.change_type,
                parsed_change= parsed_change,
                assessments= []
            )
        )
        if parsed_change.analysis_status != AnalysisStatus.COMPLETED:
            unclassified_files.append(parsed_change.path)
            if parsed_change.analysis_status == AnalysisStatus.PARTIAL:
                partial+=1
            else:
                fail+=1
        if parsed_change.errors:
            errors_list.extend(parsed_change.errors)
    len_of_parsed = len(parsed_changes)
    if (fail + partial) == 0:
        return ChangeDetectionResult(
            commit_id= commit_id,
            detected_changes= detected,
            unclassified_files= [],
            errors= [],
            analysis_status= AnalysisStatus.COMPLETED
        )    
    
    elif fail == len_of_parsed:
        return ChangeDetectionResult(
            commit_id= commit_id,
            detected_changes= detected,
            unclassified_files= unclassified_files,
            errors= errors_list,
            analysis_status= AnalysisStatus.FAILED
        )  
    
    else:
        return ChangeDetectionResult(
            commit_id= commit_id,
            detected_changes= detected,
            unclassified_files= unclassified_files,
            errors= errors_list,
            analysis_status= AnalysisStatus.PARTIAL
        )  

def detect_changes(event: CommitEvent)-> ChangeDetectionResult:
    retrieved_commit = retrieve_event_commit(event= event)

    parse_list = []
    for file in event.changed_files:
        try:
            processed = process_changed_file(commit= retrieved_commit, changed_files= file)
            parse_list.append(processed)
        except Exception as exc:
            failed = ParsedChange(
                path= file.path,
                old_path= file.old_path,
                change_type= file.change_type,
                analysis_status= AnalysisStatus.FAILED,
                errors= [str(exc)]
            )
            parse_list.append(failed)

    result = aggregate_results(commit_id= event.commit_id, parsed_changes= parse_list)

    return result

