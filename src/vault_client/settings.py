"""Configuration models for Vault."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True, slots=True)
class VaultSettings:
    """Vault connection settings."""

    addr: str
    verify: bool = True
    namespace: Optional[str] = None


@dataclass(frozen=True, slots=True)
class VaultAuth:
    """Vault authentication settings.

    Use either:
      - token
      - approle=(role_id, secret_id)
    """

    token: Optional[str] = None
    approle: Optional[Tuple[str, str]] = None  # (role_id, secret_id)

    def __post_init__(self) -> None:
        if not self.token and not self.approle:
            raise ValueError("VaultAuth requires either token or approle=(role_id, secret_id)")
