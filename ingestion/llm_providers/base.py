from abc import ABC, abstractmethod

class LLMProvider(ABC):
    @abstractmethod
    def generate_answer(self, prompt: dict) -> str:
        """Takes a structured prompt (from prompts.build_prompt), returns final answer text."""
        pass