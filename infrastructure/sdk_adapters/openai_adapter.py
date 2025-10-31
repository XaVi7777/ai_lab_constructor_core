"""
OpenAI SDK Adapter implementation.
Adapter for OpenAI API following the hexagonal architecture pattern.
"""
from typing import AsyncIterator, List

from loguru import logger
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from domain.value_objects.ai_request import AIRequest, AIResponse


class OpenAIAdapter:
    """
    Adapter for OpenAI API.
    Implements the SDK adapter interface for OpenAI integration.
    """

    def __init__(
        self,
        name: str = "openai",
        version: str = "1.0.0",
        capabilities: List[str] = None,
        api_key: str = "",
    ) -> None:
        """
        Initialize OpenAI adapter.

        Args:
            name: Adapter name
            version: Adapter version
            capabilities: List of capabilities
            api_key: OpenAI API key
        """
        self.name = name
        self.version = version
        self.capabilities = capabilities or ["text_generation", "chat", "embeddings"]
        self.api_key = api_key
        self._client: AsyncOpenAI | None = None

    async def initialize(self) -> None:
        """Initialize the OpenAI client."""
        try:
            self._client = AsyncOpenAI(api_key=self.api_key)
            logger.info(f"OpenAI adapter '{self.name}' initialized")
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI adapter: {e}")
            raise

    async def shutdown(self) -> None:
        """Shutdown the OpenAI client."""
        if self._client:
            await self._client.close()
            self._client = None
            logger.info(f"OpenAI adapter '{self.name}' shutdown")

    async def health_check(self) -> bool:
        """
        Check if OpenAI API is accessible.

        Returns:
            True if healthy
        """
        if not self._client:
            return False

        try:
            # Simple check: list models
            await self._client.models.list()
            return True
        except Exception as e:
            logger.error(f"OpenAI health check failed: {e}")
            return False

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    async def generate(self, request: AIRequest) -> AIResponse:
        """
        Generate response using OpenAI API.

        Args:
            request: AI request

        Returns:
            AI response

        Raises:
            RuntimeError: If client not initialized
            Exception: If API call fails
        """
        if not self._client:
            raise RuntimeError("OpenAI client not initialized")

        try:
            # Convert request to OpenAI format
            params = request.to_openai_format()

            # Use default model if not specified
            if "model" not in params:
                params["model"] = "gpt-3.5-turbo"

            logger.debug(f"Calling OpenAI API with model: {params['model']}")

            # Call OpenAI API
            response = await self._client.chat.completions.create(**params)

            # Extract response data
            choice = response.choices[0]
            usage = response.usage

            ai_response = AIResponse(
                content=choice.message.content or "",
                model=response.model,
                finish_reason=choice.finish_reason,
                prompt_tokens=usage.prompt_tokens if usage else None,
                completion_tokens=usage.completion_tokens if usage else None,
                tokens_used=usage.total_tokens if usage else None,
            )

            logger.debug(
                f"OpenAI API response: {ai_response.total_tokens} tokens"
            )

            return ai_response

        except Exception as e:
            logger.error(f"OpenAI API error: {e}", exc_info=True)
            raise

    async def generate_stream(self, request: AIRequest) -> AsyncIterator[str]:
        """
        Generate streaming response using OpenAI API.

        Args:
            request: AI request

        Yields:
            Content chunks

        Raises:
            RuntimeError: If client not initialized
            Exception: If API call fails
        """
        if not self._client:
            raise RuntimeError("OpenAI client not initialized")

        try:
            # Convert request to OpenAI format
            params = request.to_openai_format()
            params["stream"] = True

            # Use default model if not specified
            if "model" not in params:
                params["model"] = "gpt-3.5-turbo"

            logger.debug(f"Streaming from OpenAI API with model: {params['model']}")

            # Stream from OpenAI API
            stream = await self._client.chat.completions.create(**params)

            async for chunk in stream:
                if chunk.choices:
                    delta = chunk.choices[0].delta
                    if delta.content:
                        yield delta.content

        except Exception as e:
            logger.error(f"OpenAI streaming error: {e}", exc_info=True)
            raise

    async def validate_request(self, request: AIRequest) -> bool:
        """
        Validate AI request for OpenAI.

        Args:
            request: Request to validate

        Returns:
            True if valid

        Raises:
            ValueError: If request is invalid
        """
        if not request.prompt:
            raise ValueError("Prompt cannot be empty")

        if request.temperature < 0 or request.temperature > 2:
            raise ValueError("Temperature must be between 0 and 2")

        if request.max_tokens and request.max_tokens <= 0:
            raise ValueError("Max tokens must be positive")

        return True
