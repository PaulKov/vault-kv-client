"""Compatibility wrapper for ``vault_client.providers.env``."""

from __future__ import annotations

from .._compat import warn_legacy_import

warn_legacy_import()

from vault_kv_client.providers.env import (  # noqa: E402
    auth_from_env,
    get_env,
    settings_from_env,
)

__all__ = ["get_env", "settings_from_env", "auth_from_env"]
