"""
Value objects for AI requests and responses.
"""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AIRequest(BaseModel):
    """
    Value object representing a request to an AI model.
    """

    prompt: str = Field(..., description="User prompt or question")
    system_prompt: Optional[str] = Field(None, description="System prompt for context")
    conversation_history: List[Dict[str, str]] = Field(
        default_factory=list, description="Previous conversation messages"
    )
    model: Optional[str] = Field(None, description="Specific model to use")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="Generation temperature")
    max_tokens: Optional[int] = Field(None, gt=0, description="Maximum tokens to generate")
    top_p: float = Field(default=1.0, ge=0.0, le=1.0, description="Nucleus sampling parameter")
    frequency_penalty: float = Field(
        default=0.0, ge=-2.0, le=2.0, description="Frequency penalty"
    )
    presence_penalty: float = Field(default=0.0, ge=-2.0, le=2.0, description="Presence penalty")
    stop_sequences: List[str] = Field(default_factory=list, description="Stop sequences")
    stream: bool = Field(default=False, description="Enable streaming response")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    def to_openai_format(self) -> Dict[str, Any]:
        """
        Convert to OpenAI API format.

        Returns:
            Dictionary in OpenAI API format
        """
        messages = []

        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})

        messages.extend(self.conversation_history)
        messages.append({"role": "user", "content": self.prompt})

        params: Dict[str, Any] = {
            "messages": messages,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "frequency_penalty": self.frequency_penalty,
            "presence_penalty": self.presence_penalty,
            "stream": self.stream,
        }

        if self.model:
            params["model"] = self.model
        if self.max_tokens:
            params["max_tokens"] = self.max_tokens
        if self.stop_sequences:
            params["stop"] = self.stop_sequences

        return params

    def to_anthropic_format(self) -> Dict[str, Any]:
        """
        Convert to Anthropic API format.

        Returns:
            Dictionary in Anthropic API format
        """
        messages = []
        messages.extend(self.conversation_history)
        messages.append({"role": "user", "content": self.prompt})

        params: Dict[str, Any] = {
            "messages": messages,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "stream": self.stream,
        }

        if self.system_prompt:
            params["system"] = self.system_prompt
        if self.model:
            params["model"] = self.model
        if self.max_tokens:
            params["max_tokens"] = self.max_tokens
        if self.stop_sequences:
            params["stop_sequences"] = self.stop_sequences

        return params


class AIResponse(BaseModel):
    """
    Value object representing a response from an AI model.
    """

    content: str = Field(..., description="Generated content")
    model: str = Field(..., description="Model used for generation")
    finish_reason: Optional[str] = Field(None, description="Reason for completion")
    tokens_used: Optional[int] = Field(None, description="Total tokens used")
    prompt_tokens: Optional[int] = Field(None, description="Tokens in prompt")
    completion_tokens: Optional[int] = Field(None, description="Tokens in completion")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    @property
    def total_tokens(self) -> int:
        """
        Get total tokens used.

        Returns:
            Total tokens (or 0 if not available)
        """
        if self.tokens_used is not None:
            return self.tokens_used
        if self.prompt_tokens is not None and self.completion_tokens is not None:
            return self.prompt_tokens + self.completion_tokens
        return 0

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary representation.

        Returns:
            Dictionary representation
        """
        return {
            "content": self.content,
            "model": self.model,
            "finish_reason": self.finish_reason,
            "tokens_used": self.total_tokens,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "metadata": self.metadata,
        }
