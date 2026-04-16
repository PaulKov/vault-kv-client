"""Public API for the canonical ``vault_kv_client`` package."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from .convenience import get_creds, get_default_manager
from .errors import (
    SecretNotFoundError,
    VaultClientError,
    VaultDependencyError,
    VaultNotConfiguredError,
)
from .manager import VaultManager
from .settings import VaultAuth, VaultJWTAuth, VaultKubernetesAuth, VaultSettings

try:
    __version__ = version("vault-kv-client")
except PackageNotFoundError:  # pragma: no cover - only happens in editable local workflows
    __version__ = "0.1.0"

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
