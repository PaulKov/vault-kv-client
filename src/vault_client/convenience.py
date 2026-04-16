"""Compatibility exports for the deprecated ``vault_client.convenience`` module."""

from __future__ import annotations

from ._compat import warn_legacy_import

warn_legacy_import()

from vault_kv_client.convenience import get_creds, get_default_manager  # noqa: E402

__all__ = ["get_default_manager", "get_creds"]
