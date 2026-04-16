"""Compatibility exports for the deprecated ``vault_client.settings`` module."""

from __future__ import annotations

from ._compat import warn_legacy_import

warn_legacy_import()

from vault_kv_client.settings import (  # noqa: E402
    VaultAuth,
    VaultJWTAuth,
    VaultKubernetesAuth,
    VaultSettings,
    VaultVerify,
)

__all__ = [
    "VaultVerify",
    "VaultKubernetesAuth",
    "VaultJWTAuth",
    "VaultSettings",
    "VaultAuth",
]
