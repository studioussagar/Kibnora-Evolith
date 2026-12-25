
from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx2
import pytest

from google.genai import errors
from pydantic import BaseModel

from app.llm.models import LLMConfig, LLMRequest, LLMResult, LLMTask
from app.llm.exceptions import (
    LLMProviderError,
    LLMQuotaExceededError,
    LLMRateLimitError,
    LLMResponseError,
    LLMTimeoutError,
)
from app.llm.providers.gemini import GeminiProvider


class SampleResponse(BaseModel):
    category: str
    confidence: float


class MockGeminiAPIError(errors.APIError):
    def __init__(self, code: int, message: str):
        Exception.__init__(self, message)
        self.code = code
        self.message = message


@pytest.fixture
def config():
    return LLMConfig(
        provider="gemini",
        model="gemini-3.1-flash-lite-preview",
        api_key="fake-api-key",
        timeout=60,
        temperature=0.2,
    )


@pytest.fixture
def provider(config):
    provider = GeminiProvider(config)

    provider.client = MagicMock()

    provider.model_configurator = MagicMock(
        return_value=SimpleNamespace(
            system_instruction=None,
            temperature=None,
            response_mime_type=None,
            response_schema=None,
        )
    )

    return provider


@pytest.fixture
def llm_request():
    return LLMRequest(
        system_prompt="You are a code classifier.",
        prompt="Classify this code change.",
        task=LLMTask.CLASSIFICATION,
    )


def mock_response(text="Classification completed"):
    return SimpleNamespace(
        text=text,
        usage_metadata=SimpleNamespace(
            prompt_token_count=10,
            candidates_token_count=20,
            total_token_count=30,
        ),
    )


def test_generate_returns_llm_result(provider, llm_request):
    provider.client.models.generate_content.return_value = mock_response()

    result = provider.generate(llm_request)

    assert isinstance(result, LLMResult)
    assert result.content == "Classification completed"
    assert result.task == LLMTask.CLASSIFICATION
    assert result.model == provider.config.model


def test_generate_tracks_usage(provider, llm_request):
    provider.client.models.generate_content.return_value = mock_response()

    result = provider.generate(llm_request)

    assert result.usage["prompt_tokens"] == 10
    assert result.usage["completion_tokens"] == 20
    assert result.usage["total_tokens"] == 30


def test_generate_raises_response_error_for_empty_text(
    provider,
    llm_request,
):
    provider.client.models.generate_content.return_value = mock_response("")

    with pytest.raises(LLMResponseError):
        provider.generate(llm_request)


def test_generate_raises_response_error_when_text_is_unavailable(
    provider,
    llm_request,
):
    class ResponseWithoutText:
        @property
        def text(self):
            raise ValueError("No text candidate available")

        usage_metadata = None

    provider.client.models.generate_content.return_value = ResponseWithoutText()

    with pytest.raises(LLMResponseError):
        provider.generate(llm_request)


def test_generate_raises_timeout_error(provider, llm_request):
    provider.client.models.generate_content.side_effect = (
        httpx2.TimeoutException("Request timed out")
    )

    with pytest.raises(LLMTimeoutError):
        provider.generate(llm_request)


def test_generate_raises_provider_error(provider, llm_request):
    provider.client.models.generate_content.side_effect = RuntimeError(
        "Unexpected provider failure"
    )

    with pytest.raises(LLMProviderError):
        provider.generate(llm_request)


def test_generate_raises_quota_exceeded_error_for_daily_quota(
    provider,
    llm_request,
):
    provider.client.models.generate_content.side_effect = MockGeminiAPIError(
        code=429,
        message="Quota exceeded: requests per day limit reached.",
    )

    with pytest.raises(LLMQuotaExceededError):
        provider.generate(llm_request)


def test_generate_raises_rate_limit_error_for_temporary_rate_limit(
    provider,
    llm_request,
):
    provider.client.models.generate_content.side_effect = MockGeminiAPIError(
        code=429,
        message="Rate limit exceeded. Please retry shortly.",
    )

    with pytest.raises(LLMRateLimitError):
        provider.generate(llm_request)


def test_generate_validates_structured_response(provider):
    llm_request = LLMRequest(
        system_prompt="Return structured classification.",
        prompt="Classify the code.",
        task=LLMTask.CLASSIFICATION,
        response_schema=SampleResponse,
    )

    provider.client.models.generate_content.return_value = mock_response(
        '{"category": "API", "confidence": 0.95}'
    )

    result = provider.generate(llm_request)

    assert isinstance(result, LLMResult)
    assert result.content == '{"category": "API", "confidence": 0.95}'


def test_generate_raises_response_error_for_invalid_schema(provider):
    llm_request = LLMRequest(
        system_prompt="Return structured classification.",
        prompt="Classify the code.",
        task=LLMTask.CLASSIFICATION,
        response_schema=SampleResponse,
    )

    provider.client.models.generate_content.return_value = mock_response(
        '{"category": "API"}'
    )

    with pytest.raises(LLMResponseError):
        provider.generate(llm_request)
