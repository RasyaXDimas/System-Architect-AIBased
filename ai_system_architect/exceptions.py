"""
Custom exceptions for AI System Architect.
Centralized exception handling for better error management.
"""


class ArchitectException(Exception):
    """Base exception for all architect-related errors."""
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class APIError(ArchitectException):
    """Raised when external API calls fail."""
    
    def __init__(self, message: str, status_code: int = None, response_text: str = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_text = response_text


class APIKeyError(ArchitectException):
    """Raised when API key is missing or invalid."""
    pass


class ValidationError(ArchitectException):
    """Raised when input validation fails."""
    pass


class RateLimitError(ArchitectException):
    """Raised when rate limit is exceeded."""
    
    def __init__(self, message: str, retry_after: int = None):
        super().__init__(message)
        self.retry_after = retry_after


class JSONParseError(ArchitectException):
    """Raised when JSON parsing fails."""
    pass


class ConfigurationError(ArchitectException):
    """Raised when configuration is invalid."""
    pass


class AuthenticationError(ArchitectException):
    """Raised when authentication fails."""
    pass


class AuthorizationError(ArchitectException):
    """Raised when user is not authorized."""
    pass
