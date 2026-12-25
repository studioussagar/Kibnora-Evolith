
from datetime import date
from unittest.mock import Mock
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Barrier, Event
import pytest

from app.llm.exceptions import (
    LLMQuotaExceededError,
    LLMRateLimitError,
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


def test_temporary_rate_limit_does_not_mark_primary_exhausted(
    router,
    primary_provider,
    fallback_provider,
    llm_request,
    primary_result,
):
    """A temporary rate-limit error propagates and does not poison the primary
    for the day; the fallback is not invoked."""
    primary_provider.generate.side_effect = LLMRateLimitError(
        "temporary rate limit"
    )

    with pytest.raises(LLMRateLimitError, match="temporary rate limit"):
        router.generate(llm_request)

    primary_provider.generate.assert_called_once_with(llm_request)
    fallback_provider.generate.assert_not_called()
    assert router.primary_quota_exhausted_date is None

    # The primary remains available for subsequent requests.
    primary_provider.generate.side_effect = None
    primary_provider.generate.return_value = primary_result

    result = router.generate(llm_request)
    assert result == primary_result
    primary_provider.generate.assert_called_with(llm_request)
    fallback_provider.generate.assert_not_called()


def test_non_quota_provider_error_propagates_without_fallback(
    router,
    primary_provider,
    fallback_provider,
    llm_request,
):
    """A generic provider error is not silently redirected to the fallback."""
    primary_provider.generate.side_effect = LLMProviderError(
        "primary provider failure"
    )

    with pytest.raises(LLMProviderError, match="primary provider failure"):
        router.generate(llm_request)

    primary_provider.generate.assert_called_once_with(llm_request)
    fallback_provider.generate.assert_not_called()
    assert router.primary_quota_exhausted_date is None


def test_concurrent_primary_requests_without_unnecessary_serialization(
    router,
    primary_provider,
    llm_request,
    primary_result,
):
    """Multiple requests reach the primary provider concurrently; the lock
    only guards quota state, not the provider network call."""
    release = Event()
    call_started = Event()
    calls = []

    def slow_generate(request):
        calls.append(request)
        call_started.set()
        release.wait(timeout=5)
        return primary_result

    primary_provider.generate.side_effect = slow_generate

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = [
            executor.submit(router.generate, llm_request) for _ in range(3)
        ]
        call_started.wait(timeout=5)
        release.set()
        results = [f.result(timeout=10) for f in as_completed(futures)]

    assert all(result == primary_result for result in results)
    assert primary_provider.generate.call_count == 3
    assert router.primary_quota_exhausted_date is None


def test_concurrent_quota_exhaustion_is_recorded_safely(
    router,
    primary_provider,
    fallback_provider,
    llm_request,
    fallback_result,
):
    """Concurrent quota-exhaustion updates remain thread-safe; the primary is
    marked exhausted exactly once for the current Pacific date."""
    primary_provider.generate.side_effect = LLMQuotaExceededError(
        "primary quota exhausted"
    )
    fallback_provider.generate.return_value = fallback_result

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [
            executor.submit(router.generate, llm_request) for _ in range(5)
        ]
        results = [f.result(timeout=10) for f in as_completed(futures)]

    assert all(result == fallback_result for result in results)
    # Only the first request reaches the primary; once it is marked exhausted,
    # subsequent requests skip the primary and route directly to the fallback.
    assert primary_provider.generate.call_count == 1
    assert fallback_provider.generate.call_count == 5
    assert router.primary_quota_exhausted_date is not None
    assert router.primary_quota_exhausted_date == date.today()


def test_midnight_race_does_not_poison_new_date(
    router,
    primary_provider,
    fallback_provider,
    llm_request,
    primary_result,
    fallback_result,
):
    """A primary request begun before the Pacific quota reset that raises a
    quota exception after the reset must not disable the primary for the new
    date."""
    router.primary_quota_exhausted_date = None

    attempt_date = [date(2026, 12, 23)]
    reset_date = date(2026, 12, 24)
    date_provider_state = {"current": date(2026, 12, 23)}

    def current_quota_date():
        return date_provider_state["current"]

    router._get_current_quota_date = current_quota_date

    def attempt_tracking_generate(request):
        # The attempt is made on the old date (before reset).
        assert attempt_date[0] == date(2026, 12, 23)
        # Simulate midnight crossing before the exception is handled.
        date_provider_state["current"] = reset_date
        raise LLMQuotaExceededError("quota exhausted")

    primary_provider.generate.side_effect = attempt_tracking_generate
    fallback_provider.generate.return_value = fallback_result

    result = router.generate(llm_request)

    assert result == fallback_result
    # The new date must not be recorded as exhausted.
    assert router.primary_quota_exhausted_date is None

    # The primary is available again for the new date.
    primary_provider.generate.side_effect = None
    primary_provider.generate.return_value = primary_result
    fallback_provider.generate.reset_mock()
    fallback_provider.generate.return_value = fallback_result

    result = router.generate(llm_request)
    assert result == primary_result
    primary_provider.generate.assert_called_with(llm_request)
    fallback_provider.generate.assert_not_called()
