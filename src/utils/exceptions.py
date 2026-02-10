"""
Custom exceptions for migration tool.
"""


class MigrationException(Exception):
    """Base exception for migration operations."""
    pass


class ADXException(MigrationException):
    """Exception for ADX operations."""
    pass


class FabricException(MigrationException):
    """Exception for Fabric operations."""
    pass


class DataMigrationException(MigrationException):
    """Exception for data migration operations."""
    pass


class ConfigurationException(MigrationException):
    """Exception for configuration errors."""
    pass


class StreamingException(MigrationException):
    """Exception for streaming operations."""
    pass


class AuthenticationException(MigrationException):
    """Exception for authentication failures."""
    pass


class ValidationException(MigrationException):
    """Exception for validation errors."""
    pass
