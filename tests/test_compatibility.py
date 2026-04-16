from __future__ import annotations

import importlib
import sys
import warnings


def _clear_legacy_modules() -> None:
    for module_name in list(sys.modules):
        if module_name == "vault_client" or module_name.startswith("vault_client."):
            sys.modules.pop(module_name)


def test_legacy_root_import_warns_and_re_exports_api() -> None:
    _clear_legacy_modules()

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", DeprecationWarning)
        legacy_package = importlib.import_module("vault_client")

    assert any(item.category is DeprecationWarning for item in caught)
    assert legacy_package.VaultManager.__module__ == "vault_kv_client.manager"
    assert legacy_package.VaultKubernetesAuth.__module__ == "vault_kv_client.settings"


def test_legacy_submodule_imports_still_work() -> None:
    _clear_legacy_modules()

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", DeprecationWarning)
        settings_module = importlib.import_module("vault_client.settings")
        env_module = importlib.import_module("vault_client.providers.env")

    assert any(item.category is DeprecationWarning for item in caught)
    assert settings_module.VaultAuth.__module__ == "vault_kv_client.settings"
    assert callable(env_module.auth_from_env)
