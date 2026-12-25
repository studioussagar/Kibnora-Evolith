class LLMError(Exception):
    pass

class LLMConfigurationError(LLMError):
    pass

class LLMProviderError(LLMError):
    pass

class LLMTimeoutError(LLMError):
    pass

class LLMResponseError(LLMError):
    pass

class LLMQuotaExceededError(LLMProviderError):
    pass

class LLMRateLimitError(LLMProviderError):
    pass