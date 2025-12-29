"""Exceptions for vault-client."""

from __future__ import annotations


class VaultClientError(Exception):
    """Base exception for vault-client."""


class VaultNotConfiguredError(VaultClientError):
    """Raised when required Vault configuration is missing."""


class VaultDependencyError(VaultClientError):
    """Raised when a required dependency is missing or misconfigured."""


class SecretNotFoundError(VaultClientError):
    """Raised when a secret path does not exist."""
