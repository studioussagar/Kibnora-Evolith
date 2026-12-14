from app.detection.diff_parser import language_detector

def test_detect_python():
    source = b"def login():\n    return True"
    assert language_detector("login.py", source) == "Python"

def test_none_blob():
    assert language_detector("login.py", None) is None

def test_binary_file():
    assert language_detector("image.png", b"\x00\x01\x02\x03") is None

def test_unknown_extension_returns_none_or_lexer_name():
    # Pygments may still identify content even with an unfamiliar extension.
    result = language_detector("unknown.extension", b"plain text")
    assert result is None or isinstance(result, str)
