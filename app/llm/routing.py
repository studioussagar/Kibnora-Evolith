from datetime import datetime
from zoneinfo import ZoneInfo
from threading import Lock

from app.llm.providers.base import Interface
from app.llm.models import LLMRequest, LLMResult
from app.llm.exceptions import LLMQuotaExceededError


class GeminiModelRouter(Interface):
    def __init__(self, primary_provider: Interface,fallback_provider: Interface):
        self.primary_provider = primary_provider
        self.fallback_provider = fallback_provider
        self._lock = Lock()

        self.reset_timezone = ZoneInfo("America/Los_Angeles")
        self.primary_quota_exhausted_date = None

    def _get_current_quota_date(self):
        return datetime.now(self.reset_timezone).date()

    def _reset_primary_quota_if_new_day(self):
        current_date = self._get_current_quota_date()

        if (self.primary_quota_exhausted_date is not None and current_date != self.primary_quota_exhausted_date):
            self.primary_quota_exhausted_date = None

    def generate(self, request: LLMRequest) -> LLMResult:
        with self._lock:
            self._reset_primary_quota_if_new_day()

            if self.primary_quota_exhausted_date is not None:
                use_fallback = True
                primary_attempt_date = None
            else:
                use_fallback = False
                primary_attempt_date = self._get_current_quota_date()

        if use_fallback:
            return self.fallback_provider.generate(request)

        try:
            return self.primary_provider.generate(request)

        except LLMQuotaExceededError:
            with self._lock:
                current_date = self._get_current_quota_date()

                if current_date == primary_attempt_date:
                    self.primary_quota_exhausted_date = current_date

            return self.fallback_provider.generate(request)
