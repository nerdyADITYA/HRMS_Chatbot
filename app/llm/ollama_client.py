from typing import AsyncGenerator, Optional
import httpx
from langchain_ollama import ChatOllama
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, AIMessage

from app.config.settings import settings
from app.utils.logging_config import logger


class LocalLLMClient:
    def __init__(self, model_name: str = settings.MODEL, base_url: str = settings.OLLAMA_BASE_URL):
        self.model_name = model_name
        self.base_url = base_url
        self.llm = ChatOllama(
            model=self.model_name,
            base_url=self.base_url,
            temperature=0.2,
            request_timeout=settings.LLM_TIMEOUT
        )

    async def check_health(self) -> bool:
        """Check if local Ollama server is reachable and model is loaded."""
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                res = await client.get(f"{self.base_url}/api/tags")
                if res.status_code == 200:
                    models = [m.get("name") for m in res.json().get("models", [])]
                    return any(self.model_name in m for m in models)
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
        return False

    async def generate_response(self, messages: list[BaseMessage]) -> str:
        """Generate a complete text response synchronously."""
        try:
            res = await self.llm.ainvoke(messages)
            return res.content
        except Exception as e:
            logger.error(f"Error calling Ollama LLM: {e}")
            raise RuntimeError(f"Ollama connection error: {str(e)}")

    async def stream_response(self, messages: list[BaseMessage]) -> AsyncGenerator[str, None]:
        """Stream response tokens asynchronously as they are generated."""
        try:
            async for chunk in self.llm.astream(messages):
                if chunk.content:
                    yield chunk.content
        except Exception as e:
            logger.error(f"Error streaming from Ollama LLM: {e}")
            yield f"\n[Error: Connection to local LLM failed - {str(e)}]"
