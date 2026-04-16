"""Backward-compatible module name.

Some projects may have imported `VaultManager` from `vault_manager.py`.
Prefer importing from `vault_client` package:

    from vault_client import VaultManager

This module remains for compatibility:
    from vault_client.vault_manager import VaultManager
"""

from __future__ import annotations

from .manager import VaultManager
from .settings import VaultAuth, VaultJWTAuth, VaultSettings
from .convenience import get_default_manager, get_creds

__all__ = [
    "VaultManager",
    "VaultSettings",
    "VaultAuth",
    "VaultJWTAuth",
    "get_default_manager",
    "get_creds",
]
