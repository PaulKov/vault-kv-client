from __future__ import annotations

import pytest

from vault_client.settings import VaultAuth, VaultJWTAuth, VaultSettings


def test_vault_auth_requires_method():
    with pytest.raises(ValueError):
        VaultAuth()


def test_vault_auth_accepts_jwt():
    auth = VaultAuth(jwt=VaultJWTAuth(jwt="gitlab-id-token"))
    assert auth.jwt is not None
    assert auth.jwt.jwt == "gitlab-id-token"


def test_vault_auth_methods_are_mutually_exclusive():
    with pytest.raises(ValueError):
        VaultAuth(token="vault-token", jwt=VaultJWTAuth(jwt="gitlab-id-token"))


def test_vault_jwt_auth_requires_token_source():
    with pytest.raises(ValueError):
        VaultJWTAuth()


def test_vault_settings_ok():
    s = VaultSettings(addr="https://vault.example", verify=True, namespace=None)
    assert s.addr.startswith("https://")
