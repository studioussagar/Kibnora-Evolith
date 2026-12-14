import pytest

from app.detection.diff_parser import (
    tuple_to_dict,
    compare_symbols
)


# --------------------------------------------------
# Test data helpers
# --------------------------------------------------

def create_symbol_structure(
    functions=None,
    methods=None,
    nested_functions=None
):
    return {
        "functions": functions or [],
        "classes": [],
        "methods": methods or [],
        "nested_functions": nested_functions or [],
        "imports": []
    }


# --------------------------------------------------
# tuple_to_dict tests
# --------------------------------------------------

def test_tuple_to_dict():
    symbols = create_symbol_structure(
        functions=[
            ("login", "hash_A"),
            ("logout", "hash_B")
        ],
        methods=[
            ("User.authenticate", "hash_C")
        ],
        nested_functions=[
            ("User.login.validate", "hash_D")
        ]
    )

    result = tuple_to_dict(symbols)

    assert result == {
        "login": "hash_A",
        "logout": "hash_B",
        "User.authenticate": "hash_C",
        "User.login.validate": "hash_D"
    }


def test_tuple_to_dict_empty_structure():
    symbols = create_symbol_structure()

    result = tuple_to_dict(symbols)

    assert result == {}


def test_tuple_to_dict_only_methods():
    symbols = create_symbol_structure(
        methods=[
            ("User.login", "hash_A"),
            ("Admin.login", "hash_B")
        ]
    )

    result = tuple_to_dict(symbols)

    assert result == {
        "User.login": "hash_A",
        "Admin.login": "hash_B"
    }


# --------------------------------------------------
# compare_symbols tests
# --------------------------------------------------

def test_symbol_added():
    previous = create_symbol_structure(
        functions=[
            ("login", "hash_A")
        ]
    )

    current = create_symbol_structure(
        functions=[
            ("login", "hash_A"),
            ("register", "hash_B")
        ]
    )

    result = compare_symbols(previous, current)

    assert result["added"] == ["register"]
    assert result["removed"] == []
    assert result["modified"] == []
    assert result["unmodified"] == ["login"]


def test_symbol_removed():
    previous = create_symbol_structure(
        functions=[
            ("login", "hash_A"),
            ("logout", "hash_B")
        ]
    )

    current = create_symbol_structure(
        functions=[
            ("login", "hash_A")
        ]
    )

    result = compare_symbols(previous, current)

    assert result["added"] == []
    assert result["removed"] == ["logout"]
    assert result["modified"] == []
    assert result["unmodified"] == ["login"]


def test_symbol_modified():
    previous = create_symbol_structure(
        functions=[
            ("login", "hash_A")
        ]
    )

    current = create_symbol_structure(
        functions=[
            ("login", "hash_B")
        ]
    )

    result = compare_symbols(previous, current)

    assert result["added"] == []
    assert result["removed"] == []
    assert result["modified"] == ["login"]
    assert result["unmodified"] == []


def test_symbol_unmodified():
    previous = create_symbol_structure(
        functions=[
            ("login", "hash_A")
        ]
    )

    current = create_symbol_structure(
        functions=[
            ("login", "hash_A")
        ]
    )

    result = compare_symbols(previous, current)

    assert result["added"] == []
    assert result["removed"] == []
    assert result["modified"] == []
    assert result["unmodified"] == ["login"]


def test_empty_previous_symbols():
    previous = create_symbol_structure()

    current = create_symbol_structure(
        functions=[
            ("login", "hash_A"),
            ("register", "hash_B")
        ]
    )

    result = compare_symbols(previous, current)

    assert result["added"] == ["login", "register"]
    assert result["removed"] == []
    assert result["modified"] == []
    assert result["unmodified"] == []


def test_empty_current_symbols():
    previous = create_symbol_structure(
        functions=[
            ("login", "hash_A"),
            ("logout", "hash_B")
        ]
    )

    current = create_symbol_structure()

    result = compare_symbols(previous, current)

    assert result["added"] == []
    assert result["removed"] == ["login", "logout"]
    assert result["modified"] == []
    assert result["unmodified"] == []


def test_both_symbol_structures_empty():
    previous = create_symbol_structure()
    current = create_symbol_structure()

    result = compare_symbols(previous, current)

    assert result == {
        "added": [],
        "removed": [],
        "modified": [],
        "unmodified": []
    }


# --------------------------------------------------
# Cross-category comparison tests
# --------------------------------------------------

def test_compare_methods_and_nested_functions():
    previous = create_symbol_structure(
        methods=[
            ("User.login", "hash_A")
        ],
        nested_functions=[
            ("User.login.validate", "hash_B")
        ]
    )

    current = create_symbol_structure(
        methods=[
            ("User.login", "hash_C")
        ],
        nested_functions=[
            ("User.login.validate", "hash_B"),
            ("User.login.check_permissions", "hash_D")
        ]
    )

    result = compare_symbols(previous, current)

    assert result["modified"] == ["User.login"]
    assert result["added"] == ["User.login.check_permissions"]
    assert result["removed"] == []
    assert result["unmodified"] == [
        "User.login.validate"
    ]


def test_same_method_names_in_different_classes():
    previous = create_symbol_structure(
        methods=[
            ("User.login", "hash_A"),
            ("Admin.login", "hash_B")
        ]
    )

    current = create_symbol_structure(
        methods=[
            ("User.login", "hash_A"),
            ("Admin.login", "hash_C")
        ]
    )

    result = compare_symbols(previous, current)

    assert result["modified"] == ["Admin.login"]
    assert result["unmodified"] == ["User.login"]
    assert result["added"] == []
    assert result["removed"] == []
