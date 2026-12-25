import os
from pathlib import Path

from dotenv import load_dotenv

from app.llm.models import LLMConfig
from app.llm.exceptions import LLMConfigurationError


PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")


def load_llm_config() -> tuple[LLMConfig, LLMConfig]:
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise LLMConfigurationError(
            "GEMINI_API_KEY is missing from the environment"
        )

    provider = os.getenv("LLM_PROVIDER", "gemini")

    primary_model = os.getenv("GEMINI_PRIMARY_MODEL")
    fallback_model = os.getenv("GEMINI_FALLBACK_MODEL")

    if not primary_model:
        raise LLMConfigurationError("GEMINI_PRIMARY_MODEL is missing from the environment")

    if not fallback_model:
        raise LLMConfigurationError("GEMINI_FALLBACK_MODEL is missing from the environment")

    timeout = int(os.getenv("LLM_TIMEOUT", "60"))
    temperature = float(os.getenv("LLM_TEMPERATURE", "0.2"))

    primary_config = LLMConfig(
        provider=provider,
        model=primary_model,
        api_key=api_key,
        timeout=timeout,
        temperature=temperature,
    )

    fallback_config = LLMConfig(
        provider=provider,
        model=fallback_model,
        api_key=api_key,
        timeout=timeout,
        temperature=temperature,
    )

    return primary_config, fallback_config
