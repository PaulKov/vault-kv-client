"""Compatibility exports for the deprecated ``vault_client.errors`` module."""

from __future__ import annotations

from ._compat import warn_legacy_import

warn_legacy_import()

from vault_kv_client.errors import (  # noqa: E402
    SecretNotFoundError,
    VaultClientError,
    VaultDependencyError,
    VaultNotConfiguredError,
)

__all__ = [
    "VaultClientError",
    "VaultNotConfiguredError",
    "VaultDependencyError",
    "SecretNotFoundError",
]
