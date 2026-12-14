
from types import SimpleNamespace

import app.detection.diff_parser as diff_parser


EMPTY_STRUCTURE = {
    "functions": [],
    "classes": [],
    "methods": [],
    "nested_functions": [],
    "imports": []
}


def test_parse_file_version_success(monkeypatch):
    """A supported file should produce its extracted structure."""

    expected_structure = {
        **EMPTY_STRUCTURE,
        "functions": [("calculate", "abc123")]
    }

    fake_tree = SimpleNamespace(
        root_node=SimpleNamespace(has_error=False)
    )

    monkeypatch.setattr(
        diff_parser,
        "language_detector",
        lambda **kwargs: "Python"
    )

    monkeypatch.setattr(
        diff_parser,
        "generate_syntax_tree",
        lambda **kwargs: fake_tree
    )

    monkeypatch.setattr(
        diff_parser,
        "extract_structure",
        lambda **kwargs: expected_structure
    )

    structure, language, errors = diff_parser.parse_file_version(
        source_code=b"def calculate(): pass",
        file_path="calculate.py"
    )

    assert structure == expected_structure
    assert language == "Python"
    assert errors == []


def test_parse_file_version_unsupported_language(monkeypatch):
    """An unidentified language should return an error."""

    monkeypatch.setattr(
        diff_parser,
        "language_detector",
        lambda **kwargs: None
    )

    structure, language, errors = diff_parser.parse_file_version(
        source_code=b"some unknown content",
        file_path="unknown.xyz"
    )

    assert structure == EMPTY_STRUCTURE
    assert language is None
    assert len(errors) == 1
    assert "Could not identify language" in errors[0]


def test_parse_file_version_missing_grammar(monkeypatch):
    """An unavailable Tree-sitter grammar should be reported."""

    monkeypatch.setattr(
        diff_parser,
        "language_detector",
        lambda **kwargs: "Python"
    )

    monkeypatch.setattr(
        diff_parser,
        "generate_syntax_tree",
        lambda **kwargs: None
    )

    structure, language, errors = diff_parser.parse_file_version(
        source_code=b"def calculate(): pass",
        file_path="calculate.py"
    )

    assert structure == EMPTY_STRUCTURE
    assert language == "Python"
    assert len(errors) == 1
    assert "Parser unavailable" in errors[0]


def test_parse_file_version_syntax_error(monkeypatch):
    """A syntax-error tree should still provide available structure."""

    expected_structure = {
        **EMPTY_STRUCTURE,
        "functions": [("calculate", "abc123")]
    }

    fake_tree = SimpleNamespace(
        root_node=SimpleNamespace(has_error=True)
    )

    monkeypatch.setattr(
        diff_parser,
        "language_detector",
        lambda **kwargs: "Python"
    )

    monkeypatch.setattr(
        diff_parser,
        "generate_syntax_tree",
        lambda **kwargs: fake_tree
    )

    monkeypatch.setattr(
        diff_parser,
        "extract_structure",
        lambda **kwargs: expected_structure
    )

    structure, language, errors = diff_parser.parse_file_version(
        source_code=b"def calculate(:",
        file_path="calculate.py"
    )

    assert structure == expected_structure
    assert language == "Python"
    assert len(errors) == 1
    assert "Syntax errors detected" in errors[0]
