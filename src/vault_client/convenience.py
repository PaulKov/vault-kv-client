"""Convenience helpers (optional) for creating a default VaultManager."""

from __future__ import annotations

from typing import Optional

from .errors import VaultNotConfiguredError
from .manager import VaultManager
from .providers.airflow import get_airflow_variable
from .providers.env import auth_from_env, get_env, settings_from_env
from .settings import VaultAuth, VaultSettings

_DEFAULT_VM: Optional[VaultManager] = None


def _get_env_or_airflow(key: str, default: Optional[str] = None) -> Optional[str]:
    v = get_env(key)
    if v:
        return v
    return get_airflow_variable(key) or default


def get_default_manager() -> VaultManager:
    """Create a lazily-initialized global manager from ENV / Airflow Variables.

    Reads:
      VAULT_ADDR, VAULT_VERIFY, VAULT_NAMESPACE,
      VAULT_TOKEN or (VAULT_ROLE_ID + VAULT_SECRET_ID)
    """
    global _DEFAULT_VM
    if _DEFAULT_VM is not None:
        return _DEFAULT_VM

    addr = _get_env_or_airflow("VAULT_ADDR")
    if not addr:
        raise VaultNotConfiguredError("VAULT_ADDR is not set")

    verify_raw = _get_env_or_airflow("VAULT_VERIFY", default="true")
    verify = str(verify_raw).strip().lower() not in {"0", "false", "no", "off"}
    namespace = _get_env_or_airflow("VAULT_NAMESPACE")

    token = _get_env_or_airflow("VAULT_TOKEN")
    role_id = _get_env_or_airflow("VAULT_ROLE_ID")
    secret_id = _get_env_or_airflow("VAULT_SECRET_ID")

    settings = VaultSettings(addr=addr, verify=verify, namespace=namespace)
    if token:
        auth = VaultAuth(token=token)
    elif role_id and secret_id:
        auth = VaultAuth(approle=(role_id, secret_id))
    else:
        raise VaultNotConfiguredError("Set VAULT_TOKEN or VAULT_ROLE_ID+VAULT_SECRET_ID")

    _DEFAULT_VM = VaultManager(settings=settings, auth=auth)
    return _DEFAULT_VM


def get_creds(mount_point: str, path: str, *, raise_on_deleted_version: bool = True, **kwargs):
    """Convenience wrapper for reading a secret using the default manager."""
    return get_default_manager().get_secret(
        mount_point,
        path,
        raise_on_deleted_version=raise_on_deleted_version,
        **kwargs,
    )
