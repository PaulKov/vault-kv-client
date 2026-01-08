"""Configuration models for Vault.

This library is intentionally small, but it needs to work well inside Kubernetes.
So besides classic Token/AppRole auth it also supports Vault Kubernetes auth.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple, Union


VaultVerify = Union[bool, str]


@dataclass(frozen=True, slots=True)
class VaultKubernetesAuth:
    """Vault Kubernetes auth configuration.

    role: Vault role name.
    mount_point: auth mount point (in your Stronghold it's `k8s`).
    jwt: optional JWT to use; if not provided, jwt_file is read.
    jwt_file: service account JWT file path.
    """

    role: str
    mount_point: str = "k8s"
    jwt: Optional[str] = None
    jwt_file: str = "/var/run/secrets/kubernetes.io/serviceaccount/token"


@dataclass(frozen=True, slots=True)
class VaultSettings:
    """Vault connection settings."""

    addr: str
    # hvac/requests `verify` supports bool or a path to a CA bundle.
    verify: VaultVerify = True
    namespace: Optional[str] = None


@dataclass(frozen=True, slots=True)
class VaultAuth:
    """Vault authentication settings.

    Use either:
      - token
      - approle=(role_id, secret_id)
      - kubernetes=VaultKubernetesAuth(...)
    """

    token: Optional[str] = None
    approle: Optional[Tuple[str, str]] = None  # (role_id, secret_id)
    kubernetes: Optional[VaultKubernetesAuth] = None

    def __post_init__(self) -> None:
        methods = [bool(self.token), bool(self.approle), bool(self.kubernetes)]
        if sum(methods) == 0:
            raise ValueError("VaultAuth requires one of: token, approle=(role_id, secret_id), kubernetes=VaultKubernetesAuth")
        if sum(methods) > 1:
            raise ValueError("VaultAuth methods are mutually exclusive: specify only one")
