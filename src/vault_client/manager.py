"""VaultManager: HashiCorp Vault KV v1/v2 client wrapper."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any, Dict, Optional

from .errors import SecretNotFoundError, VaultDependencyError
from .settings import VaultAuth, VaultJWTAuth, VaultKubernetesAuth, VaultSettings

logger = logging.getLogger(__name__)

try:
    import hvac
    from hvac import exceptions as hvac_exceptions
except Exception:  # pragma: no cover
    hvac = None
    hvac_exceptions = None


class VaultManager:
    """A small, pragmatic manager for HashiCorp Vault KV (v1/v2).

    Features:
    - Auto-detect KV engine version per mount point (cached in-memory)
    - Token, AppRole, Kubernetes, and Vault JWT auth
    - Namespace support
    - Optional read cache (LRU)
    """

    def __init__(
        self,
        settings: VaultSettings,
        auth: VaultAuth,
        *,
        client: Optional["hvac.Client"] = None,
        cache_enabled: bool = True,
    ) -> None:
        if hvac is None:
            raise VaultDependencyError("hvac is not installed. Install with: pip install hvac")
        if not settings or not auth:
            raise ValueError("settings and auth are required")

        self.settings = settings
        self.auth = auth
        self._client = client
        self.cache_enabled = cache_enabled

        self._mount_version_cache: Dict[str, str] = {}  # mount_point -> "1" | "2"

    # ---------- client ----------
    @property
    def client(self) -> "hvac.Client":
        if self._client is None:
            self._client = self._init_client()
        return self._client

    @staticmethod
    def _read_auth_token_file(path: str, missing_message: str) -> str:
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read().strip()
        except FileNotFoundError as e:
            raise VaultDependencyError(missing_message) from e

    @staticmethod
    def _jwt_login_without_role(client: "hvac.Client", mount_point: str, jwt: str) -> None:
        mount = mount_point.strip("/")
        client.adapter.login(
            url=f"/v1/auth/{mount}/login",
            json={"jwt": jwt},
        )

    def _init_client(self) -> "hvac.Client":
        c = hvac.Client(
            url=self.settings.addr,
            verify=self.settings.verify,
            namespace=self.settings.namespace,
        )

        if self.auth.token:
            c.token = self.auth.token
        elif self.auth.kubernetes:
            ka: VaultKubernetesAuth = self.auth.kubernetes
            jwt = ka.jwt
            if not jwt:
                jwt = self._read_auth_token_file(
                    ka.jwt_file,
                    f"Kubernetes JWT file not found: {ka.jwt_file}. "
                    "Are you running inside Kubernetes with a ServiceAccount token mounted?",
                )

            c.auth.kubernetes.login(
                role=ka.role,
                jwt=jwt,
                mount_point=ka.mount_point,
            )
        elif self.auth.jwt:
            ja: VaultJWTAuth = self.auth.jwt
            jwt = ja.jwt
            if not jwt and ja.jwt_file:
                jwt = self._read_auth_token_file(
                    ja.jwt_file,
                    f"Vault JWT file not found: {ja.jwt_file}.",
                )

            if not jwt:
                raise VaultDependencyError("Vault JWT authentication requires a JWT or jwt_file")

            if ja.role:
                c.auth.jwt.jwt_login(
                    role=ja.role,
                    jwt=jwt,
                    path=ja.mount_point,
                )
            else:
                self._jwt_login_without_role(c, ja.mount_point, jwt)
        elif self.auth.approle:
            role_id, secret_id = self.auth.approle
            c.auth.approle.login(role_id=role_id, secret_id=secret_id)
        else:  # should be impossible due to VaultAuth validation
            raise ValueError("VaultAuth is invalid")

        if not c.is_authenticated():
            raise VaultDependencyError("Vault authentication failed")

        return c

    # ---------- KV version detection ----------
    def _detect_kv_version(self, mount_point: str) -> str:
        """Detect KV engine version ("1" or "2") for mount_point."""
        mp = mount_point.strip("/")
        try:
            info = self.client.sys.read_mount_configuration(mp)
            options = (info or {}).get("data", {}).get("options", {}) or {}
            v = str(options.get("version", "1"))
            return "2" if v == "2" else "1"
        except Exception as e:
            logger.debug("Failed to detect KV version for mount '%s': %s", mp, e)
            return "1"

    def _kv_version(self, mount_point: str, kv_version: Optional[str] = None) -> str:
        if kv_version in ("1", "2"):
            return kv_version
        mp = mount_point.strip("/")
        if mp in self._mount_version_cache:
            return self._mount_version_cache[mp]
        v = self._detect_kv_version(mp)
        self._mount_version_cache[mp] = v
        return v

    def _get_kv_api_by_version(self, version: str):
        return self.client.secrets.kv.v2 if version == "2" else self.client.secrets.kv.v1

    def _get_kv_api(self, mount_point: str, kv_version: Optional[str] = None):
        ver = self._kv_version(mount_point, kv_version)
        return self._get_kv_api_by_version(ver), ver

    @staticmethod
    def _extract_data_from_response(resp: Dict[str, Any], version: str) -> Dict[str, Any]:
        if version == "2":
            return (resp.get("data", {}) or {}).get("data", {}) or {}
        return resp.get("data", {}) or {}

    # ---------- read cache ----------
    def clear_cache(self) -> None:
        """Clear in-memory LRU read cache."""
        try:
            self._cached_read.cache_clear()  # type: ignore[attr-defined]
        except Exception:
            pass

    @lru_cache(maxsize=256)
    def _cached_read(
        self,
        version: str,
        mount_point: str,
        path: str,
        raise_on_deleted_version: bool,
    ) -> Dict[str, Any]:
        kv_api = self._get_kv_api_by_version(version)

        if version == "2":
            return kv_api.read_secret_version(
                mount_point=mount_point,
                path=path,
                raise_on_deleted_version=raise_on_deleted_version,
            )
        return kv_api.read_secret(mount_point=mount_point, path=path)

    def _read(self, version: str, mount_point: str, path: str, raise_on_deleted_version: bool) -> Dict[str, Any]:
        kv_api = self._get_kv_api_by_version(version)
        if version == "2":
            return kv_api.read_secret_version(
                mount_point=mount_point,
                path=path,
                raise_on_deleted_version=raise_on_deleted_version,
            )
        return kv_api.read_secret(mount_point=mount_point, path=path)

    # ---------- public API ----------
    def get_secret(
        self,
        mount_point: str,
        path: str,
        *,
        kv_version: Optional[str] = None,
        raise_on_deleted_version: bool = True,
    ) -> Dict[str, Any]:
        mp = mount_point.strip("/")
        p = path.strip("/")
        kv_api, ver = self._get_kv_api(mp, kv_version)
        
        try:
            if self.cache_enabled:
                resp = self._cached_read(ver, mp, p, raise_on_deleted_version)
            else:
                resp = self._read(ver, mp, p, raise_on_deleted_version)
            return self._extract_data_from_response(resp, ver)
        except Exception as e:
            # Map common hvac invalid path errors to a stable exception
            if hvac_exceptions is not None and isinstance(e, hvac_exceptions.InvalidPath):
                raise SecretNotFoundError(f"Secret not found: {mp}/{p}") from e
            raise

    def upsert_secret(
        self,
        *,
        mount_point: str,
        path: str,
        secret: Dict[str, Any],
        kv_version: Optional[str] = None,
    ) -> None:
        mp = mount_point.strip("/")
        p = path.strip("/")
        kv_api, ver = self._get_kv_api(mp, kv_version)

        if ver == "2":
            kv_api.create_or_update_secret(mount_point=mp, path=p, secret=secret)
        else:
            kv_api.create_or_update_secret(mount_point=mp, path=p, secret=secret)

        # Invalidate cache for this path
        self.clear_cache()

    def list_secrets(
        self,
        mount_point: str,
        path: str = "",
        *,
        kv_version: Optional[str] = None,
    ) -> list[str]:
        mp = mount_point.strip("/")
        p = path.strip("/")
        kv_api, ver = self._get_kv_api(mp, kv_version)

        if p:
            p = p.rstrip("/") + "/"

        try:
            resp = kv_api.list_secrets(mount_point=mp, path=p)
            keys = (resp.get("data", {}) or {}).get("keys", []) or []
            return list(keys)
        except Exception as e:
            if hvac_exceptions is not None and isinstance(e, hvac_exceptions.InvalidPath):
                return []
            raise

    def list_all_secrets(
        self,
        mount_point: str,
        path: str = "",
        *,
        kv_version: Optional[str] = None,
    ) -> list[str]:
        """Recursively list all secret paths below a given prefix."""
        mp = mount_point.strip("/")
        prefix = path.strip("/")
        if prefix:
            prefix = prefix.rstrip("/") + "/"

        out: list[str] = []
        for key in self.list_secrets(mp, prefix, kv_version=kv_version):
            full = f"{prefix}{key}" if prefix else key
            if key.endswith("/"):
                out.extend(self.list_all_secrets(mp, full, kv_version=kv_version))
            else:
                out.append(full)
        return out

    def copy_secret(
        self,
        *,
        source_mount: str,
        target_mount: str,
        path: str,
        source_kv_version: Optional[str] = None,
        target_kv_version: Optional[str] = None,
    ) -> None:
        secret = self.get_secret(source_mount, path, kv_version=source_kv_version)
        self.upsert_secret(mount_point=target_mount, path=path, secret=secret, kv_version=target_kv_version)
