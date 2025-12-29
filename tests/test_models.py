from __future__ import annotations

import pytest

from vault_client.settings import VaultAuth, VaultSettings


def test_vault_auth_requires_method():
    with pytest.raises(ValueError):
        VaultAuth()


def test_vault_settings_ok():
    s = VaultSettings(addr="https://vault.example", verify=True, namespace=None)
    assert s.addr.startswith("https://")
