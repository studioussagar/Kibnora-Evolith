
from app.llm.config import load_llm_config


def test_load_llm_config():
    primary_config, fallback_config = load_llm_config()

    assert primary_config.provider == "gemini"
    assert primary_config.model == "gemini-3.5-flash-lite"
    assert primary_config.api_key
    assert primary_config.timeout > 0
    assert 0.0 <= primary_config.temperature <= 1.0

    assert fallback_config.provider == "gemini"
    assert fallback_config.model == "gemini-3.1-flash-lite"
    assert fallback_config.api_key
    assert fallback_config.timeout > 0
    assert 0.0 <= fallback_config.temperature <= 1.0
