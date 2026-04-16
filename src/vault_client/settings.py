"""Configuration models for Vault.

This library is intentionally small, but it needs to work well across common
runtime environments such as Kubernetes and GitLab CI.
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
class VaultJWTAuth:
    """Vault JWT auth configuration.

    role: optional Vault role name. If omitted, Vault may use the auth mount's
        configured ``default_role``.
    mount_point: auth mount point, commonly ``jwt``.
    jwt: optional JWT / ID token to use directly.
    jwt_file: optional file path to read the JWT / ID token from.
    """

    role: Optional[str] = None
    mount_point: str = "jwt"
    jwt: Optional[str] = None
    jwt_file: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.jwt and not self.jwt_file:
            raise ValueError("VaultJWTAuth requires one of: jwt, jwt_file")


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
      - jwt=VaultJWTAuth(...)
    """

    token: Optional[str] = None
    approle: Optional[Tuple[str, str]] = None  # (role_id, secret_id)
    kubernetes: Optional[VaultKubernetesAuth] = None
    jwt: Optional[VaultJWTAuth] = None

    def __post_init__(self) -> None:
        methods = [bool(self.token), bool(self.approle), bool(self.kubernetes), bool(self.jwt)]
        if sum(methods) == 0:
            raise ValueError(
                "VaultAuth requires one of: token, approle=(role_id, secret_id), "
                "kubernetes=VaultKubernetesAuth, jwt=VaultJWTAuth"
            )
        if sum(methods) > 1:
            raise ValueError("VaultAuth methods are mutually exclusive: specify only one")
