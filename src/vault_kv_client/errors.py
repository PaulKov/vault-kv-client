"""Custom exceptions exposed by :mod:`vault_kv_client`."""

from __future__ import annotations


class VaultClientError(Exception):
    """Base exception for all package-specific failures."""


class VaultNotConfiguredError(VaultClientError):
    """Raised when required Vault configuration is missing."""


class VaultDependencyError(VaultClientError):
    """Raised when a dependency is missing or runtime prerequisites are not met."""


class SecretNotFoundError(VaultClientError):
    """Raised when a requested secret path does not exist."""
