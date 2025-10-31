"""
Chat Orchestrator - Use case for managing chat conversations.
Coordinates between domain entities, repositories, and AI services.
"""
from typing import AsyncIterator, List, Optional
from uuid import UUID

from loguru import logger

from core.events import Event, EventBus
from core.registry import get_sdk_registry
from domain.entities.conversation import Conversation, Message, MessageRole, MessageStatus
from domain.value_objects.ai_request import AIRequest, AIResponse


class ChatOrchestrator:
    """
    Orchestrates chat conversations.
    Manages conversation flow, message handling, and AI model interaction.
    """

    def __init__(self, event_bus: Optional[EventBus] = None) -> None:
        """
        Initialize chat orchestrator.

        Args:
            event_bus: Optional event bus for publishing events
        """
        self.sdk_registry = get_sdk_registry()
        self.event_bus = event_bus

    async def create_conversation(
        self, sdk_name: str, user_id: Optional[str] = None, title: Optional[str] = None
    ) -> Conversation:
        """
        Create a new conversation.

        Args:
            sdk_name: Name of SDK to use
            user_id: Optional user identifier
            title: Optional conversation title

        Returns:
            New conversation instance

        Raises:
            KeyError: If SDK not found
        """
        # Validate SDK exists
        if not self.sdk_registry.has(sdk_name):
            raise KeyError(f"SDK '{sdk_name}' not found")

        conversation = Conversation(sdk_name=sdk_name, user_id=user_id, title=title)

        logger.info(f"Created conversation {conversation.id} using SDK '{sdk_name}'")

        # Publish event
        if self.event_bus:
            await self.event_bus.publish(
                Event(
                    type="conversation.created",
                    payload={
                        "conversation_id": str(conversation.id),
                        "sdk_name": sdk_name,
                        "user_id": user_id,
                    },
                )
            )

        return conversation

    async def send_message(
        self,
        conversation: Conversation,
        content: str,
        system_prompt: Optional[str] = None,
        **generation_params,
    ) -> Message:
        """
        Send a message in a conversation and get AI response.

        Args:
            conversation: Conversation instance
            content: Message content
            system_prompt: Optional system prompt
            **generation_params: Additional parameters for AI generation

        Returns:
            AI-generated response message

        Raises:
            Exception: If message processing fails
        """
        # Create user message
        user_message = Message(
            conversation_id=conversation.id,
            role=MessageRole.USER,
            content=content,
            status=MessageStatus.COMPLETED,
        )
        conversation.add_message(user_message)

        # Create assistant message placeholder
        assistant_message = Message(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT,
            content="",
            status=MessageStatus.PROCESSING,
        )
        conversation.add_message(assistant_message)

        try:
            # Get SDK adapter
            sdk = self.sdk_registry.get(conversation.sdk_name)

            # Prepare AI request
            ai_request = AIRequest(
                prompt=content,
                system_prompt=system_prompt,
                conversation_history=conversation.get_context_window()[:-2],  # Exclude current
                **generation_params,
            )

            # Generate response
            logger.info(f"Generating response for conversation {conversation.id}")
            response: AIResponse = await sdk.generate(ai_request)

            # Update assistant message
            assistant_message.content = response.content
            assistant_message.model = response.model
            assistant_message.mark_completed(tokens_used=response.total_tokens)

            # Update conversation token count
            conversation.update_tokens(response.total_tokens)

            logger.info(
                f"Generated response for conversation {conversation.id} "
                f"(tokens: {response.total_tokens})"
            )

            # Publish event
            if self.event_bus:
                await self.event_bus.publish(
                    Event(
                        type="message.completed",
                        payload={
                            "conversation_id": str(conversation.id),
                            "message_id": str(assistant_message.id),
                            "tokens_used": response.total_tokens,
                        },
                    )
                )

            return assistant_message

        except Exception as e:
            logger.error(f"Error generating response: {e}", exc_info=True)
            assistant_message.mark_failed(str(e))

            # Publish error event
            if self.event_bus:
                await self.event_bus.publish(
                    Event(
                        type="message.failed",
                        payload={
                            "conversation_id": str(conversation.id),
                            "message_id": str(assistant_message.id),
                            "error": str(e),
                        },
                    )
                )

            raise

    async def send_message_stream(
        self,
        conversation: Conversation,
        content: str,
        system_prompt: Optional[str] = None,
        **generation_params,
    ) -> AsyncIterator[str]:
        """
        Send a message and stream the AI response.

        Args:
            conversation: Conversation instance
            content: Message content
            system_prompt: Optional system prompt
            **generation_params: Additional parameters for AI generation

        Yields:
            Chunks of generated content

        Raises:
            Exception: If message processing fails
        """
        # Create user message
        user_message = Message(
            conversation_id=conversation.id,
            role=MessageRole.USER,
            content=content,
            status=MessageStatus.COMPLETED,
        )
        conversation.add_message(user_message)

        # Create assistant message placeholder
        assistant_message = Message(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT,
            content="",
            status=MessageStatus.PROCESSING,
        )
        conversation.add_message(assistant_message)

        full_content = ""

        try:
            # Get SDK adapter
            sdk = self.sdk_registry.get(conversation.sdk_name)

            # Prepare AI request
            ai_request = AIRequest(
                prompt=content,
                system_prompt=system_prompt,
                conversation_history=conversation.get_context_window()[:-2],
                stream=True,
                **generation_params,
            )

            # Stream response
            async for chunk in sdk.generate_stream(ai_request):
                full_content += chunk
                yield chunk

            # Update assistant message
            assistant_message.content = full_content
            assistant_message.mark_completed()

            logger.info(f"Completed streaming response for conversation {conversation.id}")

        except Exception as e:
            logger.error(f"Error in streaming response: {e}", exc_info=True)
            assistant_message.mark_failed(str(e))
            raise

    def get_conversation_summary(self, conversation: Conversation) -> dict:
        """
        Get a summary of the conversation.

        Args:
            conversation: Conversation instance

        Returns:
            Dictionary with conversation summary
        """
        return {
            "id": str(conversation.id),
            "title": conversation.title,
            "sdk_name": conversation.sdk_name,
            "status": conversation.status.value,
            "message_count": len(conversation.messages),
            "total_tokens": conversation.total_tokens,
            "created_at": conversation.created_at.isoformat(),
            "updated_at": conversation.updated_at.isoformat(),
        }
