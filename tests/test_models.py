from __future__ import annotations

import vault_kv_client
import pytest

from vault_kv_client import VaultAuth, VaultJWTAuth, VaultKubernetesAuth, VaultSettings


def test_vault_auth_requires_method() -> None:
    with pytest.raises(ValueError):
        VaultAuth()


def test_vault_auth_accepts_jwt() -> None:
    auth = VaultAuth(jwt=VaultJWTAuth(jwt="gitlab-id-token"))
    assert auth.jwt is not None
    assert auth.jwt.jwt == "gitlab-id-token"


def test_vault_auth_methods_are_mutually_exclusive() -> None:
    with pytest.raises(ValueError):
        VaultAuth(token="vault-token", jwt=VaultJWTAuth(jwt="gitlab-id-token"))


def test_vault_jwt_auth_requires_token_source() -> None:
    with pytest.raises(ValueError):
        VaultJWTAuth()


def test_vault_settings_ok() -> None:
    settings = VaultSettings(addr="https://vault.example", verify=True, namespace=None)
    assert settings.addr.startswith("https://")


def test_root_package_exports_kubernetes_auth() -> None:
    auth = VaultAuth(kubernetes=VaultKubernetesAuth(role="my-role"))
    assert auth.kubernetes is not None
    assert auth.kubernetes.mount_point == "k8s"


def test_root_package_exposes_version() -> None:
    assert isinstance(vault_kv_client.__version__, str)
    assert vault_kv_client.__version__
