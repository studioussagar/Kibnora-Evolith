from app.detection.diff_parser import extract_symbol_source


def test_extract_function_source(load_source, python_syntax_tree):
    source = load_source("basic_functions.py")
    tree = python_syntax_tree(source)
    node = tree.root_node.named_children[0]
    extracted = extract_symbol_source(node=node, source_code=source)
    assert b"def login(username):" in extracted
    assert b"validate_user(username)" in extracted
    assert b"return True" in extracted


def test_extract_method_source(load_source, python_syntax_tree):
    source = load_source("class_methods.py")
    tree = python_syntax_tree(source)
    class_node = tree.root_node.named_children[0]

    def find_function_nodes(node):
        functions = []
        if node.type == "function_definition":
            functions.append(node)
        for child in node.named_children:
            functions.extend(find_function_nodes(child))
        return functions

    method_nodes = find_function_nodes(class_node)
    method_node = method_nodes[0]
    extracted = extract_symbol_source(node=method_node, source_code=source)
    assert b"def login(self):" in extracted
    assert b"return True" in extracted


def test_extract_symbol_source(python_syntax_tree):
    # 1. Sample Python source code
    source_code = b"""
import os

def login(username):
    validate_user(username)
    return True

class User:
    def logout(self):
        print("User logged out")

    def register(self, email):
        print("User registered")
"""

    # 2. Generate the syntax tree
    syntax_tree = python_syntax_tree(source_code)

    assert syntax_tree is not None, "Syntax tree generation failed"

    # 3. Find the function_definition node
    def find_function_nodes(node):
        functions = []

        if node.type == "function_definition":
            functions.append(node)

        for child in node.named_children:
            functions.extend(find_function_nodes(child))

        return functions

    function_nodes = find_function_nodes(syntax_tree.root_node)

    # 4. Extract source for each function
    for node in function_nodes:
        function_name = node.child_by_field_name("name").text.decode("utf-8")

        extracted_source = extract_symbol_source(
            node=node,
            source_code=source_code
        )

        assert extracted_source
        assert extracted_source.startswith(b"def ")

    # 5. Verify expected functions
    extracted_names = [
        node.child_by_field_name("name").text.decode("utf-8")
        for node in function_nodes
    ]

    assert extracted_names == ["login", "logout", "register"]
