"""
Conversation and Message domain entities.
Represents chat conversations and individual messages.
"""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    """Message role enumeration."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    FUNCTION = "function"


class MessageStatus(str, Enum):
    """Message processing status."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Message(BaseModel):
    """
    Message entity representing a single message in a conversation.
    """

    id: UUID = Field(default_factory=uuid4, description="Unique message identifier")
    conversation_id: UUID = Field(..., description="ID of the conversation this message belongs to")
    role: MessageRole = Field(..., description="Role of the message sender")
    content: str = Field(..., description="Message content")
    status: MessageStatus = Field(default=MessageStatus.PENDING, description="Message status")
    model: Optional[str] = Field(None, description="AI model used for generation")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    tokens_used: Optional[int] = Field(None, description="Number of tokens used")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Update timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}

    def mark_processing(self) -> None:
        """Mark message as processing."""
        self.status = MessageStatus.PROCESSING
        self.updated_at = datetime.utcnow()

    def mark_completed(self, tokens_used: Optional[int] = None) -> None:
        """
        Mark message as completed.

        Args:
            tokens_used: Number of tokens used in processing
        """
        self.status = MessageStatus.COMPLETED
        self.updated_at = datetime.utcnow()
        if tokens_used is not None:
            self.tokens_used = tokens_used

    def mark_failed(self, error: str) -> None:
        """
        Mark message as failed.

        Args:
            error: Error message
        """
        self.status = MessageStatus.FAILED
        self.updated_at = datetime.utcnow()
        self.metadata["error"] = error


class ConversationStatus(str, Enum):
    """Conversation status enumeration."""

    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"


class Conversation(BaseModel):
    """
    Conversation entity representing a chat session.
    """

    id: UUID = Field(default_factory=uuid4, description="Unique conversation identifier")
    title: Optional[str] = Field(None, description="Conversation title")
    user_id: Optional[str] = Field(None, description="User identifier")
    sdk_name: str = Field(..., description="SDK used for this conversation")
    status: ConversationStatus = Field(
        default=ConversationStatus.ACTIVE, description="Conversation status"
    )
    messages: List[Message] = Field(default_factory=list, description="Conversation messages")
    context: Dict[str, Any] = Field(default_factory=dict, description="Conversation context")
    total_tokens: int = Field(default=0, description="Total tokens used in conversation")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Update timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}

    def add_message(self, message: Message) -> None:
        """
        Add a message to the conversation.

        Args:
            message: Message to add
        """
        self.messages.append(message)
        self.updated_at = datetime.utcnow()

    def get_message_history(self, limit: Optional[int] = None) -> List[Message]:
        """
        Get message history.

        Args:
            limit: Maximum number of messages to return

        Returns:
            List of messages, most recent last
        """
        if limit is None:
            return self.messages
        return self.messages[-limit:]

    def archive(self) -> None:
        """Archive the conversation."""
        self.status = ConversationStatus.ARCHIVED
        self.updated_at = datetime.utcnow()

    def delete(self) -> None:
        """Mark conversation as deleted."""
        self.status = ConversationStatus.DELETED
        self.updated_at = datetime.utcnow()

    def update_tokens(self, tokens: int) -> None:
        """
        Update total token count.

        Args:
            tokens: Number of tokens to add
        """
        self.total_tokens += tokens
        self.updated_at = datetime.utcnow()

    def get_context_window(self) -> List[Dict[str, str]]:
        """
        Get conversation context in format suitable for AI models.

        Returns:
            List of messages in {"role": "...", "content": "..."} format
        """
        return [{"role": msg.role.value, "content": msg.content} for msg in self.messages]
