import os
from enum import Enum
from typing import Dict, Any, Optional
import logging
from openai import OpenAI
import anthropic
from google.generativeai import GenerativeModel
import requests

class LLMProvider(Enum):
    ANTHROPIC = "Anthropic"
    DEEPSEEK = "DeepSeek"
    GEMINI = "Gemini"
    GROQ = "Groq"
    OPENAI = "OpenAI"

class LLMInterface:
    def __init__(self):
        self.logger = logging.getLogger("llm_interface")
        self.providers = {}
        self.initialize_providers()

    def initialize_providers(self):
        """Initialize available LLM providers"""
        # OpenAI
        if os.environ.get("OPENAI_API_KEY"):
            self.providers[LLMProvider.OPENAI] = OpenAI(
                api_key=os.environ.get("OPENAI_API_KEY")
            )

    async def generate(
        self,
        prompt: str,
        provider: LLMProvider = LLMProvider.OPENAI,
        context: Optional[Dict[str, Any]] = None,
        max_tokens: int = 500
    ) -> str:
        """Generate response using specified provider"""
        try:
            if provider not in self.providers:
                raise ValueError(f"Provider {provider} not initialized")

            if provider == LLMProvider.OPENAI:
                # Enhance prompt with context if provided
                enhanced_prompt = prompt
                if context:
                    agent_role = context.get('agent_role', '')
                    enhanced_prompt = f"""You are {agent_role}. 
                    Your expertise is in {context.get('agent_id', '').replace('_', ' ')}.

                    User message: {prompt}

                    Respond in a helpful, engaging way focusing on your specific expertise.
                    Be concise but thorough in your guidance."""

                # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
                # do not change this unless explicitly requested by the user
                response = self.providers[LLMProvider.OPENAI].chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": enhanced_prompt}],
                    max_tokens=max_tokens,
                    temperature=0.7
                )
                return response.choices[0].message.content
            else:
                raise ValueError(f"Provider {provider} not implemented")

        except Exception as e:
            self.logger.error(f"Error generating response with {provider}: {str(e)}")
            raise

    def get_available_providers(self) -> Dict[LLMProvider, bool]:
        """Get dictionary of available providers"""
        return {provider: provider in self.providers for provider in LLMProvider}