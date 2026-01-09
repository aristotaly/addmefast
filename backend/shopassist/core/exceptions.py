"""Custom exception hierarchy for the application."""

from typing import Any


class ShopAssistError(Exception):
    """Base exception for all application errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


# Authentication errors
class AuthenticationError(ShopAssistError):
    """Authentication failed."""

    pass


class InvalidCredentialsError(AuthenticationError):
    """Invalid username or password."""

    pass


class TokenExpiredError(AuthenticationError):
    """Token has expired."""

    pass


class InvalidTokenError(AuthenticationError):
    """Token is invalid."""

    pass


# Authorization errors
class AuthorizationError(ShopAssistError):
    """User is not authorized for this action."""

    pass


class InsufficientPermissionsError(AuthorizationError):
    """User lacks required permissions."""

    pass


# Resource errors
class ResourceNotFoundError(ShopAssistError):
    """Requested resource was not found."""

    pass


class ResourceConflictError(ShopAssistError):
    """Resource already exists or conflicts with existing data."""

    pass


# Validation errors
class ValidationError(ShopAssistError):
    """Input validation failed."""

    pass


# Integration errors
class IntegrationError(ShopAssistError):
    """External integration failed."""

    pass


class ShopifyError(IntegrationError):
    """Shopify API error."""

    pass


class LLMError(IntegrationError):
    """LLM provider error."""

    pass


class EmailError(IntegrationError):
    """Email service error."""

    pass


# Rate limiting
class RateLimitError(ShopAssistError):
    """Rate limit exceeded."""

    pass


# Knowledge errors
class KnowledgeError(ShopAssistError):
    """Knowledge system error."""

    pass


class EmbeddingError(KnowledgeError):
    """Failed to generate embeddings."""

    pass


class RetrievalError(KnowledgeError):
    """Failed to retrieve knowledge."""

    pass


# Agent errors
class AgentError(ShopAssistError):
    """Agent orchestration error."""

    pass


class SafetyPolicyViolationError(AgentError):
    """Response violates safety policy."""

    pass
