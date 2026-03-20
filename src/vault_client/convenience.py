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

    Reads (ENV first, then Airflow Variables as a fallback):
    Connection:
      VAULT_ADDR / VAULT_SERVER_URL, VAULT_NAMESPACE
      VAULT_SKIP_VERIFY / VAULT_CACERT / VAULT_CACERT_BYTES / VAULT_VERIFY
    Auth (one of):
      VAULT_TOKEN
      Vault JWT auth: VAULT_AUTH_METHOD=jwt + VAULT_JWT/VAULT_ID_TOKEN/VAULT_JWT_ENV_VAR/VAULT_JWT_FILE
        (+ optional VAULT_AUTH_ROLE, VAULT_PATH/VAULT_AUTH_PATH)
      Kubernetes auth: VAULT_AUTH_METHOD=kubernetes + VAULT_ROLE + VAULT_PATH
        (+ optional VAULT_JWT/VAULT_JWT_FILE)
      AppRole: VAULT_ROLE_ID + VAULT_SECRET_ID
    """
    global _DEFAULT_VM
    if _DEFAULT_VM is not None:
        return _DEFAULT_VM

    # 1) Prefer ENV (Deckhouse/Helm friendly)
    settings = settings_from_env()

    _jwt_error: Optional[Exception] = None
    try:
        auth = auth_from_env()
    except ValueError as e:
        auth = None
        _jwt_error = e

    # 2) Fallback to Airflow Variables (legacy patterns)
    if settings is None:
        addr = _get_env_or_airflow("VAULT_ADDR")
        if not addr:
            if _jwt_error:
                raise VaultNotConfiguredError(str(_jwt_error)) from _jwt_error
            raise VaultNotConfiguredError("VAULT_ADDR is not set")
        namespace = _get_env_or_airflow("VAULT_NAMESPACE")
        # Only the simple boolean verify is supported for Airflow Variables fallback.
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
            if _jwt_error:
                raise VaultNotConfiguredError(str(_jwt_error)) from _jwt_error
            raise VaultNotConfiguredError(
                "Set VAULT_TOKEN, Vault JWT auth env vars, Kubernetes auth "
                "(VAULT_ROLE+VAULT_PATH), or VAULT_ROLE_ID+VAULT_SECRET_ID"
            )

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