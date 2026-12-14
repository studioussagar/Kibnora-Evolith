from app.detection.models import ParsedChange, AnalysisStatus
from git import Commit,Tree as GitTree
from pygments.lexers import guess_lexer_for_filename
from pygments.util import ClassNotFound
from app.events.models import ChangedFile,Change_Types
import importlib,hashlib, textwrap
from tree_sitter import Language, Parser, Tree as SyntaxTree


LANGUAGE_REGISTRY = {
    "Python": "tree_sitter_python",
    "JavaScript": "tree_sitter_javascript",
    "TypeScript": "tree_sitter_typescript",
    "Java": "tree_sitter_java",
    "C++": "tree_sitter_cpp",
}

def get_language_tree_parser(language:str) -> Parser|None:
    module_name = LANGUAGE_REGISTRY.get(language)

    if module_name is None:
        return None

    try:
        grammer_module = importlib.import_module(module_name)
        language_object = Language(grammer_module.language())
        parser = Parser(language_object)
        return parser
    except (ImportError, AttributeError, TypeError, ValueError):
        return None


def tree_retrieval_helper(
    tree: GitTree,
    file: ChangedFile,
    is_current: bool
) -> bytes | None:

    if is_current:
        if file.change_type == Change_Types.D:
            return None

        target_path = file.path

    else:
        if file.change_type == Change_Types.A:
            return None

        if file.change_type == Change_Types.R:
            target_path = file.old_path
        else:
            target_path = file.path

    if not target_path:
        return None

    try:
        blob = tree / target_path
        return blob.data_stream.read()

    except (KeyError, ValueError):
        return None

def language_detector(file:str ,blob_data:bytes|None) -> str|None:
    if blob_data is None:
        return None
    if b"\x00" in blob_data[:1024]:
        return None

    code_text = blob_data.decode("utf-8", errors = "replace")
    try:
        lexer = guess_lexer_for_filename(file, code_text)
        return lexer.name
    except ClassNotFound:
        return None
     
def generate_syntax_tree(source_code: bytes, langauge: str):
    parser = get_language_tree_parser(language= langauge)
    if parser is None:
        return None

    syntax_tree = parser.parse(source_code)
    return syntax_tree


def parse_file_version(
    source_code: bytes,
    file_path: str
) -> tuple[dict[str, list], str | None, list[str]]:

    structure = {
        "functions": [],
        "classes": [],
        "methods": [],
        "nested_functions": [],
        "imports": []
    }

    errors = []

    language = language_detector(
        file=file_path,
        blob_data=source_code
    )

    if language is None:
        errors.append(f"Could not identify language: {file_path}")
        return structure, None, errors

    syntax_tree = generate_syntax_tree(
        source_code=source_code,
        langauge=language
    )

    if syntax_tree is None:
        errors.append(f"Parser unavailable for language: {language}")
        return structure, language, errors

    if syntax_tree.root_node.has_error:
        errors.append(f"Syntax errors detected in: {file_path}")

    try:
        structure = extract_structure(
            root_node=syntax_tree.root_node,
            blob_data=source_code
        )

    except (AttributeError, TypeError, UnicodeDecodeError) as exc:
        errors.append(
            f"Structural extraction failed for {file_path}: {exc}"
        )

    return structure, language, errors


def extract_node_name(node)-> str|None:
    name_node = node.child_by_field_name("name")
    if not name_node:
        return None
    func_name = name_node.text.decode("utf-8")
    return func_name

def extract_structure(
    root_node,
    n_dict: dict[str, list[str]] | None = None,
    class_context: str | None = None,
    function_context: str | None = None,
    blob_data : bytes | None = None
) -> dict[str, list] :

    if n_dict is None:
        n_dict = {
            "functions": [],
            "classes": [],
            "methods": [],
            "nested_functions": [],
            "imports":[]
        }

    n_type = root_node.type
    n_name = extract_node_name(root_node)

    if n_type == "class_definition" and n_name:
        if class_context:
            current_class = f"{class_context}.{n_name}"
        else:
            current_class = n_name

        n_dict["classes"].append(current_class)

        for child in root_node.named_children:
            extract_structure(
                child,
                n_dict=n_dict,
                class_context=current_class,
                function_context=None,
                blob_data= blob_data
            )

        return n_dict

    if n_type == "function_definition" and n_name:
        src_code = extract_symbol_source(node= root_node,source_code=blob_data)
        src_hash = generate_symbol_source_hash(source_code= src_code)

        if function_context:
            current_function = f"{function_context}.{n_name}"
            n_dict["nested_functions"].append((current_function,src_hash))

        elif class_context:
            current_function = f"{class_context}.{n_name}"
            n_dict["methods"].append((current_function,src_hash))

        else:
            current_function = n_name
            n_dict["functions"].append((current_function,src_hash))

        for child in root_node.named_children:
            extract_structure(
                child,
                n_dict=n_dict,
                class_context=class_context,
                function_context=current_function,
                blob_data= blob_data
            )

        return n_dict

    if n_type == "import_statement" or n_type == "import_from_statement":
        n_dict["imports"].append(root_node.text.decode("utf-8"))

    for child in root_node.named_children:
        extract_structure(
            child,
            n_dict=n_dict,
            class_context=class_context,
            function_context=function_context,
            blob_data= blob_data
        )

    return n_dict

