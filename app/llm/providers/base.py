from app.llm.models import LLMResult, LLMRequest
from abc import ABC, abstractmethod

class Interface(ABC):
    @abstractmethod
    def generate(self, request: LLMRequest)-> LLMResult:
        pass