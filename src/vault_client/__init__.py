"""Compatibility layer for the deprecated ``vault_client`` package name."""

from __future__ import annotations

from ._compat import warn_legacy_import

warn_legacy_import()

from vault_kv_client import (  # noqa: E402
    __version__,
    SecretNotFoundError,
    VaultAuth,
    VaultClientError,
    VaultDependencyError,
    VaultJWTAuth,
    VaultKubernetesAuth,
    VaultManager,
    VaultNotConfiguredError,
    VaultSettings,
    get_creds,
    get_default_manager,
)

__all__ = [
    "VaultManager",
    "VaultSettings",
    "VaultAuth",
    "VaultJWTAuth",
    "VaultKubernetesAuth",
    "VaultClientError",
    "VaultNotConfiguredError",
    "VaultDependencyError",
    "SecretNotFoundError",
    "get_default_manager",
    "get_creds",
    "__version__",
]
