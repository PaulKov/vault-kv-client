"""Environment-based configuration helpers."""

from __future__ import annotations

import os
from typing import Optional, Tuple

from ..settings import VaultAuth, VaultSettings


def _bool_from_env(v: Optional[str], default: bool = True) -> bool:
    if v is None:
        return default
    return not (str(v).strip().lower() in {"0", "false", "no", "off"})


def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    val = os.getenv(key)
    return val if val not in (None, "") else default


def settings_from_env(
    *,
    addr_key: str = "VAULT_ADDR",
    verify_key: str = "VAULT_VERIFY",
    namespace_key: str = "VAULT_NAMESPACE",
) -> Optional[VaultSettings]:
    addr = get_env(addr_key)
    if not addr:
        return None
    verify = _bool_from_env(get_env(verify_key), default=True)
    namespace = get_env(namespace_key)
    return VaultSettings(addr=addr, verify=verify, namespace=namespace)


def auth_from_env(
    *,
    token_key: str = "VAULT_TOKEN",
    role_id_key: str = "VAULT_ROLE_ID",
    secret_id_key: str = "VAULT_SECRET_ID",
) -> Optional[VaultAuth]:
    token = get_env(token_key)
    if token:
        return VaultAuth(token=token)

    role_id = get_env(role_id_key)
    secret_id = get_env(secret_id_key)
    if role_id and secret_id:
        return VaultAuth(approle=(role_id, secret_id))

    return None
