"""Compatibility exports for the deprecated ``vault_client.vault_manager`` module."""

from __future__ import annotations

from ._compat import warn_legacy_import

warn_legacy_import()

from vault_kv_client.vault_manager import (  # noqa: E402
    VaultAuth,
    VaultJWTAuth,
    VaultKubernetesAuth,
    VaultManager,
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
    "get_default_manager",
    "get_creds",
]
