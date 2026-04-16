"""Convenience helpers for environment-driven Vault bootstrap."""

from __future__ import annotations

from typing import Any, Optional

from .errors import VaultNotConfiguredError
from .manager import VaultManager
from .providers.airflow import get_airflow_variable
from .providers.env import auth_from_env, get_env, settings_from_env
from .settings import VaultAuth, VaultSettings

_DEFAULT_VM: Optional[VaultManager] = None


def _get_env_or_airflow(key: str, default: Optional[str] = None) -> Optional[str]:
    value = get_env(key)
    if value:
        return value
    return get_airflow_variable(key) or default


def get_default_manager() -> VaultManager:
    """Create a lazily-initialized global manager from env vars or Airflow Variables."""

    global _DEFAULT_VM
    if _DEFAULT_VM is not None:
        return _DEFAULT_VM

    settings = settings_from_env()
    try:
        auth = auth_from_env()
    except ValueError as exc:
        raise VaultNotConfiguredError(str(exc)) from exc

    if settings is None:
        addr = _get_env_or_airflow("VAULT_ADDR")
        if not addr:
            raise VaultNotConfiguredError("VAULT_ADDR is not set")
        namespace = _get_env_or_airflow("VAULT_NAMESPACE")
        verify_raw = _get_env_or_airflow("VAULT_VERIFY", default="true")
        verify = str(verify_raw).strip().lower() not in {"0", "false", "no", "off"}
        settings = VaultSettings(addr=addr, verify=verify, namespace=namespace)

    if auth is None:
        token = _get_env_or_airflow("VAULT_TOKEN")
        role_id = _get_env_or_airflow("VAULT_ROLE_ID")
        secret_id = _get_env_or_airflow("VAULT_SECRET_ID")
        if token:
            auth = VaultAuth(token=token)
        elif role_id and secret_id:
            auth = VaultAuth(approle=(role_id, secret_id))
        else:
            raise VaultNotConfiguredError(
                "Set VAULT_TOKEN, Vault JWT auth env vars, Kubernetes auth "
                "(VAULT_ROLE+VAULT_PATH), or VAULT_ROLE_ID+VAULT_SECRET_ID"
            )

    _DEFAULT_VM = VaultManager(settings=settings, auth=auth)
    return _DEFAULT_VM


def get_creds(
    mount_point: str,
    path: str,
    *,
    raise_on_deleted_version: bool = True,
    **kwargs: Any,
) -> dict[str, Any]:
    """Read a secret through the lazily initialized default manager."""

    return get_default_manager().get_secret(
        mount_point,
        path,
        raise_on_deleted_version=raise_on_deleted_version,
        **kwargs,
    )
