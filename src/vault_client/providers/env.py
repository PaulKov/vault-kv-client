"""Environment-based configuration helpers."""

from __future__ import annotations

import os
import tempfile
from typing import Optional

from ..settings import VaultAuth, VaultKubernetesAuth, VaultSettings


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
    skip_verify_key: str = "VAULT_SKIP_VERIFY",
    cacert_key: str = "VAULT_CACERT",
    cacert_bytes_key: str = "VAULT_CACERT_BYTES",
) -> Optional[VaultSettings]:
    addr = get_env(addr_key)
    if not addr:
        return None

    # Priority (K8s-friendly):
    #  1) VAULT_SKIP_VERIFY=true  -> verify=False
    #  2) VAULT_CACERT=/path      -> verify='/path'
    #  3) VAULT_CACERT_BYTES=PEM  -> write temp file, verify='/tmp/...'
    #  4) VAULT_VERIFY=true/false -> verify=bool
    if _bool_from_env(get_env(skip_verify_key), default=False):
        verify: object = False
    else:
        cacert = get_env(cacert_key)
        if cacert:
            verify = cacert
        else:
            cacert_bytes = get_env(cacert_bytes_key)
            if cacert_bytes:
                # hvac expects a CA bundle path, so we materialize bytes into a temp file.
                # NOTE: the file is created with restrictive permissions by default.
                tf = tempfile.NamedTemporaryFile(prefix="vault-cacert-", suffix=".pem", delete=False)
                with tf:
                    tf.write(cacert_bytes.encode("utf-8"))
                verify = tf.name
            else:
                verify = _bool_from_env(get_env(verify_key), default=True)
    namespace = get_env(namespace_key)
    return VaultSettings(addr=addr, verify=verify, namespace=namespace)


def auth_from_env(
    *,
    token_key: str = "VAULT_TOKEN",
    role_id_key: str = "VAULT_ROLE_ID",
    secret_id_key: str = "VAULT_SECRET_ID",
    # Kubernetes auth (Deckhouse secrets-store-integration style)
    auth_method_key: str = "VAULT_AUTH_METHOD",
    k8s_role_key: str = "VAULT_ROLE",
    k8s_mount_key: str = "VAULT_PATH",
    k8s_jwt_key: str = "VAULT_JWT",
    k8s_jwt_file_key: str = "VAULT_JWT_FILE",
) -> Optional[VaultAuth]:
    token = get_env(token_key)
    if token:
        return VaultAuth(token=token)

    # Prefer Kubernetes auth when the environment clearly indicates it.
    auth_method = (get_env(auth_method_key) or "").strip().lower()
    k8s_role = get_env(k8s_role_key)
    k8s_mount = get_env(k8s_mount_key) or "k8s"
    if auth_method in {"kubernetes", "k8s", "jwt"} or k8s_role:
        if k8s_role:
            jwt = get_env(k8s_jwt_key)
            jwt_file = get_env(k8s_jwt_file_key) or "/var/run/secrets/kubernetes.io/serviceaccount/token"
            return VaultAuth(kubernetes=VaultKubernetesAuth(role=k8s_role, mount_point=k8s_mount, jwt=jwt, jwt_file=jwt_file))

    role_id = get_env(role_id_key)
    secret_id = get_env(secret_id_key)
    if role_id and secret_id:
        return VaultAuth(approle=(role_id, secret_id))

    return None
