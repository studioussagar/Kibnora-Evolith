from app.llm.models import LLMRequest,LLMTask,LLMResult

class LLMClient():
    def generate(self, obj:LLMRequest) -> LLMResult:

        response = LLMResult()
        return response