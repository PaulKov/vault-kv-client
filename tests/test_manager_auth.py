from __future__ import annotations

from types import SimpleNamespace

import pytest

import vault_client.convenience as convenience_module
import vault_client.manager as manager_module
from vault_client.errors import VaultDependencyError
from vault_client.manager import VaultManager
from vault_client.settings import VaultAuth, VaultJWTAuth, VaultSettings


class FakeJWTAuthMethod:
    def __init__(self, client):
        self.client = client
        self.calls = []

    def jwt_login(self, role, jwt, path=None):
        self.calls.append({"role": role, "jwt": jwt, "path": path})
        if self.client.authenticate_on_login:
            self.client.authenticated = True


class FakeKubernetesAuthMethod:
    def __init__(self, client):
        self.client = client
        self.calls = []

    def login(self, role, jwt, mount_point="kubernetes"):
        self.calls.append({"role": role, "jwt": jwt, "mount_point": mount_point})
        if self.client.authenticate_on_login:
            self.client.authenticated = True


class FakeAppRoleAuthMethod:
    def __init__(self, client):
        self.client = client

    def login(self, role_id, secret_id):
        if self.client.authenticate_on_login:
            self.client.authenticated = True


class FakeAdapter:
    def __init__(self, client):
        self.client = client
        self.calls = []

    def login(self, url, json):
        self.calls.append({"url": url, "json": json})
        if self.client.authenticate_on_login:
            self.client.authenticated = True
        return {"auth": {"client_token": "vault-token"}}


class FakeAuth:
    def __init__(self, client):
        self.jwt = FakeJWTAuthMethod(client)
        self.kubernetes = FakeKubernetesAuthMethod(client)
        self.approle = FakeAppRoleAuthMethod(client)


class FakeClient:
    authenticate_on_login = True

    def __init__(self, url, verify, namespace):
        self.url = url
        self.verify = verify
        self.namespace = namespace
        self.token = None
        self.authenticated = False
        self.adapter = FakeAdapter(self)
        self.auth = FakeAuth(self)

    def is_authenticated(self):
        return self.authenticated or bool(self.token)


class NonAuthenticatingFakeClient(FakeClient):
    authenticate_on_login = False


def _patch_hvac(monkeypatch, client_cls):
    monkeypatch.setattr(manager_module, "hvac", SimpleNamespace(Client=client_cls))


def _settings():
    return VaultSettings(addr="https://vault.example", verify=True, namespace=None)


@pytest.fixture(autouse=True)
def clean_default_manager_env(monkeypatch):
    monkeypatch.setattr(convenience_module, "_DEFAULT_VM", None)
    for key in [
        "VAULT_ADDR",
        "VAULT_SERVER_URL",
        "VAULT_VERIFY",
        "VAULT_NAMESPACE",
        "VAULT_SKIP_VERIFY",
        "VAULT_CACERT",
        "VAULT_CACERT_BYTES",
        "VAULT_TOKEN",
        "VAULT_ROLE_ID",
        "VAULT_SECRET_ID",
        "VAULT_AUTH_METHOD",
        "VAULT_ROLE",
        "VAULT_PATH",
        "VAULT_JWT",
        "VAULT_JWT_FILE",
        "VAULT_AUTH_ROLE",
        "VAULT_AUTH_PATH",
        "VAULT_ID_TOKEN",
        "VAULT_JWT_ENV_VAR",
        "CI_JOB_JWT",
    ]:
        monkeypatch.delenv(key, raising=False)


def test_jwt_auth_with_role_uses_hvac_jwt_login(monkeypatch):
    _patch_hvac(monkeypatch, FakeClient)
    vm = VaultManager(
        settings=_settings(),
        auth=VaultAuth(jwt=VaultJWTAuth(role="gitlab-role", mount_point="jwt-gitlab", jwt="id-token")),
    )

    client = vm.client

    assert client.auth.jwt.calls == [
        {"role": "gitlab-role", "jwt": "id-token", "path": "jwt-gitlab"}
    ]
    assert client.adapter.calls == []


def test_jwt_auth_without_role_uses_direct_login_endpoint(monkeypatch):
    _patch_hvac(monkeypatch, FakeClient)
    vm = VaultManager(
        settings=_settings(),
        auth=VaultAuth(jwt=VaultJWTAuth(mount_point="jwt-gitlab", jwt="id-token")),
    )

    client = vm.client

    assert client.auth.jwt.calls == []
    assert client.adapter.calls == [
        {"url": "/v1/auth/jwt-gitlab/login", "json": {"jwt": "id-token"}}
    ]


def test_jwt_auth_reads_token_from_file(monkeypatch, tmp_path):
    _patch_hvac(monkeypatch, FakeClient)
    jwt_file = tmp_path / "gitlab.jwt"
    jwt_file.write_text("file-token\n", encoding="utf-8")
    vm = VaultManager(
        settings=_settings(),
        auth=VaultAuth(jwt=VaultJWTAuth(role="gitlab-role", jwt_file=str(jwt_file))),
    )

    client = vm.client

    assert client.auth.jwt.calls == [
        {"role": "gitlab-role", "jwt": "file-token", "path": "jwt"}
    ]


def test_jwt_auth_missing_token_file_raises_clear_error(monkeypatch):
    _patch_hvac(monkeypatch, FakeClient)
    vm = VaultManager(
        settings=_settings(),
        auth=VaultAuth(jwt=VaultJWTAuth(role="gitlab-role", jwt_file="/tmp/missing.jwt")),
    )

    with pytest.raises(VaultDependencyError, match="Vault JWT file not found"):
        _ = vm.client


def test_jwt_auth_still_requires_successful_authentication(monkeypatch):
    _patch_hvac(monkeypatch, NonAuthenticatingFakeClient)
    vm = VaultManager(
        settings=_settings(),
        auth=VaultAuth(jwt=VaultJWTAuth(role="gitlab-role", jwt="id-token")),
    )

    with pytest.raises(VaultDependencyError, match="Vault authentication failed"):
        _ = vm.client


def test_get_default_manager_uses_legacy_jwt_k8s_env_contract(monkeypatch):
    _patch_hvac(monkeypatch, FakeClient)
    monkeypatch.setenv("VAULT_ADDR", "https://vault.example")
    monkeypatch.setenv("VAULT_AUTH_METHOD", "jwt")
    monkeypatch.setenv("VAULT_ROLE", "airflow-dev")
    monkeypatch.setenv("VAULT_PATH", "k8s")
    monkeypatch.setenv("VAULT_JWT", "service-account-token")

    with pytest.warns(FutureWarning, match="VAULT_AUTH_METHOD=k8s"):
        vm = convenience_module.get_default_manager()

    client = vm.client

    assert client.auth.jwt.calls == []
    assert client.auth.kubernetes.calls == [
        {"role": "airflow-dev", "jwt": "service-account-token", "mount_point": "k8s"}
    ]
