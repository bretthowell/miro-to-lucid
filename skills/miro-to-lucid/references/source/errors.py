"""Shared exception types for the migration pipeline."""


class MigrationError(Exception):
    """Base class for expected migration failures."""


class ConfigurationError(MigrationError):
    """Raised when required local configuration is missing or invalid."""


class OAuthError(MigrationError):
    """Raised when a local OAuth flow fails."""


class ApiError(MigrationError):
    """Raised when a remote API returns an unusable response."""


class RemoteAuthenticationError(ApiError):
    """Raised when a remote API rejects an access token."""


class TranslationError(MigrationError):
    """Raised when Miro data cannot be translated safely."""


class PayloadTooLargeError(MigrationError):
    """Raised when Lucid payload size limits are exceeded."""


class ChunkingError(MigrationError):
    """Raised when a board cannot be split within configured limits."""
