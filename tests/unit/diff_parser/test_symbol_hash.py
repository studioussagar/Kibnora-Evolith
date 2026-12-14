from app.detection.diff_parser import generate_symbol_source_hash

def test_hash_generation_returns_sha256_hex():
    result = generate_symbol_source_hash(b"def login():\n    return True")
    assert isinstance(result, str)
    assert len(result) == 64

def test_same_source_same_hash():
    source = b"def login():\n    return True"
    assert generate_symbol_source_hash(source) == generate_symbol_source_hash(source)

def test_different_source_different_hash():
    one = b"def login():\n    return True"
    two = b"def login():\n    return False"
    assert generate_symbol_source_hash(one) != generate_symbol_source_hash(two)

def test_indentation_normalization():
    one = b"def login():\n    return True"
    two = b"    def login():\n        return True"
    assert generate_symbol_source_hash(one) == generate_symbol_source_hash(two)
