from app.detection.diff_parser import generate_syntax_tree, extract_node_name

def test_extract_function_name():
    source = b"def login():\n    return True\n"
    tree = generate_syntax_tree(source, "Python")
    node = tree.root_node.named_children[0]
    assert extract_node_name(node) == "login"

def test_extract_class_name():
    source = b"class User:\n    pass\n"
    tree = generate_syntax_tree(source, "Python")
    node = tree.root_node.named_children[0]
    assert extract_node_name(node) == "User"