def extract_symbol_source(node, source_code: bytes) -> bytes:
    return source_code[node.start_byte:node.end_byte]

def generate_symbol_source_hash(source_code:bytes,)-> str:
    normalized = textwrap.dedent(source_code.decode("utf-8")).strip().encode("utf-8")
    hex_dig = hashlib.sha256(normalized).hexdigest()
    return hex_dig

def tuple_to_dict(symbols:dict[str,list])->dict:
    res = {}
    for i in ("functions","nested_functions","methods"):
        for name,hash_val in symbols.get(i,[]):
            res[name] = hash_val
    return res

def compare_symbols(previous_symbols: dict[str,list], current_symbols: dict[str,list])->dict[str,list]:
    status = {
        "added":[],
        "removed":[],
        "modified":[],
        "unmodified":[]
    }
    current = tuple_to_dict(current_symbols)
    previous = tuple_to_dict(previous_symbols)

    for name, current_hash in current.items():
        if name not in previous:
            status["added"].append(name)
        elif current_hash != previous[name]:
            status["modified"].append(name)
        else:
            status["unmodified"].append(name)

    for name in previous:
        if name not in current:
            status["removed"].append(name)

    return status

def compare_imports(current_imports:list, previous_imports:list):
    imp_status = {
        "added_imports":[],
        "removed_imports": []
    }
    for name in current_imports:
        if name not in previous_imports:
            imp_status["added_imports"].append(name)
    for name in previous_imports:
        if name not in current_imports:
            imp_status["removed_imports"].append(name)

    return imp_status



def parse_file_diff(
    commit: Commit,
    changed_file: ChangedFile
) -> ParsedChange:

    errors = []

    # Determine which versions should exist.
    current_expected = changed_file.change_type != Change_Types.D

    previous_expected = (
        bool(commit.parents)
        and changed_file.change_type != Change_Types.A
    )

    # Retrieve current version.
    current_blob = tree_retrieval_helper(
        tree=commit.tree,
        file=changed_file,
        is_current=True
    )

    # Retrieve previous version.
    previous_blob = None

    if commit.parents:
        previous_blob = tree_retrieval_helper(
            tree=commit.parents[0].tree,
            file=changed_file,
            is_current=False
        )

    # Detect unexpected retrieval failures.
    if current_expected and current_blob is None:
        errors.append(
            f"Could not retrieve current file: {changed_file.path}"
        )

    if previous_expected and previous_blob is None:
        errors.append(
            f"Could not retrieve previous file: "
            f"{changed_file.old_path or changed_file.path}"
        )

    # Initialize empty structures for both versions.
    empty_structure = {
        "functions": [],
        "classes": [],
        "methods": [],
        "nested_functions": [],
        "imports": []
    }

    current_structure = empty_structure.copy()
    previous_structure = empty_structure.copy()

    current_language = None
    previous_language = None

    successful_parses = 0
    expected_parses = int(current_expected) + int(previous_expected)

    # Parse current version.
    if current_blob is not None:
        current_structure, current_language, parse_errors = (
            parse_file_version(
                source_code=current_blob,
                file_path=changed_file.path
            )
        )

        if not parse_errors or (
            parse_errors == [
                f"Syntax errors detected in: {changed_file.path}"
            ]
        ):
            successful_parses += 1

        errors.extend(parse_errors)

    # Parse previous version.
    previous_path = changed_file.old_path or changed_file.path

    if previous_blob is not None:
        previous_structure, previous_language, parse_errors = (
            parse_file_version(
                source_code=previous_blob,
                file_path=previous_path
            )
        )

        if not parse_errors or (
            parse_errors == [
                f"Syntax errors detected in: {previous_path}"
            ]
        ):
            successful_parses += 1

        errors.extend(parse_errors)

    # Select the available language for the ParsedChange model.
    language = current_language or previous_language

    # Compare symbols.
    symbols = compare_symbols(
        previous_symbols=previous_structure,
        current_symbols=current_structure
    )

    # Compare imports.
    imports = compare_imports(
        current_imports=current_structure["imports"],
        previous_imports=previous_structure["imports"]
    )

    # Determine analysis status.
    if successful_parses == 0:
        analysis_status = AnalysisStatus.FAILED
    elif errors:
        analysis_status = AnalysisStatus.PARTIAL
    else:
        analysis_status = AnalysisStatus.COMPLETED

    # Construct result.
    return ParsedChange(
        path=changed_file.path,
        old_path=changed_file.old_path,
        language=language,
        change_type=changed_file.change_type,
        added_symbols=symbols["added"],
        removed_symbols=symbols["removed"],
        modified_symbols=symbols["modified"],
        added_imports=imports["added_imports"],
        removed_imports=imports["removed_imports"],
        analysis_status=analysis_status,
        errors=errors
    )
