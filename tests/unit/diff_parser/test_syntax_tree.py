from app.detection.diff_parser import get_language_tree_parser, generate_syntax_tree

def test_python_parser_available():
    assert get_language_tree_parser("Python") is not None

def test_unsupported_language():
    assert get_language_tree_parser("Ruby") is None

def test_generate_python_syntax_tree():
    source = b"def login():\n    return True\n"
    tree = generate_syntax_tree(source, "Python")
    assert tree is not None
    assert tree.root_node.type == "module"

def test_invalid_python_syntax_still_returns_tree():
    source = b"def login(\n    return True\n"
    tree = generate_syntax_tree(source, "Python")
    assert tree is not None
    assert tree.root_node.has_error
