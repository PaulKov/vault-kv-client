from __future__ import annotations

from types import SimpleNamespace

import pytest

import vault_kv_client.manager as manager_module
from vault_kv_client.errors import SecretNotFoundError
from vault_kv_client.manager import VaultManager
from vault_kv_client.settings import VaultAuth, VaultSettings


class FakeInvalidPath(Exception):
    """Raised when a path does not exist in the fake backend."""


class FakeKVV1:
    def __init__(self, client: "FakeOperationsClient") -> None:
        self.client = client

    def read_secret(self, *, mount_point: str, path: str) -> dict[str, dict[str, str]]:
        return self.client.read_secret("1", mount_point, path)

    def create_or_update_secret(self, *, mount_point: str, path: str, secret: dict[str, str]) -> None:
        self.client.write_secret("1", mount_point, path, secret)

    def list_secrets(self, *, mount_point: str, path: str) -> dict[str, dict[str, list[str]]]:
        return self.client.list_secrets("1", mount_point, path)


class FakeKVV2:
    def __init__(self, client: "FakeOperationsClient") -> None:
        self.client = client

    def read_secret_version(
        self,
        *,
        mount_point: str,
        path: str,
        raise_on_deleted_version: bool,
    ) -> dict[str, dict[str, dict[str, str]]]:
        return self.client.read_secret("2", mount_point, path)

    def create_or_update_secret(self, *, mount_point: str, path: str, secret: dict[str, str]) -> None:
        self.client.write_secret("2", mount_point, path, secret)

    def list_secrets(self, *, mount_point: str, path: str) -> dict[str, dict[str, list[str]]]:
        return self.client.list_secrets("2", mount_point, path)


class FakeSys:
    def __init__(self, client: "FakeOperationsClient") -> None:
        self.client = client
        self.calls: list[str] = []

    def read_mount_configuration(self, mount_point: str) -> dict[str, dict[str, dict[str, str]]]:
        self.calls.append(mount_point)
        if mount_point in self.client.mount_read_errors:
            raise RuntimeError("permission denied")
        return {
            "data": {
                "options": {
                    "version": self.client.mount_versions.get(mount_point, "1"),
                }
            }
        }


class FakeOperationsClient:
    def __init__(self, url: str, verify: bool | str, namespace: str | None) -> None:
        self.url = url
        self.verify = verify
        self.namespace = namespace
        self.token: str | None = None
        self.mount_versions = {"kv-v1": "1", "kv-v2": "2", "target": "2"}
        self.mount_read_errors = {"fallback"}
        self.store: dict[tuple[str, str, str], dict[str, str]] = {
            ("1", "kv-v1", "apps/service"): {"username": "alice"},
            ("1", "kv-v1", "nested/team/api"): {"token": "abc"},
            ("1", "kv-v1", "nested/team/db"): {"token": "xyz"},
            ("2", "kv-v2", "apps/service"): {"username": "bob"},
            ("2", "kv-v2", "deep/team/api"): {"key": "one"},
            ("2", "kv-v2", "deep/team/db"): {"key": "two"},
        }
        self.sys = FakeSys(self)
        self.secrets = SimpleNamespace(kv=SimpleNamespace(v1=FakeKVV1(self), v2=FakeKVV2(self)))

    def is_authenticated(self) -> bool:
        return bool(self.token)

    def read_secret(self, version: str, mount_point: str, path: str) -> dict[str, object]:
        key = (version, mount_point, path)
        if key not in self.store:
            raise FakeInvalidPath(path)

        payload = self.store[key]
        if version == "2":
            return {"data": {"data": payload}}
        return {"data": payload}

    def write_secret(self, version: str, mount_point: str, path: str, secret: dict[str, str]) -> None:
        self.store[(version, mount_point, path)] = secret

    def list_secrets(self, version: str, mount_point: str, path: str) -> dict[str, dict[str, list[str]]]:
        normalized_prefix = path.strip("/")
        candidates: set[str] = set()

        for item_version, item_mount, item_path in self.store:
            if item_version != version or item_mount != mount_point:
                continue

            if normalized_prefix:
                prefix = normalized_prefix.rstrip("/") + "/"
                if not item_path.startswith(prefix):
                    continue
                remainder = item_path[len(prefix) :]
            else:
                remainder = item_path

            if not remainder:
                continue

            head, _, tail = remainder.partition("/")
            candidates.add(f"{head}/" if tail else head)

        if not candidates:
            raise FakeInvalidPath(path)

        return {"data": {"keys": sorted(candidates)}}


def _patch_hvac(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(manager_module, "hvac", SimpleNamespace(Client=FakeOperationsClient))
    monkeypatch.setattr(manager_module, "hvac_exceptions", SimpleNamespace(InvalidPath=FakeInvalidPath))


def _manager(monkeypatch: pytest.MonkeyPatch) -> VaultManager:
    _patch_hvac(monkeypatch)
    return VaultManager(
        settings=VaultSettings(addr="https://vault.example", verify=True, namespace=None),
        auth=VaultAuth(token="vault-token"),
    )


def test_get_secret_autodetects_kv_version_and_caches_mount_lookup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager = _manager(monkeypatch)

    first = manager.get_secret("kv-v2", "apps/service")
    second = manager.get_secret("kv-v2", "apps/service")

    assert first == {"username": "bob"}
    assert second == {"username": "bob"}
    assert manager.client.sys.calls == ["kv-v2"]


def test_get_secret_raises_stable_not_found_error(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = _manager(monkeypatch)

    with pytest.raises(SecretNotFoundError, match="kv-v2/missing"):
        manager.get_secret("kv-v2", "missing")


def test_list_secrets_returns_empty_for_missing_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = _manager(monkeypatch)

    assert manager.list_secrets("kv-v2", "does/not/exist") == []


def test_list_all_secrets_recurses(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = _manager(monkeypatch)

    assert manager.list_all_secrets("kv-v2", "deep") == ["deep/team/api", "deep/team/db"]


def test_upsert_secret_clears_read_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = _manager(monkeypatch)

    assert manager.get_secret("kv-v1", "apps/service") == {"username": "alice"}
    manager.upsert_secret(
        mount_point="kv-v1",
        path="apps/service",
        secret={"username": "alice-updated"},
    )

    assert manager.get_secret("kv-v1", "apps/service") == {"username": "alice-updated"}


def test_copy_secret_copies_between_mounts(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = _manager(monkeypatch)

    manager.copy_secret(source_mount="kv-v2", target_mount="target", path="apps/service")

    assert manager.get_secret("target", "apps/service") == {"username": "bob"}


def test_fallback_to_kv_v1_when_mount_metadata_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager = _manager(monkeypatch)
    manager.upsert_secret(
        mount_point="fallback",
        path="plain/path",
        secret={"value": "ok"},
    )

    assert manager.get_secret("fallback", "plain/path") == {"value": "ok"}
    assert manager.client.sys.calls[0] == "fallback"
