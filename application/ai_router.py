"""
AI Router - Routes requests to appropriate AI SDK based on capabilities and load.
"""
from typing import List, Optional

from loguru import logger

from core.registry import SDKAdapter, get_sdk_registry
from domain.value_objects.ai_request import AIRequest, AIResponse


class AIRouter:
    """
    Routes AI requests to appropriate SDK.
    Implements smart routing based on capabilities, load balancing, and fallback.
    """

    def __init__(self, default_sdk: Optional[str] = None) -> None:
        """
        Initialize AI router.

        Args:
            default_sdk: Default SDK to use if no routing logic matches
        """
        self.sdk_registry = get_sdk_registry()
        self.default_sdk = default_sdk

    async def route_request(
        self, request: AIRequest, preferred_sdk: Optional[str] = None
    ) -> AIResponse:
        """
        Route an AI request to appropriate SDK and get response.

        Args:
            request: AI request to process
            preferred_sdk: Optional preferred SDK name

        Returns:
            AI response

        Raises:
            ValueError: If no suitable SDK found
            Exception: If request processing fails
        """
        # Use preferred SDK if specified and available
        if preferred_sdk and self.sdk_registry.has(preferred_sdk):
            sdk = self.sdk_registry.get(preferred_sdk)
            logger.info(f"Routing to preferred SDK: {preferred_sdk}")
            return await sdk.generate(request)

        # Use default SDK if configured
        if self.default_sdk and self.sdk_registry.has(self.default_sdk):
            sdk = self.sdk_registry.get(self.default_sdk)
            logger.info(f"Routing to default SDK: {self.default_sdk}")
            return await sdk.generate(request)

        # Try to find first available SDK
        available_sdks = self.sdk_registry.list_sdks()
        if not available_sdks:
            raise ValueError("No SDKs available for routing")

        sdk_name = available_sdks[0]
        sdk = self.sdk_registry.get(sdk_name)
        logger.info(f"Routing to first available SDK: {sdk_name}")
        return await sdk.generate(request)

    async def route_by_capability(self, request: AIRequest, capability: str) -> AIResponse:
        """
        Route request to SDK with specific capability.

        Args:
            request: AI request to process
            capability: Required capability

        Returns:
            AI response

        Raises:
            ValueError: If no SDK with capability found
        """
        sdks = self.sdk_registry.list_by_capability(capability)

        if not sdks:
            raise ValueError(f"No SDK found with capability: {capability}")

        sdk_name = sdks[0]
        sdk = self.sdk_registry.get(sdk_name)
        logger.info(f"Routing to SDK '{sdk_name}' for capability '{capability}'")

        return await sdk.generate(request)

    async def route_with_fallback(
        self, request: AIRequest, sdk_priority: List[str]
    ) -> AIResponse:
        """
        Route request with fallback chain.
        Tries SDKs in order until one succeeds.

        Args:
            request: AI request to process
            sdk_priority: List of SDK names in priority order

        Returns:
            AI response

        Raises:
            Exception: If all SDKs fail
        """
        errors = []

        for sdk_name in sdk_priority:
            if not self.sdk_registry.has(sdk_name):
                logger.warning(f"SDK '{sdk_name}' not found, skipping")
                continue

            try:
                sdk = self.sdk_registry.get(sdk_name)
                logger.info(f"Attempting to route to SDK: {sdk_name}")
                response = await sdk.generate(request)
                logger.info(f"Successfully routed to SDK: {sdk_name}")
                return response

            except Exception as e:
                logger.warning(f"SDK '{sdk_name}' failed: {e}")
                errors.append((sdk_name, str(e)))

        # All SDKs failed
        error_msg = "All SDKs failed: " + "; ".join(
            f"{name}: {error}" for name, error in errors
        )
        raise Exception(error_msg)

    def get_available_sdks(self) -> List[str]:
        """
        Get list of available SDK names.

        Returns:
            List of SDK names
        """
        return self.sdk_registry.list_sdks()

    def get_sdks_by_capability(self, capability: str) -> List[str]:
        """
        Get SDKs that support a specific capability.

        Args:
            capability: Capability to search for

        Returns:
            List of SDK names
        """
        return self.sdk_registry.list_by_capability(capability)

    async def check_sdk_availability(self, sdk_name: str) -> bool:
        """
        Check if an SDK is available and healthy.

        Args:
            sdk_name: SDK name to check

        Returns:
            True if SDK is available and healthy
        """
        if not self.sdk_registry.has(sdk_name):
            return False

        try:
            sdk = self.sdk_registry.get(sdk_name)
            return await sdk.health_check()
        except Exception as e:
            logger.error(f"Health check failed for SDK '{sdk_name}': {e}")
            return False
