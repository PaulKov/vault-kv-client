"""Configuration models for Vault connection and authentication flows."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple, Union


VaultVerify = Union[bool, str]


@dataclass(frozen=True, slots=True)
class VaultKubernetesAuth:
    """Vault Kubernetes auth configuration.

    Attributes:
        role: Vault role bound to the Kubernetes service account.
        mount_point: Auth mount point. ``k8s`` is a common convention.
        jwt: Optional service account JWT provided directly.
        jwt_file: File path used when ``jwt`` is not supplied.
    """

    role: str
    mount_point: str = "k8s"
    jwt: Optional[str] = None
    jwt_file: str = "/var/run/secrets/kubernetes.io/serviceaccount/token"


@dataclass(frozen=True, slots=True)
class VaultJWTAuth:
    """Vault JWT/OIDC auth backend configuration."""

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
    verify: VaultVerify = True
    namespace: Optional[str] = None


@dataclass(frozen=True, slots=True)
class VaultAuth:
    """Vault authentication settings.

    Exactly one auth method must be configured.
    """

    token: Optional[str] = None
    approle: Optional[Tuple[str, str]] = None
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
