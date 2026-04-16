"""Compatibility exports for the deprecated ``vault_client.manager`` module."""

from __future__ import annotations

from ._compat import warn_legacy_import

warn_legacy_import()

from vault_kv_client.manager import KVVersion, VaultManager, hvac, hvac_exceptions  # noqa: E402

__all__ = ["KVVersion", "VaultManager", "hvac", "hvac_exceptions"]
