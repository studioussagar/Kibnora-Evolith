
from datetime import date
from unittest.mock import Mock
import pytest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from app.llm.exceptions import (
    LLMQuotaExceededError,
    LLMProviderError,
)
from app.llm.models import LLMRequest, LLMResult, LLMTask
from app.llm.routing import GeminiModelRouter


@pytest.fixture
def llm_request():
    return LLMRequest(
        system_prompt="You are a code analysis assistant.",
        prompt="Analyze this code change.",
        task=LLMTask.CLASSIFICATION,
    )


@pytest.fixture
def primary_result():
    return LLMResult(
        content="Primary model response",
        task=LLMTask.CLASSIFICATION,
        model="gemini-3.5-flash-lite",
        usage={},
    )


@pytest.fixture
def fallback_result():
    return LLMResult(
        content="Fallback model response",
        task=LLMTask.CLASSIFICATION,
        model="gemini-3.1-flash-lite",
        usage={},
    )


@pytest.fixture
def primary_provider(primary_result):
    provider = Mock()
    provider.generate.return_value = primary_result
    return provider


@pytest.fixture
def fallback_provider(fallback_result):
    provider = Mock()
    provider.generate.return_value = fallback_result
    return provider


@pytest.fixture
def router(primary_provider, fallback_provider):
    return GeminiModelRouter(
        primary_provider=primary_provider,
        fallback_provider=fallback_provider,
    )


def test_primary_model_success(
    router,
    primary_provider,
    fallback_provider,
    llm_request,
    primary_result,
):
    result = router.generate(llm_request)

    assert result == primary_result
    primary_provider.generate.assert_called_once_with(llm_request)
    fallback_provider.generate.assert_not_called()


def test_primary_quota_exhaustion_uses_fallback(
    router,
    primary_provider,
    fallback_provider,
    llm_request,
    fallback_result,
):
    primary_provider.generate.side_effect = LLMQuotaExceededError(
        "Primary model quota exhausted"
    )

    result = router.generate(llm_request)

    assert result == fallback_result
    primary_provider.generate.assert_called_once_with(llm_request)
    fallback_provider.generate.assert_called_once_with(llm_request)
    assert router.primary_quota_exhausted_date is not None


def test_exhausted_primary_is_skipped(
    router,
    primary_provider,
    fallback_provider,
    llm_request,
    fallback_result,
):
    router.primary_quota_exhausted_date = date(2026, 12, 24)
    router._get_current_quota_date = Mock(
        return_value=date(2026, 12, 24)
    )

    result = router.generate(llm_request)

    assert result == fallback_result
    primary_provider.generate.assert_not_called()
    fallback_provider.generate.assert_called_once_with(llm_request)


def test_primary_quota_resets_on_new_pacific_date(
    router,
    primary_provider,
    fallback_provider,
    llm_request,
    primary_result,
):
    router.primary_quota_exhausted_date = date(2026, 12, 23)
    router._get_current_quota_date = Mock(
        return_value=date(2026, 12, 24)
    )

    result = router.generate(llm_request)

    assert result == primary_result
    assert router.primary_quota_exhausted_date is None
    primary_provider.generate.assert_called_once_with(llm_request)
    fallback_provider.generate.assert_not_called()


def test_fallback_failure_is_propagated(
    router,
    primary_provider,
    fallback_provider,
    llm_request,
):
    primary_provider.generate.side_effect = LLMQuotaExceededError(
        "Primary model quota exhausted"
    )

    fallback_provider.generate.side_effect = LLMProviderError(
        "Fallback model failed"
    )

    with pytest.raises(LLMProviderError, match="Fallback model failed"):
        router.generate(llm_request)

    primary_provider.generate.assert_called_once_with(llm_request)
    fallback_provider.generate.assert_called_once_with(llm_request)


def test_non_quota_primary_error_does_not_trigger_fallback(
    router,
    primary_provider,
    fallback_provider,
    llm_request,
):
    primary_provider.generate.side_effect = LLMProviderError(
        "Primary model encountered an error"
    )

    with pytest.raises(
        LLMProviderError,
        match="Primary model encountered an error",
    ):
        router.generate(llm_request)

    primary_provider.generate.assert_called_once_with(llm_request)
    fallback_provider.generate.assert_not_called()



def test_primary_requests_can_run_concurrently(
    router,
    primary_provider,
    llm_request,
    primary_result,
):
    barrier = Barrier(2)

    def concurrent_generate(request):
        barrier.wait(timeout=3)
        return primary_result

    primary_provider.generate.side_effect = concurrent_generate

    with ThreadPoolExecutor(max_workers=2) as executor:
        first_request = executor.submit(
            router.generate,
            llm_request,
        )
        second_request = executor.submit(
            router.generate,
            llm_request,
        )

        first_result = first_request.result(timeout=5)
        second_result = second_request.result(timeout=5)

    assert first_result == primary_result
    assert second_result == primary_result
    assert primary_provider.generate.call_count == 2
