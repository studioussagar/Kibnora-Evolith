from google import genai
from google.genai import types,errors
from pydantic import ValidationError
import os
import httpx2
from dotenv import load_dotenv
from app.llm.providers.base import Interface
from app.llm.models import LLMConfig, LLMResult, LLMRequest
from app.llm.exceptions import LLMConfigurationError, LLMProviderError, LLMResponseError, LLMTimeoutError, LLMQuotaExceededError, LLMRateLimitError


class GeminiProvider(Interface):
    def __init__(self, config: LLMConfig):
        self.config = config
        self.api_key = config.api_key or os.getenv("GEMINI_API_KEY")

        if not self.api_key:
            raise LLMConfigurationError("API Key is Missing")

        try:
            self.client = genai.Client(
                api_key= self.api_key,
                http_options= types.HttpOptions(
                    timeout= config.timeout*1000
                )
            )
        except Exception as e:
            raise LLMConfigurationError("Failed to Initialize Gemini Client") from e


    def model_configurator(self, config: LLMConfig) -> types.GenerateContentConfig:
        try:
            generation_config = types.GenerateContentConfig(
                temperature= config.temperature
            )
            return generation_config
        except Exception as e:
            raise LLMConfigurationError("Failed to configure Gemini Model") from e

    def generate(self, request: LLMRequest) -> LLMResult:
        try:
            config = self.model_configurator(self.config)
            config.system_instruction = request.system_prompt
            config.temperature = self.config.temperature

            if request.response_schema is not None:
                config.response_mime_type = "application/json"
                config.response_schema = request.response_schema
            else:
                config.response_mime_type = "text/plain"

            response = self.client.models.generate_content(
                model=self.config.model,
                contents=request.prompt,
                config=config,
            )

            try:
                response_text = response.text
            except ValueError as e:
                raise LLMResponseError(f"Gemini response had no valid text: {e}") from e

            if not response_text:
                raise LLMResponseError("Gemini returned an empty response")

            if request.response_schema is not None:
                try:
                    request.response_schema.model_validate_json(response_text)
                except ValidationError as e:
                    raise LLMResponseError(
                        f"Gemini response failed schema validation: {e}"
                    ) from e

            usage = {}
            if response.usage_metadata:
                usage = {
                    "prompt_tokens": response.usage_metadata.prompt_token_count or 0,
                    "completion_tokens": response.usage_metadata.candidates_token_count or 0,
                    "total_tokens": response.usage_metadata.total_token_count or 0,
                }

            return LLMResult(
                content=response_text,
                task=request.task,
                model=self.config.model,
                usage=usage,
            )

        except LLMResponseError:
            raise
        except (TimeoutError, httpx2.TimeoutException) as e:
            raise LLMTimeoutError("Gemini request timed out") from e
        except errors.APIError as e:
            if e.code in (408, 504):
                raise LLMTimeoutError(f"Gemini API timed out ({e.code})") from e
            if e.code == 429:
                error_message = str(e.message).lower()
                daily_q_indicator = ("quota exceeded", "per day","daily limit","requests per day","free_tier_requests","per_day",)
                if any(indicator in error_message for indicator in daily_q_indicator):
                    raise LLMQuotaExceededError(f"Gemini Model Quota Exhausted ({e.code}):({e.message})") from e
                raise LLMRateLimitError(f"Gemini Model Rate Limit ({e.code}):({e.message})") from e
            raise LLMProviderError(f"Gemini API error ({e.code}): {e.message}") from e
        except Exception as e:
            raise LLMProviderError(f"Gemini generation failed: {e}") from e

    