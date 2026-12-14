from app.detection.diff_parser import extract_structure

def _extract(source, python_syntax_tree):
    tree = python_syntax_tree(source)
    assert tree is not None
    return extract_structure(root_node=tree.root_node, blob_data=source)

def test_extract_top_level_functions(load_source, python_syntax_tree):
    result = _extract(load_source("basic_functions.py"), python_syntax_tree)
    names = [item[0] for item in result["functions"]]
    assert names == ["login", "logout"]

def test_extract_class_methods(load_source, python_syntax_tree):
    result = _extract(load_source("class_methods.py"), python_syntax_tree)
    names = [item[0] for item in result["methods"]]
    assert names == ["User.login", "User.logout"]

def test_extract_nested_functions(load_source, python_syntax_tree):
    result = _extract(load_source("nested_functions.py"), python_syntax_tree)
    names = [item[0] for item in result["nested_functions"]]
    assert "User.login.validate" in names
    assert "User.login.check_permissions" in names

def test_extract_imports(load_source, python_syntax_tree):
    result = _extract(load_source("imports.py"), python_syntax_tree)
    for statement in (
        "import os",
        "import json",
        "from pathlib import Path",
        "from typing import Optional",
        "import logging",
    ):
        assert statement in result["imports"]

def test_extract_mixed_structure(load_source, python_syntax_tree):
    result = _extract(load_source("mixed_structure.py"), python_syntax_tree)
    assert "User" in result["classes"]
    assert [item[0] for item in result["methods"]] == ["User.login"]
    assert [item[0] for item in result["nested_functions"]] == ["User.login.validate"]
    assert [item[0] for item in result["functions"]] == ["register"]
