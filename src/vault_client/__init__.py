"""vault-client public API.

Import name: `vault_client`
PyPI name: `vault-client`
"""

from __future__ import annotations

from .errors import (
    SecretNotFoundError,
    VaultClientError,
    VaultDependencyError,
    VaultNotConfiguredError,
)
from .manager import VaultManager
from .settings import VaultAuth, VaultJWTAuth, VaultSettings
from .convenience import get_creds, get_default_manager

__all__ = [
    "VaultManager",
    "VaultSettings",
    "VaultAuth",
    "VaultJWTAuth",
    "VaultClientError",
    "VaultNotConfiguredError",
    "VaultDependencyError",
    "SecretNotFoundError",
    "get_default_manager",
    "get_creds",
]
