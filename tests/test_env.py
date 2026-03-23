from __future__ import annotations

import pytest

from vault_client.providers.env import auth_from_env, settings_from_env


@pytest.fixture(autouse=True)
def clean_vault_env(monkeypatch):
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


def test_settings_from_env_supports_gitlab_server_url(monkeypatch):
    monkeypatch.setenv("VAULT_SERVER_URL", "https://vault.example")

    settings = settings_from_env()

    assert settings is not None
    assert settings.addr == "https://vault.example"


def test_settings_from_env_prefers_vault_addr_over_gitlab_alias(monkeypatch):
    monkeypatch.setenv("VAULT_ADDR", "https://vault-primary.example")
    monkeypatch.setenv("VAULT_SERVER_URL", "https://vault-alias.example")

    settings = settings_from_env()

    assert settings is not None
    assert settings.addr == "https://vault-primary.example"


def test_auth_from_env_uses_jwt_method_with_gitlab_aliases(monkeypatch):
    monkeypatch.setenv("VAULT_AUTH_METHOD", "jwt")
    monkeypatch.setenv("VAULT_AUTH_ROLE", "gitlab-role")
    monkeypatch.setenv("VAULT_AUTH_PATH", "jwt-gitlab")
    monkeypatch.setenv("VAULT_ID_TOKEN", "gitlab-id-token")

    auth = auth_from_env()

    assert auth is not None
    assert auth.jwt is not None
    assert auth.kubernetes is None
    assert auth.jwt.role == "gitlab-role"
    assert auth.jwt.mount_point == "jwt-gitlab"
    assert auth.jwt.jwt == "gitlab-id-token"


def test_auth_from_env_prefers_vault_path_over_jwt_auth_path(monkeypatch):
    monkeypatch.setenv("VAULT_AUTH_METHOD", "jwt")
    monkeypatch.setenv("VAULT_PATH", "preferred-path")
    monkeypatch.setenv("VAULT_AUTH_PATH", "jwt-gitlab")
    monkeypatch.setenv("VAULT_ID_TOKEN", "gitlab-id-token")

    auth = auth_from_env()

    assert auth is not None
    assert auth.jwt is not None
    assert auth.jwt.mount_point == "preferred-path"


def test_auth_from_env_reads_named_jwt_env_var(monkeypatch):
    monkeypatch.setenv("VAULT_AUTH_METHOD", "jwt")
    monkeypatch.setenv("VAULT_JWT_ENV_VAR", "CI_JOB_JWT")
    monkeypatch.setenv("CI_JOB_JWT", "named-env-token")

    auth = auth_from_env()

    assert auth is not None
    assert auth.jwt is not None
    assert auth.jwt.jwt == "named-env-token"


def test_auth_from_env_prefers_vault_jwt_over_gitlab_alias(monkeypatch):
    monkeypatch.setenv("VAULT_AUTH_METHOD", "jwt")
    monkeypatch.setenv("VAULT_JWT", "preferred-token")
    monkeypatch.setenv("VAULT_ID_TOKEN", "fallback-token")

    auth = auth_from_env()

    assert auth is not None
    assert auth.jwt is not None
    assert auth.jwt.jwt == "preferred-token"


def test_auth_from_env_requires_jwt_source_when_method_is_jwt(monkeypatch):
    monkeypatch.setenv("VAULT_AUTH_METHOD", "jwt")
    monkeypatch.setenv("VAULT_AUTH_ROLE", "gitlab-role")

    with pytest.raises(ValueError, match="no JWT source found"):
        auth_from_env()


def test_auth_from_env_treats_legacy_jwt_method_with_vault_role_as_kubernetes(monkeypatch):
    monkeypatch.setenv("VAULT_AUTH_METHOD", "jwt")
    monkeypatch.setenv("VAULT_ROLE", "airflow-dev")
    monkeypatch.setenv("VAULT_PATH", "k8s")

    with pytest.warns(FutureWarning, match="VAULT_AUTH_METHOD=k8s"):
        auth = auth_from_env()

    assert auth is not None
    assert auth.kubernetes is not None
    assert auth.jwt is None
    assert auth.kubernetes.role == "airflow-dev"
    assert auth.kubernetes.mount_point == "k8s"
    assert auth.kubernetes.jwt is None
    assert auth.kubernetes.jwt_file == "/var/run/secrets/kubernetes.io/serviceaccount/token"


def test_auth_from_env_keeps_legacy_jwt_method_with_explicit_service_account_token(monkeypatch):
    monkeypatch.setenv("VAULT_AUTH_METHOD", "jwt")
    monkeypatch.setenv("VAULT_ROLE", "airflow-dev")
    monkeypatch.setenv("VAULT_PATH", "k8s")
    monkeypatch.setenv("VAULT_JWT", "service-account-token")

    with pytest.warns(FutureWarning, match="deprecated"):
        auth = auth_from_env()

    assert auth is not None
    assert auth.kubernetes is not None
    assert auth.kubernetes.jwt == "service-account-token"


def test_auth_from_env_keeps_legacy_jwt_method_even_with_jwt_auth_path_present(monkeypatch):
    monkeypatch.setenv("VAULT_AUTH_METHOD", "jwt")
    monkeypatch.setenv("VAULT_ROLE", "airflow-dev")
    monkeypatch.setenv("VAULT_PATH", "k8s")
    monkeypatch.setenv("VAULT_AUTH_PATH", "jwt")
    monkeypatch.setenv("VAULT_JWT", "service-account-token")

    with pytest.warns(FutureWarning, match="deprecated"):
        auth = auth_from_env()

    assert auth is not None
    assert auth.kubernetes is not None
    assert auth.jwt is None
    assert auth.kubernetes.mount_point == "k8s"
    assert auth.kubernetes.jwt == "service-account-token"


def test_auth_from_env_keeps_kubernetes_flow(monkeypatch):
    monkeypatch.setenv("VAULT_ROLE", "k8s-role")
    monkeypatch.setenv("VAULT_PATH", "k8s")
    monkeypatch.setenv("VAULT_JWT", "service-account-token")

    auth = auth_from_env()

    assert auth is not None
    assert auth.kubernetes is not None
    assert auth.jwt is None
    assert auth.kubernetes.role == "k8s-role"
    assert auth.kubernetes.mount_point == "k8s"
    assert auth.kubernetes.jwt == "service-account-token"


def test_auth_from_env_accepts_k8s_auth_method(monkeypatch):
    monkeypatch.setenv("VAULT_AUTH_METHOD", "k8s")
    monkeypatch.setenv("VAULT_ROLE", "k8s-role")
    monkeypatch.setenv("VAULT_PATH", "k8s")

    auth = auth_from_env()

    assert auth is not None
    assert auth.kubernetes is not None
    assert auth.jwt is None
    assert auth.kubernetes.mount_point == "k8s"


def test_auth_from_env_accepts_kubernetes_auth_method(monkeypatch):
    monkeypatch.setenv("VAULT_AUTH_METHOD", "kubernetes")
    monkeypatch.setenv("VAULT_ROLE", "k8s-role")
    monkeypatch.setenv("VAULT_PATH", "k8s")

    auth = auth_from_env()

    assert auth is not None
    assert auth.kubernetes is not None
    assert auth.jwt is None
    assert auth.kubernetes.mount_point == "k8s"


def test_auth_from_env_keeps_approle_flow(monkeypatch):
    monkeypatch.setenv("VAULT_ROLE_ID", "role-id")
    monkeypatch.setenv("VAULT_SECRET_ID", "secret-id")

    auth = auth_from_env()

    assert auth is not None
    assert auth.approle == ("role-id", "secret-id")
