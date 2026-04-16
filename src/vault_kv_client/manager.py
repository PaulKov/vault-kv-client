"""HashiCorp Vault KV manager built on top of ``hvac``."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any, Dict, Literal, Optional

from .errors import SecretNotFoundError, VaultDependencyError
from .settings import VaultAuth, VaultJWTAuth, VaultKubernetesAuth, VaultSettings

logger = logging.getLogger(__name__)

KVVersion = Literal["1", "2"]

try:
    import hvac
    from hvac import exceptions as hvac_exceptions
except Exception:  # pragma: no cover - import failure is validated at runtime
    hvac = None
    hvac_exceptions = None


class VaultManager:
    """A small, pragmatic manager for HashiCorp Vault KV v1/v2.

    The manager keeps the public API intentionally small while handling the
    repetitive parts of day-to-day Vault usage:

    - lazy ``hvac.Client`` initialization
    - token, AppRole, Kubernetes, and Vault JWT auth
    - KV version autodetection per mount point
    - optional in-memory read caching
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
        self._mount_version_cache: Dict[str, KVVersion] = {}

    @property
    def client(self) -> "hvac.Client":
        """Return an authenticated ``hvac.Client`` instance."""

        if self._client is None:
            self._client = self._init_client()
        return self._client

    @staticmethod
    def _read_auth_token_file(path: str, missing_message: str) -> str:
        try:
            with open(path, "r", encoding="utf-8") as file_handle:
                return file_handle.read().strip()
        except FileNotFoundError as exc:
            raise VaultDependencyError(missing_message) from exc

    @staticmethod
    def _jwt_login_without_role(client: "hvac.Client", mount_point: str, jwt: str) -> None:
        mount = mount_point.strip("/")
        client.adapter.login(url=f"/v1/auth/{mount}/login", json={"jwt": jwt})

    def _init_client(self) -> "hvac.Client":
        client = hvac.Client(
            url=self.settings.addr,
            verify=self.settings.verify,
            namespace=self.settings.namespace,
        )

        if self.auth.token:
            client.token = self.auth.token
        elif self.auth.kubernetes:
            kubernetes_auth: VaultKubernetesAuth = self.auth.kubernetes
            kubernetes_jwt = kubernetes_auth.jwt or self._read_auth_token_file(
                kubernetes_auth.jwt_file,
                (
                    f"Kubernetes JWT file not found: {kubernetes_auth.jwt_file}. "
                    "Are you running inside Kubernetes with a ServiceAccount token mounted?"
                ),
            )
            client.auth.kubernetes.login(
                role=kubernetes_auth.role,
                jwt=kubernetes_jwt,
                mount_point=kubernetes_auth.mount_point,
            )
        elif self.auth.jwt:
            jwt_auth: VaultJWTAuth = self.auth.jwt
            jwt_token = jwt_auth.jwt
            if not jwt_token and jwt_auth.jwt_file:
                jwt_token = self._read_auth_token_file(
                    jwt_auth.jwt_file,
                    f"Vault JWT file not found: {jwt_auth.jwt_file}.",
                )

            if not jwt_token:
                raise VaultDependencyError("Vault JWT authentication requires a JWT or jwt_file")

            if jwt_auth.role:
                client.auth.jwt.jwt_login(
                    role=jwt_auth.role,
                    jwt=jwt_token,
                    path=jwt_auth.mount_point,
                )
            else:
                self._jwt_login_without_role(client, jwt_auth.mount_point, jwt_token)
        elif self.auth.approle:
            role_id, secret_id = self.auth.approle
            client.auth.approle.login(role_id=role_id, secret_id=secret_id)
        else:  # pragma: no cover - protected by VaultAuth validation
            raise ValueError("VaultAuth is invalid")

        if not client.is_authenticated():
            raise VaultDependencyError("Vault authentication failed")

        return client

    def _detect_kv_version(self, mount_point: str) -> KVVersion:
        """Detect the KV engine version for ``mount_point``.

        If the mount configuration cannot be read, the method falls back to KV v1
        because it is the least surprising default for low-privilege tokens.
        """

        normalized_mount = mount_point.strip("/")
        try:
            info = self.client.sys.read_mount_configuration(normalized_mount)
            options = (info or {}).get("data", {}).get("options", {}) or {}
            version = str(options.get("version", "1"))
            return "2" if version == "2" else "1"
        except Exception as exc:
            logger.debug("Failed to detect KV version for mount '%s': %s", normalized_mount, exc)
            return "1"

    def _kv_version(self, mount_point: str, kv_version: Optional[KVVersion] = None) -> KVVersion:
        if kv_version in ("1", "2"):
            return kv_version

        normalized_mount = mount_point.strip("/")
        if normalized_mount in self._mount_version_cache:
            return self._mount_version_cache[normalized_mount]

        version = self._detect_kv_version(normalized_mount)
        self._mount_version_cache[normalized_mount] = version
        return version

    def _get_kv_api_by_version(self, version: KVVersion) -> Any:
        return self.client.secrets.kv.v2 if version == "2" else self.client.secrets.kv.v1

    def _extract_data_from_response(self, response: Dict[str, Any], version: KVVersion) -> Dict[str, Any]:
        if version == "2":
            return (response.get("data", {}) or {}).get("data", {}) or {}
        return response.get("data", {}) or {}

    @staticmethod
    def _normalize_path(value: str) -> str:
        return value.strip("/")

    def clear_cache(self) -> None:
        """Invalidate the in-memory read cache."""

        try:
            self._cached_read.cache_clear()
        except Exception:  # pragma: no cover - defensive only
            pass

    @lru_cache(maxsize=256)
    def _cached_read(
        self,
        version: KVVersion,
        mount_point: str,
        path: str,
        raise_on_deleted_version: bool,
    ) -> Dict[str, Any]:
        return self._read(version, mount_point, path, raise_on_deleted_version)

    def _read(
        self,
        version: KVVersion,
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

    def get_secret(
        self,
        mount_point: str,
        path: str,
        *,
        kv_version: Optional[KVVersion] = None,
        raise_on_deleted_version: bool = True,
    ) -> Dict[str, Any]:
        """Read a secret payload from Vault."""

        normalized_mount = self._normalize_path(mount_point)
        normalized_path = self._normalize_path(path)
        version = self._kv_version(normalized_mount, kv_version)

        try:
            if self.cache_enabled:
                response = self._cached_read(
                    version,
                    normalized_mount,
                    normalized_path,
                    raise_on_deleted_version,
                )
            else:
                response = self._read(
                    version,
                    normalized_mount,
                    normalized_path,
                    raise_on_deleted_version,
                )
            return self._extract_data_from_response(response, version)
        except Exception as exc:
            if hvac_exceptions is not None and isinstance(exc, hvac_exceptions.InvalidPath):
                raise SecretNotFoundError(f"Secret not found: {normalized_mount}/{normalized_path}") from exc
            raise

    def upsert_secret(
        self,
        *,
        mount_point: str,
        path: str,
        secret: Dict[str, Any],
        kv_version: Optional[KVVersion] = None,
    ) -> None:
        """Create or update a secret payload."""

        normalized_mount = self._normalize_path(mount_point)
        normalized_path = self._normalize_path(path)
        version = self._kv_version(normalized_mount, kv_version)
        kv_api = self._get_kv_api_by_version(version)
        kv_api.create_or_update_secret(
            mount_point=normalized_mount,
            path=normalized_path,
            secret=secret,
        )
        self.clear_cache()

    def list_secrets(
        self,
        mount_point: str,
        path: str = "",
        *,
        kv_version: Optional[KVVersion] = None,
    ) -> list[str]:
        """List direct child keys below ``path``."""

        normalized_mount = self._normalize_path(mount_point)
        normalized_path = self._normalize_path(path)
        version = self._kv_version(normalized_mount, kv_version)
        kv_api = self._get_kv_api_by_version(version)

        if normalized_path:
            normalized_path = normalized_path.rstrip("/") + "/"

        try:
            response = kv_api.list_secrets(mount_point=normalized_mount, path=normalized_path)
            keys = (response.get("data", {}) or {}).get("keys", []) or []
            return list(keys)
        except Exception as exc:
            if hvac_exceptions is not None and isinstance(exc, hvac_exceptions.InvalidPath):
                return []
            raise

    def list_all_secrets(
        self,
        mount_point: str,
        path: str = "",
        *,
        kv_version: Optional[KVVersion] = None,
    ) -> list[str]:
        """Recursively collect all secret paths below ``path``."""

        normalized_mount = self._normalize_path(mount_point)
        prefix = self._normalize_path(path)
        if prefix:
            prefix = prefix.rstrip("/") + "/"

        discovered_paths: list[str] = []
        for key in self.list_secrets(normalized_mount, prefix, kv_version=kv_version):
            full_path = f"{prefix}{key}" if prefix else key
            if key.endswith("/"):
                discovered_paths.extend(
                    self.list_all_secrets(normalized_mount, full_path, kv_version=kv_version)
                )
            else:
                discovered_paths.append(full_path)
        return discovered_paths

    def copy_secret(
        self,
        *,
        source_mount: str,
        target_mount: str,
        path: str,
        source_kv_version: Optional[KVVersion] = None,
        target_kv_version: Optional[KVVersion] = None,
    ) -> None:
        """Copy a secret from one mount point to another."""

        secret = self.get_secret(source_mount, path, kv_version=source_kv_version)
        self.upsert_secret(
            mount_point=target_mount,
            path=path,
            secret=secret,
            kv_version=target_kv_version,
        )
