"""Backward-compatible module alias inside the canonical package."""

from __future__ import annotations

from .convenience import get_creds, get_default_manager
from .manager import VaultManager
from .settings import VaultAuth, VaultJWTAuth, VaultKubernetesAuth, VaultSettings

__all__ = [
    "VaultManager",
    "VaultSettings",
    "VaultAuth",
    "VaultJWTAuth",
    "VaultKubernetesAuth",
    "get_default_manager",
    "get_creds",
]
