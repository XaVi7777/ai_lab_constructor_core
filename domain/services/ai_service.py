"""
AI Service - Domain service for AI operations.
"""
from typing import Protocol

from domain.value_objects.ai_request import AIRequest, AIResponse


class AIService(Protocol):
    """
    Protocol defining the interface for AI services.
    This is a domain service interface that infrastructure adapters must implement.
    """

    async def generate(self, request: AIRequest) -> AIResponse:
        """
        Generate a response using the AI model.

        Args:
            request: AI request with prompt and parameters

        Returns:
            AI response with generated content

        Raises:
            Exception: If generation fails
        """
        ...

    async def generate_stream(self, request: AIRequest):
        """
        Generate a streaming response using the AI model.

        Args:
            request: AI request with prompt and parameters

        Yields:
            Chunks of generated content

        Raises:
            Exception: If generation fails
        """
        ...

    async def validate_request(self, request: AIRequest) -> bool:
        """
        Validate an AI request.

        Args:
            request: AI request to validate

        Returns:
            True if request is valid

        Raises:
            ValueError: If request is invalid
        """
        ...
