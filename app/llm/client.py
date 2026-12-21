from app.llm.models import LLMRequest,LLMResult
from app.llm.providers.base import Interface

class LLMClient():
    def __init__(self, provider:Interface):
        self.provider = provider

    def generate(self, request:LLMRequest) -> LLMResult:
        response = self.provider.generate(request= request)

        return response